import sys
import unittest
from pathlib import Path
from gameright.core.found import Found
from gameright.prove.jobrun import prove_job
from gameright.prove.prove import prove_diff, read_ledger, run_one_case
from test_caserunner import FAKE_JUDGE, git, write
from test_prove import stub_godot_toolset
from test_prove_address_UmbrellaStampTests import CODE_MAP, routes_tree


def job_tree() -> Path:
    """A committed tree with two cases at two addresses and
    a clean working tree — the selection tests' ground."""
    root = routes_tree()
    write(root, "design/code-map.md", CODE_MAP)
    write(
        root,
        "design/prove_cases.yaml",
        "cases:\n"
        "  own-guard:\n    covers: [gameright-prove]\n"
        '    when: ["packages/gameright-prove/*"]\n'
        f"    run: '{sys.executable} tools/pass_result.py'\n"
        "    judge: result\n"
        "  fight-guard:\n    covers: [combat]\n"
        '    when: ["src/combat/*"]\n'
        f"    run: '{sys.executable} tools/pass_result.py'\n"
        "    judge: result\n",
    )
    write(root, "tools/pass_result.py", "print('RESULT PASS')\n")
    write(root, "scripts/small.py", "x = 1\n")
    git(root, "init", "-q", ".")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "baseline")
    return root


class JobSelectionTests(unittest.TestCase):
    def test_selection_address_runs_exactly_the_addressed_checks(self):
        found = prove_job(job_tree(), "prove.selection")
        self.assertEqual(found.status, "PASS")
        check_lines = [ln for ln in found.lines if ln.startswith("check ")]
        self.assertEqual(
            {ln.split(":")[0] for ln in check_lines},
            {"check diff-drift", "check diff-claim", "check diff-stale"},
        )
        for line in check_lines:
            self.assertIn("door: prove.selection", line)
        self.assertEqual(found.fields["checks"], 3)
        self.assertNotIn("cases", found.fields)

    def test_cases_address_runs_exactly_the_addressed_case(self):
        root = job_tree()
        found = prove_job(root, "prove.cases")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["cases"], 1)
        self.assertEqual(found.fields["cases_run"], 1)
        body = "\n".join(found.lines)
        self.assertIn("case own-guard: PASS (door: prove.cases)", body)
        self.assertNotIn("fight-guard", body)
        rows, problem = read_ledger(root)
        assert problem == "", problem
        assert rows is not None
        self.assertEqual([row.case for row in rows], ["own-guard"])
        self.assertEqual(rows[0].address, "prove.cases")

    def test_a_bare_door_runs_every_address_under_it(self):
        found = prove_job(job_tree(), "prove")
        body = "\n".join(found.lines)
        self.assertIn("case own-guard: PASS (door: prove.cases)", body)
        self.assertNotIn("fight-guard", body)
        check_lines = [ln for ln in found.lines if ln.startswith("check ")]
        self.assertTrue(check_lines)
        for line in check_lines:
            self.assertIn("door: prove.", line)

    def test_an_address_over_no_work_is_an_info_not_a_pass(self):
        found = prove_job(job_tree(), "prove.triage")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checks"], 0)
        self.assertFalse(
            any(ln.startswith("check ") for ln in found.lines)
        )

    def test_an_unknown_door_is_refused_naming_the_doors(self):
        found = prove_job(job_tree(), "nope.cases")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-such-door")
        self.assertIn("prove", found.lines[0])

    def test_an_unknown_job_is_refused_naming_the_doors_jobs(self):
        found = prove_job(job_tree(), "prove.nope")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-such-job")
        self.assertIn("static-checks", found.lines[0])

    def test_a_malformed_address_is_refused(self):
        for address in ("prove.", ".cases", "prove.cases.extra", ""):
            found = prove_job(job_tree(), address)
            self.assertEqual(found.status, "FAIL", address)
            self.assertEqual(
                found.fields["error"], "malformed-address", address
            )

    def test_case_and_job_together_are_refused(self):
        found = prove_diff(job_tree(), case_id="own-guard", job="prove.cases")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "two-selectors")

    def test_an_addressed_gate_waits_for_the_gates_flag(self):
        found = prove_job(job_tree(), "godot.runtime-gates")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checks"], 0)
        self.assertTrue(
            any("not run" in ln and "--gates" in ln for ln in found.lines),
            found.lines,
        )

    def test_an_addressed_gate_runs_under_the_gates_flag(self):
        def fake_gd_load(root, *, base=None, timeout=120):
            return Found(
                lines=["gd-load: the fixture loads"],
                status="PASS",
                fields={"scripts": 0},
            )

        stub_godot_toolset(self, gd_load=fake_gd_load)
        found = prove_job(job_tree(), "godot.runtime-gates", gates=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checks"], 1)
        self.assertIn(
            "check gd-load: PASS (door: godot.runtime-gates, door: godot-ship)",
            found.lines,
        )


if __name__ == "__main__":
    unittest.main()
