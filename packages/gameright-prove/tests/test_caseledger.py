"""Prove case ledger tests (issue #545, slice S2): the
fingerprints, the ledger rows and their judge stamps, and
the coverage read's unproved count over a real ledger.
Fixtures are shared with test_caserunner."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.prove import (
    case_fingerprint,
    prove_coverage,
    read_ledger,
    run_one_case,
)
from test_caserunner import FAKE_JUDGE, PY, make_tree, parse, run, write


class FingerprintTests(unittest.TestCase):
    DECL = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
    why: "first wording"
"""

    def test_fingerprint_is_stable(self):
        root = make_tree(self.DECL)
        case = parse(root)["guard"]
        first, problem = case_fingerprint(root, case)
        self.assertEqual(problem, "")
        second, _ = case_fingerprint(root, case)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_input_change_stales_and_only_that_case(self):
        decl = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""
        root = make_tree(decl)
        cases = parse(root)
        before = {cid: case_fingerprint(root, c)[0] for cid, c in cases.items()}
        write(root, "src/boot/main.gd", "extends Node\n# changed\n")
        after = {cid: case_fingerprint(root, c)[0] for cid, c in cases.items()}
        self.assertNotEqual(before["boot"], after["boot"])
        self.assertEqual(before["guard"], after["guard"])

    def test_declaration_change_stales_but_why_does_not(self):
        root = make_tree(self.DECL)
        case = parse(root)["guard"]
        first, _ = case_fingerprint(root, case)
        reworded = make_tree(self.DECL.replace("first wording", "second wording"))
        second, _ = case_fingerprint(reworded, parse(reworded)["guard"])
        self.assertEqual(first, second)
        rejudged = make_tree(self.DECL.replace("judge: result", "judge: exit"))
        third, _ = case_fingerprint(rejudged, parse(rejudged)["guard"])
        self.assertNotEqual(first, third)


class LedgerTests(unittest.TestCase):
    DECL = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
"""

    def test_rows_carry_the_judge_stamp_and_fingerprint(self):
        root = make_tree(self.DECL)
        case = parse(root)["guard"]
        outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")
        rows, problem = read_ledger(root)
        self.assertEqual(problem, "")
        assert rows is not None and len(rows) == 1
        row = rows[0]
        self.assertEqual(row.case, "guard")
        self.assertEqual(row.verdict, "PASS")
        self.assertEqual(row.judged_by, "gameright-prove")
        self.assertEqual(row.judge_version, "9.9.9-test")
        self.assertEqual(row.judge_via, "installed")
        self.assertEqual(row.judge, "result")
        self.assertEqual(row.fingerprint, case_fingerprint(root, case)[0])

    def test_latest_row_is_the_standing_verdict(self):
        root = make_tree(self.DECL)
        case = parse(root)["guard"]
        run(root, [case])
        write(root, "tools/pass_result.py", "import sys\nprint('RESULT FAIL now')\nsys.exit(1)\n")
        outcomes, _ = run(root, [case])
        self.assertEqual(outcomes[0].verdict, "FAIL")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 2
        self.assertEqual(rows[-1].verdict, "FAIL")

    def test_malformed_ledger_line_is_named(self):
        root = make_tree(self.DECL)
        run(root, [parse(root)["guard"]])
        ledger = root / "design/prove-ledger.jsonl"
        ledger.write_text(ledger.read_text(encoding="utf-8") + "not json\n", encoding="utf-8")
        rows, problem = read_ledger(root)
        self.assertIsNone(rows)
        self.assertIn("line 2", problem)

    def test_no_ledger_reads_as_none(self):
        root = make_tree(self.DECL)
        rows, problem = read_ledger(root)
        self.assertIsNone(rows)
        self.assertEqual(problem, "")


class CoverageLedgerTests(unittest.TestCase):
    DECL = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""

    def prove_all(self, root: Path) -> None:
        for case in parse(root).values():
            found = run_one_case(root, case.id, judge=FAKE_JUDGE)
            assert found.status == "PASS", found.lines

    def test_fully_proved_tree_reads_zero_unproved(self):
        root = make_tree(self.DECL)
        self.prove_all(root)
        found = prove_coverage(root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unproved"], 0)
        self.assertEqual(found.fields["uncovered"], 0)
        self.assertEqual(found.fields["unrouted"], 0)

    def test_one_changed_input_stales_exactly_its_case(self):
        root = make_tree(self.DECL)
        self.prove_all(root)
        write(root, "src/boot/main.gd", "extends Node\n# moved\n")
        found = prove_coverage(root)
        self.assertEqual(found.fields["unproved"], 1)
        body = "\n".join(found.lines)
        self.assertIn("boot (stale", body)
        self.assertNotIn("guard (stale", body)

    def test_standing_fail_counts_unproved_with_its_reason(self):
        decl = self.DECL.replace("pass_result.py", "fail_result.py")
        root = make_tree(decl)
        run_one_case(root, "boot", judge=FAKE_JUDGE)
        run_one_case(root, "guard", judge=FAKE_JUDGE)
        found = prove_coverage(root)
        self.assertEqual(found.fields["unproved"], 1)
        self.assertIn("guard (standing fail", "\n".join(found.lines))

    def test_malformed_ledger_refuses_the_read(self):
        root = make_tree(self.DECL)
        write(root, "design/prove-ledger.jsonl", "garbage\n")
        found = prove_coverage(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "prove-ledger-unusable")


if __name__ == "__main__":
    unittest.main()
