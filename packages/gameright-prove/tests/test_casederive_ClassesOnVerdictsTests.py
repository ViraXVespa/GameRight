import json
import tempfile
import unittest
from pathlib import Path
from gameright.prove.prove import (
    case_universe,
    cases_listing,
    derive_cases,
    prove_cases,
    prove_coverage,
    prove_diff,
    read_ledger,
    run_one_case,
)
from test_caserunner import FAKE_JUDGE, PY, git, make_tree, run, write
from test_casederive_DerivedSurfaceTests import CLASSES_DECL


class ClassesOnVerdictsTests(unittest.TestCase):
    def test_fail_row_carries_the_classes_a_pass_row_does_not(self):
        root = make_tree(CLASSES_DECL)
        cases, problem = prove_cases(root)
        assert problem == "" and cases is not None
        outcomes, problem = run(root, cases)
        self.assertEqual(problem, "")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 2
        by_case = {row.case: row for row in rows}
        self.assertEqual(by_case["guard"].verdict, "FAIL")
        self.assertEqual(by_case["guard"].classes, "drift, stale")
        self.assertEqual(by_case["boot"].verdict, "PASS")
        self.assertEqual(by_case["boot"].classes, "")

    def test_coverage_names_the_standing_fail_classes(self):
        root = make_tree(CLASSES_DECL)
        cases, _p = prove_cases(root)
        run(root, cases or [])
        body = "\n".join(prove_coverage(root).lines)
        self.assertIn("guard (standing fail", body)
        self.assertIn("failure classes: drift, stale", body)

    def test_umbrella_aggregates_case_failure_classes(self):
        root = make_tree(CLASSES_DECL)
        # The script passes as committed; the change set
        # below is what breaks it. (A red already standing
        # at the base is carried, not taxed — issue #747 —
        # and its classes stay out of the run's aggregate;
        # that half is pinned in test_prove_selection.)
        write(root, "tools/fail_result.py", "print('RESULT PASS')\n")
        git(root, "init", "-q", ".")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "baseline")
        write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
        write(
            root, "tools/fail_result.py",
            "import sys\nprint('RESULT FAIL the thing broke')\nsys.exit(1)\n",
        )
        found = prove_diff(root)
        self.assertEqual(found.fields["cases_failed"], 1)
        self.assertEqual(found.fields["failed_classes"], ["drift", "stale"])
        self.assertIn("case guard: FAIL (drift, stale)", "\n".join(found.lines))

    def test_pre_s4_rows_read_with_defaults(self):
        root = Path(tempfile.mkdtemp())
        row = {
            "case": "guard", "verdict": "PASS", "fingerprint": "abc",
            "judge": "exit", "judged_by": "gameright-prove",
            "judge_version": "0.3.2", "judge_via": "installed",
            "at": "2026-12-14T00:00:00Z", "detail": "exit 0",
        }
        write(root, "design/prove-ledger.jsonl", json.dumps(row) + "\n")
        rows, problem = read_ledger(root)
        self.assertEqual(problem, "")
        assert rows is not None
        self.assertEqual(rows[0].origin, "declared")
        self.assertEqual(rows[0].classes, "")
        self.assertEqual(rows[0].mark, "")

    def test_forged_origin_refuses_the_ledger(self):
        root = Path(tempfile.mkdtemp())
        row = {
            "case": "guard", "verdict": "PASS", "fingerprint": "abc",
            "judge": "exit", "judged_by": "gameright-prove",
            "judge_version": "0.3.2", "judge_via": "installed",
            "at": "2026-12-14T00:00:00Z", "detail": "exit 0",
            "origin": "handwritten",
        }
        write(root, "design/prove-ledger.jsonl", json.dumps(row) + "\n")
        rows, problem = read_ledger(root)
        self.assertIsNone(rows)
        self.assertIn("origin", problem)


if __name__ == "__main__":
    unittest.main()
