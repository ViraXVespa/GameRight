"""Verdict addresses and selection by address (issue #1227):
the umbrella's verdict lines carry the whole door.job where
the tree's routes state the job — the check's job from
prove's own division of its work, a case's the cases job —
checked against the map at the read, the door alone where
the joined door carries no such job; the ledger rows record
the same address; and `prove prove --job` runs exactly the
work standing at the named address.

The join stays the tree's stated form, never a guess: the
fixtures declare their own doors and jobs, and the
degradation tests pin the door-only stamp where a door
states no jobs, or no job of the work's name.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.found import Found
from gameright.prove.cases import prove_cases
from gameright.prove.doorjoin import (
    case_addresses,
    check_addresses,
    routes_jobs_by_door,
    routes_join,
)
from gameright.prove.jobrun import prove_job
from gameright.prove.prove import prove_diff, read_ledger, run_one_case
from test_caserunner import FAKE_JUDGE, git, write
from test_doorjoin import ROUTES as ROUTES_NO_JOBS
from test_prove import stub_godot_toolset


ROUTES = """version: 1
doors:
  prove:
    file: docs/prove.md
    read_when: the prove checks or the diff-driven umbrella
    systems: [gameright-prove]
    jobs:
      static-checks: docs/prove.md
      selection: docs/prove.md
      cases: docs/prove.md
      triage: docs/prove.md
      ruleset: docs/prove.md
  godot:
    file: docs/godot.md
    read_when: the Godot toolset or the godot-qa kit
    systems: [gameright-godot]
    jobs:
      script-cap: docs/godot.md
      runtime-gates: docs/godot.md
  godot-ship:
    file: docs/godot-ship.md
    read_when: the ship group, web export, or post-export stamping
    systems: [gameright-godot]
    jobs:
      targets: docs/godot-ship.md
      export: docs/godot-ship.md
  fight:
    file: docs/fight.md
    read_when: the fighting
    systems: [combat]
    jobs: {}
doorless_systems: [boot]
"""

CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
| gameright-prove — the prove package | `packages/gameright-prove/` |
"""


def routes_tree(routes_text: str | None = ROUTES) -> Path:
    root = Path(tempfile.mkdtemp())
    if routes_text is not None:
        write(root, "design/routes.yaml", routes_text)
    return root


class JobsReadTests(unittest.TestCase):
    def test_jobs_read_in_declaration_order(self):
        jobs = routes_jobs_by_door(routes_tree())
        self.assertEqual(
            jobs["prove"],
            ("static-checks", "selection", "cases", "triage", "ruleset"),
        )
        self.assertEqual(jobs["godot"], ("script-cap", "runtime-gates"))
        self.assertEqual(jobs["godot-ship"], ("targets", "export"))
        # A door stating no jobs is absent, not empty-stamped.
        self.assertNotIn("fight", jobs)

    def test_a_malformed_jobs_shape_reads_no_jobs(self):
        root = routes_tree(
            "version: 1\n"
            "doors:\n"
            "  prove:\n"
            "    file: docs/prove.md\n"
            "    systems: [gameright-prove]\n"
            "    jobs: [static-checks, cases]\n"
        )
        self.assertEqual(routes_jobs_by_door(root), {})

    def test_no_routes_reads_no_jobs(self):
        self.assertEqual(routes_jobs_by_door(routes_tree(None)), {})


