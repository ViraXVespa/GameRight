"""Prove case execution tests (issue #545, slice S2): the
judge kinds over project commands and registered checks,
and the unrunnable class. Fixtures are shared with
test_caserunner."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import platformfact
from gameright.prove import caserunner
from gameright.prove.prove import execute_cases, prove_cases, read_ledger
from test_caseledger import LedgerTests
from test_caserunner import FAKE_JUDGE, PY, make_tree, parse, run, write


class JudgeTests(unittest.TestCase):
    def verdict(self, spec: str, **kwargs) -> tuple[str, str]:
        root = make_tree(f"cases:\n  one:\n{spec}")
        outcomes, problem = run(root, [parse(root)["one"]], **kwargs)
        self.assertEqual(problem, "")
        self.assertEqual(len(outcomes), 1)
        return outcomes[0].verdict, outcomes[0].detail

    def test_exit_judge_pass_and_fail(self):
        self.assertEqual(
            self.verdict(f'    covers: [boot]\n    run: \'{PY} tools/exit_ok.py\'\n    judge: exit')[0],
            "PASS",
        )
        verdict, detail = self.verdict(
            f'    covers: [boot]\n    run: \'{PY} tools/exit_bad.py\'\n    judge: exit'
        )
        self.assertEqual((verdict, detail), ("FAIL", "exit 3"))

    def test_result_judge_reads_the_runs_own_verdict(self):
        self.assertEqual(
            self.verdict(f'    covers: [combat]\n    run: \'{PY} tools/pass_result.py\'\n    judge: result')[0],
            "PASS",
        )
        verdict, detail = self.verdict(
            f'    covers: [combat]\n    run: \'{PY} tools/fail_result.py\'\n    judge: result'
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("the thing broke", detail)

    def test_result_judge_without_a_verdict_fails_in_words(self):
        verdict, detail = self.verdict(
            f'    covers: [combat]\n    run: \'{PY} tools/no_verdict.py\'\n    judge: result'
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("no RESULT verdict", detail)

    def test_result_judge_disagreement_fails(self):
        verdict, detail = self.verdict(
            f'    covers: [combat]\n    run: \'{PY} tools/disagree.py\'\n    judge: result'
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("disagree", detail)

    def test_result_judge_skip_stands_as_a_skip(self):
        verdict, _ = self.verdict(
            f'    covers: [combat]\n    run: \'{PY} tools/skip_result.py\'\n    judge: result'
        )
        self.assertEqual(verdict, "SKIPPED")

    def test_expect_judge_needles(self):
        spec = (
            f'    covers: [boot]\n    run: \'{PY} tools/exit_ok.py\'\n'
            "    judge: expect\n"
            '    expect_present: ["booting clean"]\n'
            '    expect_absent: ["SCRIPT ERROR"]\n'
        )
        self.assertEqual(self.verdict(spec)[0], "PASS")
        missing = spec.replace('"booting clean"', '"never printed"')
        verdict, detail = self.verdict(missing)
        self.assertEqual(verdict, "FAIL")
        self.assertIn("never printed", detail)
        forbidden = spec.replace('"SCRIPT ERROR"', '"booting clean"')
        verdict, detail = self.verdict(forbidden)
        self.assertEqual(verdict, "FAIL")
        self.assertIn("forbidden", detail)

    def test_missing_command_is_unrunnable(self):
        verdict, detail = self.verdict(
            '    covers: [boot]\n    run: "no-such-binary-xyz --run"\n    judge: exit'
        )
        self.assertEqual(verdict, "UNRUNNABLE")
        self.assertIn("could not be run", detail)

    def test_timeout_is_unrunnable(self):
        verdict, detail = self.verdict(
            f'    covers: [boot]\n    run: \'{PY} tools/sleeper.py\'\n    judge: exit',
            timeout=1,
        )
        self.assertEqual(verdict, "UNRUNNABLE")
        self.assertIn("timed out", detail)

    def test_check_case_runs_the_named_check(self):
        root = make_tree(
            "cases:\n  suite:\n    covers: [combat]\n"
            '    when: ["*"]\n    run: selftests\n    judge: exit\n'
        )
        write(root, "tests/test_ok.py", "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")
        outcomes, problem = run(root, [parse(root)["suite"]])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")
        write(root, "tests/test_ok.py", "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(False)\n")
        outcomes, _ = run(root, [parse(root)["suite"]])
        self.assertEqual(outcomes[0].verdict, "FAIL")

    def test_skipped_case_records_with_its_reason(self):
        root = make_tree(
            "cases:\n  later:\n    covers: [boot]\n"
            '    when: ["*"]\n    run: catalogs\n    judge: exit\n'
            '    skip: "the boot fixture is not built yet"\n'
        )
        case = parse(root)["later"]
        outcomes, problem = execute_cases(root, [], [case], judge=FAKE_JUDGE)
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "SKIPPED")
        self.assertEqual(outcomes[0].detail, "the boot fixture is not built yet")
        rows, _ = read_ledger(root)
        assert rows is not None
        self.assertEqual(rows[0].verdict, "SKIPPED")

    def test_unnamed_judge_refuses_before_anything_runs(self):
        root = make_tree(LedgerTests.DECL)
        case = parse(root)["guard"]
        original = caserunner.judge_for
        caserunner.judge_for = lambda module: None
        try:
            outcomes, problem = execute_cases(root, [case], [])
        finally:
            caserunner.judge_for = original
        self.assertEqual(outcomes, [])
        self.assertIn("cannot name its judging install", problem)
        self.assertFalse((root / "design/prove-ledger.jsonl").exists())


if __name__ == "__main__":
    unittest.main()


class QuotedCommandTests(unittest.TestCase):
    """Issue #925: a case whose run carries a quoted
    argument, declared the YAML-canonical way — a
    double-quoted scalar with escaped quotes — executes
    as written, and a command whose quoting does not
    close is refused at declaration, by name."""

    def test_escaped_double_quoted_run_executes_as_written(self):
        # The declaration text as it stands in the file:
        # run: "PY -c \"print('12 cases')\"" — the reader
        # decodes the escapes, the executor's shell split
        # then keeps the code one argument.
        # The declaration is double-quoted, so the reader
        # decodes its escapes: the interpreter path stands
        # in it with its backslashes doubled, or the
        # decoding eats them — on a Windows host the path
        # is backslashes all the way down.
        written_py = PY.replace("\\", "\\\\")
        decl = (
            "cases:\n  inline:\n    covers: [boot]\n"
            f'    run: "{written_py} -c \\"print(\'12 cases\')\\""\n'
            "    judge: expect\n"
            '    expect_present: ["12 cases"]\n'
        )
        root = make_tree(decl)
        case = parse(root)["inline"]
        self.assertEqual(case.run, f"{PY} -c \"print('12 cases')\"")
        outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")

    def test_single_quoted_run_executes_as_written(self):
        decl = (
            "cases:\n  inline:\n    covers: [boot]\n"
            f"    run: '{PY} -c \"print(12)\"'\n"
            "    judge: expect\n"
            '    expect_present: ["12"]\n'
        )
        root = make_tree(decl)
        outcomes, problem = run(root, [parse(root)["inline"]])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")

    def test_unbalanced_quote_refused_at_declaration(self):
        root = make_tree(
            "cases:\n  bad:\n    covers: [boot]\n"
            '    run: python3 -c "print(1)\n'
            "    judge: exit\n"
        )
        cases, problem = prove_cases(root)
        self.assertIsNone(cases)
        self.assertIn("'bad'", problem)
        self.assertIn("quoting does not close", problem)


class WindowsGrammarTests(unittest.TestCase):
    """Issue #946: the case runner's split follows the
    platform's grammar (platformfact.split_command). Under
    the Windows grammar a backslash is a path character:
    a declared Windows path reaches its command intact,
    where the POSIX split eats the backslashes; the
    declaration refusal names the grammar it judged by."""

    def windows(self):
        return mock.patch.object(
            platformfact, "detect_platform", lambda: "windows")

    def test_a_backslash_argument_arrives_intact(self):
        # The interpreter path stands in the double-quoted
        # declaration with its backslashes doubled, as in
        # the quoted-command witness above: the reader's
        # decoding would otherwise eat them.
        written_py = PY.replace("\\", "\\\\")
        decl = (
            "cases:\n  inline:\n    covers: [boot]\n"
            f'    run: "{written_py} -c \\"import sys; print(sys.argv[1])\\" '
            '\\"C:\\\\games\\\\wdb\\\\check.py\\""\n'
            "    judge: expect\n"
            '    expect_present: ["C:\\games\\wdb\\check.py"]\n'
        )
        root = make_tree(decl)
        with self.windows():
            case = parse(root)["inline"]
            outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")

    def test_a_bare_windows_path_is_a_command_form(self):
        decl = (
            "cases:\n  tool:\n    covers: [boot]\n"
            '    run: "C:\\\\tools\\\\check"\n'
            "    judge: exit\n"
        )
        root = make_tree(decl)
        with self.windows():
            case = parse(root)["tool"]
        self.assertEqual(case.run, "C:\\tools\\check")
        self.assertEqual(case.run_kind, "command")

    def test_the_refusal_names_the_windows_grammar(self):
        root = make_tree(
            "cases:\n  bad:\n    covers: [boot]\n"
            '    run: python3 -c "print(1)\n'
            "    judge: exit\n"
        )
        with self.windows():
            cases, problem = prove_cases(root)
        self.assertIsNone(cases)
        self.assertIn("quoting does not close", problem)
        self.assertIn("Windows quoting", problem)

    def test_the_refusal_names_the_posix_grammar_off_windows(self):
        root = make_tree(
            "cases:\n  bad:\n    covers: [boot]\n"
            '    run: python3 -c "print(1)\n'
            "    judge: exit\n"
        )
        with mock.patch.object(
                platformfact, "detect_platform", lambda: "linux"):
            cases, problem = prove_cases(root)
        self.assertIsNone(cases)
        self.assertIn("POSIX quoting", problem)

