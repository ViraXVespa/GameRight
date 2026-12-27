"""Contract kit tests: RESULT line, exit codes, and the stdout budget."""
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import contract
from gameright.core.registry import GROUP_NAMES, load_registry


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


class ResultLineTests(unittest.TestCase):
    def test_format_plain_fields(self):
        self.assertEqual(
            contract.format_result("PASS", files=3, mode="fast"),
            "RESULT PASS files=3 mode=fast",
        )

    def test_format_quotes_values_with_spaces(self):
        self.assertEqual(
            contract.format_result("INFO", note="two words"),
            'RESULT INFO note="two words"',
        )

    def test_unknown_status_rejected(self):
        with self.assertRaises(ValueError):
            contract.format_result("MAYBE")

    def test_exit_code_mapping(self):
        self.assertEqual(contract.exit_for("PASS"), 0)
        self.assertEqual(contract.exit_for("INFO"), 0)
        self.assertEqual(contract.exit_for("FAIL"), 1)
        self.assertEqual(contract.EXIT_USAGE, 2)


class WholeBodyTests(unittest.TestCase):
    @unittest.skipUnless(_full_surface(), "needs every toolset installed (full-install job)")
    def test_whole_body_commands_named_in_the_ids_own_form(self):
        # Issue #2126: the set both dispatchers read, in the
        # space form Command.id carries — the dot form the old
        # slice exemption compared never matched an id, so the
        # exemption stood dead. The set is declared on the
        # definitions (Command.whole_body, issue #2237); this
        # read composes it from the registry.
        self.assertEqual(
            frozenset(
                c.id for c in load_registry().commands() if c.whole_body
            ),
            frozenset({"slice expand", "prove prove", "prove re-gate"}),
        )

    def test_whole_body_budget_serves_an_over_budget_body_whole(self):
        stream = io.StringIO()
        reporter = contract.Reporter(
            stream,
            max_lines=contract.WHOLE_BODY_MAX_LINES,
            max_bytes=contract.WHOLE_BODY_MAX_BYTES,
        )
        for i in range(60):
            reporter.line(f"line {i}")
        code = reporter.finish("INFO")
        self.assertEqual(code, 0)
        lines = stream.getvalue().splitlines()
        self.assertEqual(len(lines), 61)
        self.assertEqual(lines[-1], "RESULT INFO")


class BudgetTests(unittest.TestCase):
    def test_under_budget_prints_everything_then_result(self):
        stream = io.StringIO()
        reporter = contract.Reporter(stream, max_lines=5, max_bytes=1000)
        reporter.line("one")
        reporter.line("two")
        code = reporter.finish("PASS", n=2)
        self.assertEqual(code, 0)
        self.assertEqual(
            stream.getvalue().splitlines(),
            ["one", "two", "RESULT PASS n=2"],
        )

    def test_line_budget_truncates_and_result_stays_last(self):
        stream = io.StringIO()
        reporter = contract.Reporter(stream, max_lines=3, max_bytes=100_000)
        for i in range(10):
            reporter.line(f"line {i}")
        code = reporter.finish("INFO")
        self.assertEqual(code, 0)
        lines = stream.getvalue().splitlines()
        self.assertEqual(lines[:3], ["line 0", "line 1", "line 2"])
        self.assertIn("7 line(s) omitted", lines[3])
        self.assertEqual(lines[-1], "RESULT INFO")

    def test_byte_budget_truncates(self):
        stream = io.StringIO()
        reporter = contract.Reporter(stream, max_lines=100, max_bytes=12)
        reporter.line("12345")  # 6 bytes with newline
        reporter.line("12345")  # would reach 12 — fits exactly? 6+6=12, kept
        reporter.line("x")  # over budget
        reporter.finish("PASS")
        lines = stream.getvalue().splitlines()
        self.assertEqual(lines[0], "12345")
        self.assertIn("omitted", lines[-2])
        self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_overflow_writes_full_body_and_names_the_file(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "logs" / "run.txt"
            stream = io.StringIO()
            reporter = contract.Reporter(
                stream, max_lines=2, max_bytes=100_000, overflow_path=target
            )
            for i in range(5):
                reporter.line(f"row {i}")
            reporter.finish("FAIL", bad=1)
            self.assertEqual(
                target.read_text(encoding="utf-8").splitlines(),
                [f"row {i}" for i in range(5)],
            )
            note = stream.getvalue().splitlines()[-2]
            self.assertIn(f"detail={target}", note)

    def test_no_overflow_file_written_when_body_fits(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "run.txt"
            reporter = contract.Reporter(
                io.StringIO(), max_lines=10, overflow_path=target
            )
            reporter.line("short")
            reporter.finish("PASS")
            self.assertFalse(target.exists())

    def test_run_helper_returns_handler_exit_code(self):
        def body(out):
            out.line("hello")
            return "FAIL", {"why": "test"}

        stream = io.StringIO()
        code = contract.run(body, stream=stream)
        self.assertEqual(code, 1)
        self.assertEqual(stream.getvalue().splitlines()[-1], "RESULT FAIL why=test")


if __name__ == "__main__":
    unittest.main()
