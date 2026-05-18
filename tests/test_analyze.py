"""Contract tests for analyze.py. Real subprocess, real files, no mocks."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANALYZE = os.path.join(REPO, "analyze.py")

spec = importlib.util.spec_from_file_location("analyze", ANALYZE)
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)


class ApplyDiffUnit(unittest.TestCase):
    """Unit: apply_diff is a pure function — feed it a baseline + diff text."""

    def test_empty_diff_returns_baseline(self):
        baseline = "a\nb\nc\n"
        self.assertEqual(analyze.apply_diff(baseline, ""), baseline)

    def test_change(self):
        self.assertEqual(
            analyze.apply_diff("a\nb\nc\n", "2c2\n< b\n---\n> B\n"),
            "a\nB\nc\n",
        )

    def test_add(self):
        self.assertEqual(
            analyze.apply_diff("a\nb\n", "2a3\n> c\n"),
            "a\nb\nc\n",
        )

    def test_delete(self):
        self.assertEqual(
            analyze.apply_diff("a\nb\nc\n", "2d1\n< b\n"),
            "a\nc\n",
        )

    def test_multiple_hunks(self):
        baseline = "a\nb\nc\nd\ne\n"
        diff = "2c2\n< b\n---\n> B\n4a5\n> D2\n"
        self.assertEqual(analyze.apply_diff(baseline, diff), "a\nB\nc\nd\nD2\ne\n")


class AnalyzeIntegration(unittest.TestCase):
    """Integration: run analyze.py as a subprocess against real commands."""

    def _run(self, *args):
        return subprocess.run(
            [sys.executable, ANALYZE, *args], capture_output=True, text=True
        )

    def test_first_run_creates_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "base.txt")
            r = self._run(base, "printf", "hello\n")
            self.assertEqual(r.returncode, 0)
            with open(base) as f:
                self.assertEqual(f.read(), "hello\n")
            self.assertIn("baseline created", r.stdout)

    def test_identical_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "base.txt")
            self._run(base, "printf", "a\nb\nc\n")
            r = self._run(base, "printf", "a\nb\nc\n")
            self.assertIn("(identical)", r.stdout)
            self.assertIn("reconstructed == new: True", r.stdout)

    def test_changed_rerun_reconstructs(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "base.txt")
            self._run(base, "printf", "a\nb\nc\n")
            r = self._run(base, "printf", "a\nX\nc\n")
            self.assertIn("2c2", r.stdout)
            self.assertIn("reconstructed == new: True", r.stdout)

    def test_added_and_deleted_lines_reconstruct(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "base.txt")
            self._run(base, "printf", "apple\nbanana\ncherry\ndate\nelderberry\n")
            r = self._run(base, "printf", "apple\ncherry\ndate\nfig\nelderberry\n")
            self.assertIn("reconstructed == new: True", r.stdout)


if __name__ == "__main__":
    unittest.main()
