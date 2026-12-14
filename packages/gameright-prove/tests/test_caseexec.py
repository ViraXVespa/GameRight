"""Prove case execution tests (issue #545, slice S2): the
judge kinds over project commands and registered checks,
and the unrunnable class. Fixtures are shared with
test_caserunner."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove import caserunner
from gameright.prove.prove import execute_cases, read_ledger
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
            self.verdict(f'    covers: [boot]\n    run: "{PY} tools/exit_ok.py"\n    judge: exit')[0],
            "PASS",
        )
        verdict, detail = self.verdict(
            f'    covers: [boot]\n    run: "{PY} tools/exit_bad.py"\n    judge: exit'
        )
        self.assertEqual((verdict, detail), ("FAIL", "exit 3"))

    def test_result_judge_reads_the_runs_own_verdict(self):
        self.assertEqual(
            self.verdict(f'    covers: [combat]\n    run: "{PY} tools/pass_result.py"\n    judge: result')[0],
            "PASS",
        )
        verdict, detail = self.verdict(
            f'    covers: [combat]\n    run: "{PY} tools/fail_result.py"\n    judge: result'
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("the thing broke", detail)

    def test_result_judge_without_a_verdict_fails_in_words(self):
        verdict, detail = self.verdict(
            f'    covers: [combat]\n    run: "{PY} tools/no_verdict.py"\n    judge: result'
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("no RESULT verdict", detail)

    def test_result_judge_disagreement_fails(self):
        verdict, detail = self.verdict(
            f'    covers: [combat]\n    run: "{PY} tools/disagree.py"\n    judge: result'
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("disagree", detail)

    def test_result_judge_skip_stands_as_a_skip(self):
        verdict, _ = self.verdict(
            f'    covers: [combat]\n    run: "{PY} tools/skip_result.py"\n    judge: result'
        )
        self.assertEqual(verdict, "SKIPPED")

    def test_expect_judge_needles(self):
        spec = (
            f'    covers: [boot]\n    run: "{PY} tools/exit_ok.py"\n'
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
            f'    covers: [boot]\n    run: "{PY} tools/sleeper.py"\n    judge: exit',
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

    def test_shot_case_is_unrunnable_until_s3(self):
        verdict, detail = self.verdict(
            "    covers: [boot]\n    judge: shot\n    flow: camp-mark-matrix"
        )
        self.assertEqual(verdict, "UNRUNNABLE")
        self.assertIn("S3", detail)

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