class CheckAddressTests(unittest.TestCase):
    def test_each_check_stands_at_its_job_under_its_door(self):
        addresses = check_addresses(
            routes_join(routes_tree()), routes_jobs_by_door(routes_tree())
        )
        self.assertEqual(addresses["file-cap"], ("prove.static-checks",))
        self.assertEqual(addresses["mcp-parity"], ("prove.static-checks",))
        self.assertEqual(addresses["selftests"], ("prove.static-checks",))
        self.assertEqual(addresses["word-ban"], ("prove.static-checks",))
        self.assertEqual(addresses["diff-drift"], ("prove.selection",))
        self.assertEqual(addresses["diff-stale"], ("prove.selection",))
        # script-cap is the godot door's job of its own name;
        # godot-ship joins the same row but carries no such
        # job, so its stamp stays the door alone.
        self.assertEqual(
            addresses["script-cap"], ("godot.script-cap", "godot-ship")
        )
        self.assertEqual(
            addresses["gd-load"], ("godot.runtime-gates", "godot-ship")
        )
        self.assertEqual(len(addresses), 14)

    def test_a_door_stating_no_jobs_keeps_the_door_stamp(self):
        root = routes_tree(ROUTES_NO_JOBS)
        addresses = check_addresses(routes_join(root), routes_jobs_by_door(root))
        self.assertEqual(addresses["file-cap"], ("prove",))
        self.assertEqual(addresses["script-cap"], ("godot", "godot-ship"))


class CaseAddressTests(unittest.TestCase):
    DECL = """cases:
  own-guard:
    covers: [gameright-prove]
    when: ["packages/gameright-prove/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  fight-guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
"""

    def _cases(self, root: Path):
        write(root, "design/code-map.md", CODE_MAP)
        write(root, "design/prove_cases.yaml", self.DECL)
        cases, problem = prove_cases(root)
        assert problem == "", problem
        assert cases is not None
        return {case.id: case for case in cases}

    def test_a_case_stands_at_the_cases_job_of_its_areas_door(self):
        root = routes_tree()
        cases = self._cases(root)
        join = routes_join(root)
        jobs = routes_jobs_by_door(root)
        self.assertEqual(
            case_addresses(cases["own-guard"], join, jobs), ("prove.cases",)
        )
        # The fight door states no jobs: the door alone.
        self.assertEqual(
            case_addresses(cases["fight-guard"], join, jobs), ("fight",)
        )


def stamped_tree() -> Path:
    """A git tree whose change set selects a static check, a
    selection check and a declared case — the mixed report
    the stamp tests read."""
    root = routes_tree()
    write(root, "design/code-map.md", CODE_MAP)
    write(
        root,
        "design/prove_cases.yaml",
        "cases:\n  guard:\n    covers: [combat]\n"
        '    when: ["src/combat/*"]\n'
        f"    run: '{sys.executable} tools/pass_result.py'\n"
        "    judge: result\n",
    )
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "tools/pass_result.py", "print('RESULT PASS')\n")
    write(root, "scripts/small.py", "x = 1\n")
    git(root, "init", "-q", ".")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "baseline")
    return root


class UmbrellaStampTests(unittest.TestCase):
    def test_verdict_lines_carry_the_whole_address(self):
        root = stamped_tree()
        write(root, "scripts/small.py", "x = 2\n")
        write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
        found = prove_diff(root)
        lines = found.lines
        floor = [ln for ln in lines if ln.startswith("check floor-check:")]
        self.assertEqual(len(floor), 1)
        self.assertIn("door: prove.static-checks", floor[0])
        stale = [ln for ln in lines if ln.startswith("check diff-stale:")]
        self.assertEqual(len(stale), 1)
        self.assertIn("door: prove.selection", stale[0])
        case_lines = [ln for ln in lines if ln.startswith("case guard:")]
        self.assertEqual(len(case_lines), 1)
        self.assertTrue(
            case_lines[0].startswith("case guard: PASS (door: fight)"),
            case_lines[0],
        )

    def test_the_ledger_row_records_the_address(self):
        root = stamped_tree()
        write(
            root,
            "design/prove_cases.yaml",
            "cases:\n  own-guard:\n    covers: [gameright-prove]\n"
            '    when: ["packages/gameright-prove/*"]\n'
            f"    run: '{sys.executable} tools/pass_result.py'\n"
            "    judge: result\n",
        )
        found = run_one_case(root, "own-guard", judge=FAKE_JUDGE)
        self.assertEqual(found.status, "PASS")
        rows, problem = read_ledger(root)
        assert problem == "", problem
        assert rows is not None
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].address, "prove.cases")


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
