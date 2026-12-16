"""suiterun tests (issue #854).

The runner exists so a failed suite's output ENDS with what failed:
each failing or erroring test's name and the exception line carrying
its assertion, read from the FAIL/ERROR blocks of a fresh discover
child's own output. These tests pin that on fixture suites written
to a temp dir — a failing suite's summary stands last in the output
and names the test and its assertion, a passing suite emits no
summary, a suite that dies without blocks is named as such, and the
step-summary and collection files receive the summary when their
variables are set.
"""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.suiterun import main, parse_failure_blocks, run_suite

FAILING_SUITE = '''
import unittest


class FixtureTests(unittest.TestCase):
    def test_passes(self):
        self.assertEqual(4, 4)

    def test_the_planted_failure(self):
        self.assertEqual(5, 4)
'''

ERRORING_SUITE = '''
import unittest


class FixtureTests(unittest.TestCase):
    def test_the_planted_error(self):
        raise RuntimeError("planted boom")
'''

PASSING_SUITE = '''
import unittest


class FixtureTests(unittest.TestCase):
    def test_passes(self):
        self.assertTrue(True)
'''

DYING_SUITE = '''
import os
import unittest


class FixtureTests(unittest.TestCase):
    def test_kills_the_interpreter(self):
        os._exit(1)
'''

_counter = 0


def _fixture(source: str, stem: str) -> tuple[tempfile.TemporaryDirectory, str]:
    """A temp dir holding one fixture suite, and its module name."""
    global _counter
    _counter += 1
    module = f"{stem}_{_counter}"
    tmp = tempfile.TemporaryDirectory()
    (Path(tmp.name) / f"{module}.py").write_text(source, encoding="utf-8")
    return tmp, module


def _header(module: str, method: str) -> str:
    """The test name as unittest's own block header prints it."""
    return f"{method} ({module}.FixtureTests.{method})"


class FailingSuiteSummary(unittest.TestCase):
    def test_summary_stands_last_naming_the_test_and_its_assertion(self):
        tmp, module = _fixture(FAILING_SUITE, "test_fixture_fail")
        with tmp as start:
            stream = io.StringIO()
            rc = run_suite(start, label="fixture", stream=stream, environ={})
            output = stream.getvalue()
        self.assertEqual(rc, 1)
        lines = [line for line in output.splitlines() if line.strip()]
        self.assertEqual(
            lines[-1],
            "1 test(s) failed or errored; "
            "this summary stands last in the suite's output.",
        )
        self.assertIn("---- failure summary: fixture ----", output)
        self.assertIn(
            f"FAIL: {_header(module, 'test_the_planted_failure')} "
            "— AssertionError: 5 != 4",
            output,
        )
        # The summary stands after unittest's own FAILED verdict line.
        self.assertGreater(
            output.index("---- failure summary"), output.index("FAILED (failures=1)")
        )

    def test_erroring_test_is_named_with_its_exception_line(self):
        tmp, module = _fixture(ERRORING_SUITE, "test_fixture_error")
        with tmp as start:
            stream = io.StringIO()
            rc = run_suite(start, label="fixture", stream=stream, environ={})
            output = stream.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn(
            f"ERROR: {_header(module, 'test_the_planted_error')} "
            "— RuntimeError: planted boom",
            output,
        )


class PassingSuiteSummary(unittest.TestCase):
    def test_passing_suite_emits_no_summary_and_exits_zero(self):
        tmp, _module = _fixture(PASSING_SUITE, "test_fixture_pass")
        with tmp as start:
            stream = io.StringIO()
            rc = run_suite(start, label="fixture", stream=stream, environ={})
            output = stream.getvalue()
        self.assertEqual(rc, 0)
        self.assertNotIn("failure summary", output)
        self.assertIn("OK", output)


class BlocklessFailure(unittest.TestCase):
    def test_a_suite_dying_without_blocks_is_named_as_such(self):
        tmp, _module = _fixture(DYING_SUITE, "test_fixture_dying")
        with tmp as start:
            stream = io.StringIO()
            rc = run_suite(start, label="fixture", stream=stream, environ={})
            output = stream.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn("---- failure summary: fixture ----", output)
        self.assertIn("no FAIL/ERROR blocks in its output to name", output)


