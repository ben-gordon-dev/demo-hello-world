#!/usr/bin/env python3
"""
Baseline-vs-rerun analyzer using ./diff.

Workflow:
  1. First run captures CMD output as the baseline file.
  2. Subsequent runs re-execute CMD, compare against the baseline using ./diff,
     print the diff, then reconstruct the new output from baseline + diff and
     verify it matches the actual new output byte-for-byte.

Usage:
  ./analyze.py <baseline_file> -- <cmd> [args...]
  ./analyze.py --update <baseline_file> -- <cmd> [args...]   # overwrite baseline after compare
"""

import os
import re
import subprocess
import sys
import tempfile

DIFF_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diff")
HDR = re.compile(r"^(\d+)(?:,(\d+))?([acd])(\d+)(?:,(\d+))?$")


def run_cmd(argv):
    r = subprocess.run(argv, capture_output=True, text=True)
    return r.stdout


def run_diff(a_path, b_path):
    r = subprocess.run([DIFF_BIN, a_path, b_path], capture_output=True, text=True)
    return r.stdout, r.returncode


def parse_diff(text):
    """Parse normal-format diff into hunks: (op, a1, a2, b1, b2, dels, inss).

    `dels`/`inss` are lists of (line_content_without_prefix, has_trailing_newline).
    """
    hunks = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = HDR.match(lines[i])
        if not m:
            i += 1
            continue
        a1, a2, op, b1, b2 = m.groups()
        a1 = int(a1); a2 = int(a2) if a2 else a1
        b1 = int(b1); b2 = int(b2) if b2 else b1
        i += 1

        def collect(prefix):
            out = []
            nonlocal i
            while i < len(lines) and lines[i].startswith(prefix):
                content = lines[i][2:]
                i += 1
                has_nl = True
                if i < len(lines) and lines[i].startswith("\\ "):
                    has_nl = False
                    i += 1
                out.append((content, has_nl))
            return out

        dels = collect("< ")
        if i < len(lines) and lines[i] == "---":
            i += 1
        inss = collect("> ")
        hunks.append((op, a1, a2, b1, b2, dels, inss))
    return hunks


def apply_diff(baseline, hunks):
    src = baseline.splitlines(keepends=True)
    out = []
    idx = 0  # 0-based; baseline line N == src[N-1]
    for op, a1, a2, _b1, _b2, _dels, inss in hunks:
        if op == "a":
            while idx < a1:
                out.append(src[idx]); idx += 1
        else:  # 'd' or 'c'
            while idx < a1 - 1:
                out.append(src[idx]); idx += 1
            idx = a2  # skip deleted range
        if op != "d":
            for content, has_nl in inss:
                out.append(content + ("\n" if has_nl else ""))
    while idx < len(src):
        out.append(src[idx]); idx += 1
    return "".join(out)


def split_args(argv):
    if "--" not in argv:
        sys.exit("missing '--' separating baseline-file from command")
    sep = argv.index("--")
    return argv[:sep], argv[sep + 1:]


def main():
    args = sys.argv[1:]
    update = False
    if args and args[0] == "--update":
        update = True
        args = args[1:]
    pre, cmd = split_args(args)
    if len(pre) != 1 or not cmd:
        sys.exit(__doc__)
    baseline_path = pre[0]

    if not os.path.exists(baseline_path):
        out = run_cmd(cmd)
        with open(baseline_path, "w") as f:
            f.write(out)
        print(f"[baseline created: {baseline_path} ({len(out)} bytes)]")
        return 0

    with open(baseline_path) as f:
        baseline = f.read()
    new_output = run_cmd(cmd)

    with tempfile.NamedTemporaryFile("w", delete=False) as f:
        f.write(new_output); new_path = f.name

    try:
        diff_text, code = run_diff(baseline_path, new_path)
        if code == 255:
            print("diff: error", file=sys.stderr)
            return 2
        print(f"=== diff (exit={code}) ===")
        sys.stdout.write(diff_text if diff_text else "(no differences)\n")

        hunks = parse_diff(diff_text)
        reconstructed = apply_diff(baseline, hunks)
        print("\n=== reconstruction ===")
        if reconstructed == new_output:
            print(f"OK: baseline ({len(baseline)} B) + diff ({len(diff_text)} B) "
                  f"-> new ({len(new_output)} B) [verified]")
        else:
            print("MISMATCH between reconstructed and actual new output")
            with tempfile.NamedTemporaryFile("w", delete=False) as f:
                f.write(reconstructed); rec = f.name
            d2, _ = run_diff(rec, new_path)
            sys.stdout.write(d2)
            os.unlink(rec)
            return 1

        if update:
            with open(baseline_path, "w") as f:
                f.write(new_output)
            print(f"[baseline updated]")
    finally:
        os.unlink(new_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
