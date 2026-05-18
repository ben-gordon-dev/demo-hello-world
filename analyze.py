#!/usr/bin/env python3
"""Compare a command's output against a baseline using ./diff,
then reconstruct the new output from baseline + diff to verify."""
import os, re, subprocess, sys, tempfile

DIFF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diff")
HDR = re.compile(r"^(\d+)(?:,(\d+))?([acd])(\d+)(?:,(\d+))?$")


def apply_diff(baseline, diff_text):
    src = baseline.splitlines(keepends=True)
    lines = diff_text.splitlines()
    out, idx, i = [], 0, 0
    while i < len(lines):
        m = HDR.match(lines[i])
        if not m:
            i += 1; continue
        a1 = int(m[1]); a2 = int(m[2]) if m[2] else a1; op = m[3]
        i += 1
        while i < len(lines) and lines[i].startswith("< "): i += 1
        if i < len(lines) and lines[i] == "---": i += 1
        inss = []
        while i < len(lines) and lines[i].startswith("> "):
            inss.append(lines[i][2:] + "\n"); i += 1
        if op == "a":
            out += src[idx:a1]; idx = a1
        else:
            out += src[idx:a1 - 1]; idx = a2
        out += inss
    out += src[idx:]
    return "".join(out)


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: analyze.py <baseline_file> <cmd> [args...]")
    baseline_path, *cmd = sys.argv[1:]
    new = subprocess.run(cmd, capture_output=True, text=True).stdout

    if not os.path.exists(baseline_path):
        open(baseline_path, "w").write(new)
        print(f"baseline created ({len(new)} bytes)")
        return

    baseline = open(baseline_path).read()
    with tempfile.NamedTemporaryFile("w", delete=False) as f:
        f.write(new); new_path = f.name
    diff_text = subprocess.run(
        [DIFF, baseline_path, new_path], capture_output=True, text=True
    ).stdout
    os.unlink(new_path)

    print(diff_text or "(identical)")
    print(f"reconstructed == new: {apply_diff(baseline, diff_text) == new}")


if __name__ == "__main__":
    main()
