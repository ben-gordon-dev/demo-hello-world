"""Contract tests for the ./diff binary. Real binary, real files, no mocks."""
import os
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIFF = os.path.join(REPO, "diff")


def write_tmp(content):
    f = tempfile.NamedTemporaryFile("w", delete=False)
    f.write(content); f.close()
    return f.name


def run_diff(a, b):
    r = subprocess.run([DIFF, a, b], capture_output=True, text=True)
    return r.returncode, r.stdout


class DiffExitCodes(unittest.TestCase):
    def test_identical_returns_0_no_output(self):
        p = write_tmp("a\nb\nc\n")
        try:
            self.assertEqual(run_diff(p, p), (0, ""))
        finally:
            os.unlink(p)

    def test_differing_returns_1(self):
        a = write_tmp("a\n"); b = write_tmp("b\n")
        try:
            code, _ = run_diff(a, b)
            self.assertEqual(code, 1)
        finally:
            os.unlink(a); os.unlink(b)

    def test_missing_file_returns_255(self):
        code, _ = run_diff("/nonexistent/x", "/nonexistent/y")
        self.assertEqual(code, 255)

    def test_no_args_returns_255(self):
        r = subprocess.run([DIFF], capture_output=True)
        self.assertEqual(r.returncode, 255)


class DiffOutputFormat(unittest.TestCase):
    def test_change_hunk(self):
        a = write_tmp("apple\nbanana\ncherry\n")
        b = write_tmp("apple\nblueberry\ncherry\n")
        try:
            _, out = run_diff(a, b)
            self.assertEqual(out, "2c2\n< banana\n---\n> blueberry\n")
        finally:
            os.unlink(a); os.unlink(b)

    def test_add_hunk(self):
        a = write_tmp("a\nb\n"); b = write_tmp("a\nb\nc\n")
        try:
            _, out = run_diff(a, b)
            self.assertEqual(out, "2a3\n> c\n")
        finally:
            os.unlink(a); os.unlink(b)

    def test_delete_hunk(self):
        a = write_tmp("a\nb\nc\n"); b = write_tmp("a\nc\n")
        try:
            _, out = run_diff(a, b)
            self.assertEqual(out, "2d1\n< b\n")
        finally:
            os.unlink(a); os.unlink(b)

    def test_no_trailing_newline_marker(self):
        a = write_tmp("hello"); b = write_tmp("world")
        try:
            _, out = run_diff(a, b)
            self.assertEqual(
                out,
                "1c1\n< hello\n\\ No newline at end of file\n"
                "---\n> world\n\\ No newline at end of file\n",
            )
        finally:
            os.unlink(a); os.unlink(b)


class DiffMatchesGnuDiff(unittest.TestCase):
    """Integration: output is byte-equivalent to /usr/bin/diff on real inputs."""

    cases = [
        ("a\nb\nc\n", "a\nb\nc\n"),
        ("a\nb\nc\n", "a\nB\nc\n"),
        ("a\nb\nc\nd\ne\n", "a\nc\nd\ne\n"),
        ("a\nc\n", "a\nb\nc\n"),
        ("a\nb\nc\nd\n", "A\nb\nc\nD\n"),
        ("line1\nline2\nline3\n", "line1\nLINE2\nline3\nline4\n"),
    ]

    def test_matches_gnu_diff(self):
        for left, right in self.cases:
            with self.subTest(left=left, right=right):
                a = write_tmp(left); b = write_tmp(right)
                try:
                    ours = subprocess.run(
                        [DIFF, a, b], capture_output=True, text=True
                    ).stdout
                    theirs = subprocess.run(
                        ["/usr/bin/diff", a, b], capture_output=True, text=True
                    ).stdout
                    self.assertEqual(ours, theirs)
                finally:
                    os.unlink(a); os.unlink(b)


if __name__ == "__main__":
    unittest.main()
