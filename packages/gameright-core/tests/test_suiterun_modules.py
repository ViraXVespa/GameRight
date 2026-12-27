"""suiterun modules-form tests (issue #2090).

The modules form runs a named subset of a suite's modules
in the runner's fresh child — the shard runner's per-shard
invocation — and reports with the same summary standing
last. These cases stand in their own file at the file cap.
"""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.suiterun import main, run_suite

PASSING_SUITE = '''
import unittest


class FixtureTests(unittest.TestCase):
    def test_passes(self):
        self.assertTrue(True)
'''

FAILING_SUITE = '''
import unittest


class FixtureTests(unittest.TestCase):
    def test_passes(self):
        self.assertEqual(4, 4)

    def test_the_planted_failure(self):
        self.assertEqual(5, 4)
'''


class ModulesForm(unittest.TestCase):
    """The modules form (issue #2090): a named subset of a
    suite's modules runs in the same fresh child, the suite
    directory on its path — the shard runner's per-shard
    invocation — and reports with the same summary."""

    def _two_module_suite(self):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        (root / "test_mod_pass.py").write_text(PASSING_SUITE, encoding="utf-8")
        (root / "test_mod_fail.py").write_text(FAILING_SUITE, encoding="utf-8")
        return tmp

    def test_named_subset_runs_only_the_named_modules(self):
        with self._two_module_suite() as start:
            stream = io.StringIO()
            rc = run_suite(
                start, label="fixture", stream=stream, environ={},
                modules=["test_mod_pass"],
            )
            output = stream.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn("Ran 1 test", output)
        self.assertNotIn("test_mod_fail", output)

    def test_named_failing_module_reports_with_the_summary(self):
        with self._two_module_suite() as start:
            stream = io.StringIO()
            rc = run_suite(
                start, label="fixture", stream=stream, environ={},
                modules=["test_mod_fail"],
            )
            output = stream.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn("---- failure summary: fixture ----", output)
        self.assertIn("test_the_planted_failure", output)

    def test_main_reads_the_modules_file(self):
        with self._two_module_suite() as start:
            listing = Path(start) / "modules.txt"
            listing.write_text("test_mod_pass\n", encoding="utf-8")
            with redirect_stderr(io.StringIO()) as captured:
                rc = main([
                    "-s", start, "--label", "fixture",
                    "--modules-from", str(listing),
                ])
            self.assertIn("Ran 1 test", captured.getvalue())
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