class SummaryFiles(unittest.TestCase):
    def test_step_summary_file_receives_the_markdown_summary(self):
        tmp, module = _fixture(FAILING_SUITE, "test_fixture_fail")
        with tmp as start, tempfile.TemporaryDirectory() as out:
            step = Path(out) / "step-summary.md"
            stream = io.StringIO()
            rc = run_suite(
                start,
                label="fixture",
                stream=stream,
                environ={"GITHUB_STEP_SUMMARY": str(step)},
            )
            self.assertEqual(rc, 1)
            text = step.read_text(encoding="utf-8")
        self.assertIn("### Failing tests — fixture", text)
        self.assertIn(
            f"- FAIL: `{_header(module, 'test_the_planted_failure')}` "
            "— AssertionError: 5 != 4",
            text,
        )

    def test_collection_file_receives_the_plain_summary(self):
        tmp, _module = _fixture(FAILING_SUITE, "test_fixture_fail")
        with tmp as start, tempfile.TemporaryDirectory() as out:
            collected = Path(out) / "collected.txt"
            stream = io.StringIO()
            rc = run_suite(
                start,
                label="fixture",
                stream=stream,
                environ={"GAMERIGHT_FAILURE_SUMMARY": str(collected)},
            )
            self.assertEqual(rc, 1)
            text = collected.read_text(encoding="utf-8")
        self.assertIn("---- failure summary: fixture ----", text)
        self.assertIn("AssertionError: 5 != 4", text)

    def test_passing_suite_writes_neither_file(self):
        tmp, _module = _fixture(PASSING_SUITE, "test_fixture_pass")
        with tmp as start, tempfile.TemporaryDirectory() as out:
            step = Path(out) / "step-summary.md"
            collected = Path(out) / "collected.txt"
            stream = io.StringIO()
            rc = run_suite(
                start,
                label="fixture",
                stream=stream,
                environ={
                    "GITHUB_STEP_SUMMARY": str(step),
                    "GAMERIGHT_FAILURE_SUMMARY": str(collected),
                },
            )
            self.assertEqual(rc, 0)
            self.assertFalse(step.exists())
            self.assertFalse(collected.exists())


class ParseFailureBlocks(unittest.TestCase):
    def test_blocks_parse_and_lookalike_lines_do_not(self):
        text = (
            "some suite output\n"
            "FAIL: a printed lookalike, not a block header\n"
            "======================================================================\n"
            "FAIL: test_a (mod.Klass.test_a)\n"
            "----------------------------------------------------------------------\n"
            "Traceback (most recent call last):\n"
            "  File \"x.py\", line 1, in test_a\n"
            "AssertionError: 1 != 2\n"
            "\n"
            "======================================================================\n"
            "ERROR: test_b (mod.Klass.test_b)\n"
            "----------------------------------------------------------------------\n"
            "Traceback (most recent call last):\n"
            "RuntimeError: boom\n"
            "\n"
            "----------------------------------------------------------------------\n"
            "Ran 2 tests in 0.001s\n"
        )
        self.assertEqual(
            parse_failure_blocks(text),
            [
                ("FAIL", "test_a (mod.Klass.test_a)", "AssertionError: 1 != 2"),
                ("ERROR", "test_b (mod.Klass.test_b)", "RuntimeError: boom"),
            ],
        )


class MainEntry(unittest.TestCase):
    def test_main_returns_unittest_verdict(self):
        tmp, _module = _fixture(FAILING_SUITE, "test_fixture_fail")
        # main() reads the ambient environment: keep the caller's own
        # summary variables out of it, or a fixture's summary leaks
        # into the caller's collection (seen on PR #855's first CI
        # round, where the aggregated step exports the variable).
        environ = {
            key: value
            for key, value in os.environ.items()
            if key not in ("GAMERIGHT_FAILURE_SUMMARY", "GITHUB_STEP_SUMMARY")
        }
        with tmp as start:
            with mock.patch.dict(os.environ, environ, clear=True):
                with redirect_stderr(io.StringIO()) as captured:
                    rc = main(["-s", start, "--label", "fixture"])
            self.assertIn("---- failure summary: fixture ----", captured.getvalue())
        self.assertEqual(rc, 1)

    def test_main_refuses_a_missing_directory_in_plain_words(self):
        with redirect_stderr(io.StringIO()) as captured:
            rc = main(["-s", "/nonexistent-suite-dir-854"])
        self.assertEqual(rc, 1)
        self.assertIn("is not a directory; no suite ran", captured.getvalue())


if __name__ == "__main__":
    unittest.main()
