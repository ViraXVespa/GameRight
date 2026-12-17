"""Prove derivation + classes tests (issue #545, slice S4):
cases derived from the shot flows on disk, declarations as
overrides/skips by identity, failure classes recorded on
the verdicts. The shot adapter's run is stubbed at its own
seam (the live run is the slice's proof on the PR)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot-shot" / "src"))

from gameright.godot_shot import caserun
from gameright.godot_shot.caserun import ShotCaseResult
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


CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| ui — the screens | `src/ui/` |
"""

STATES = {
    "sources": [{"glob": "scripts/ui/**/*.gd", "regex": 'mode\\s*=\\s*"(\\w+)"', "prefix": "ui:"}],
    "ignore": {},
}


def flow_data(name: str, state: str) -> dict:
    return {
        "name": name,
        "covers": [f"ui:{state}"],
        "steps": [
            {"op": "assert", "target": "host.ui.mode", "equals": state},
            {"op": "shot", "name": state},
        ],
    }


def make_flow_tree(declaration: str | None = None, code_map: bool = True) -> Path:
    root = Path(tempfile.mkdtemp())
    if code_map:
        write(root, "design/code-map.md", CODE_MAP)
    if declaration is not None:
        write(root, "design/prove_cases.yaml", declaration)
    write(root, "src/ui/panel.gd", "extends Node\n")
    write(root, "scripts/ui/progress_ui.gd",
          'func open():\n\tmode = "shop"\n\tmode = "gear"\n\tmode = "map"\n')
    write(root, "tools/data/shot-flows/states.json", json.dumps(STATES))
    for name, state in (("pause", "shop"), ("mapflow", "map")):
        write(root, f"tools/data/shot-flows/{name}.json",
              json.dumps(flow_data(name, state)))
    return root


class StubbedRun:
    """The adapter's run, replaced: a clean PASS carrying
    the flow's real cover, from the real adapter."""

    def __init__(self):
        self.real = caserun.run_shot_case

    def __call__(self, root, name, timeout=300):
        states, _declared, problem = caserun.flow_cover(root, name)
        if problem:
            return ShotCaseResult("UNRUNNABLE", problem)
        return ShotCaseResult("PASS", f"flow {name} ran clean (stubbed)", [], states or [], [])

    def install(self):
        caserun.run_shot_case = self

    def restore(self):
        caserun.run_shot_case = self.real


class DerivationTests(unittest.TestCase):
    def test_flows_derive_their_cases(self):
        derived = derive_cases(make_flow_tree())
        self.assertEqual([c.id for c in derived], ["shot-mapflow", "shot-pause"])
        pause = derived[1]
        self.assertEqual(pause.judge, "shot")
        self.assertEqual(pause.flow, "pause")
        self.assertEqual(pause.when, ("tools/data/shot-flows/pause.json",))
        self.assertEqual(pause.covers, ())
        self.assertEqual(pause.origin, "derived")
        self.assertEqual(pause.state, "live")

    def test_universe_without_declaration_is_the_derived_set(self):
        universe, declared, problem = case_universe(make_flow_tree())
        self.assertEqual(problem, "")
        self.assertEqual(declared, [])
        self.assertEqual(
            [c.id for c in universe or []], ["shot-mapflow", "shot-pause"]
        )

    def test_declaration_overrides_by_identity(self):
        decl = """cases:
  shot-pause:
    covers: [ui]
    when: ["src/ui/*"]
    judge: shot
    flow: pause
    classes: [drift]
"""
        universe, _d, problem = case_universe(make_flow_tree(decl))
        self.assertEqual(problem, "")
        by_id = {c.id: c for c in universe or []}
        self.assertEqual(sorted(by_id), ["shot-mapflow", "shot-pause"])
        self.assertEqual(by_id["shot-pause"].origin, "declared")
        self.assertEqual(by_id["shot-pause"].covers, ("ui",))
        self.assertEqual(by_id["shot-mapflow"].origin, "derived")

    def test_declaration_skips_a_derived_case(self):
        decl = """cases:
  shot-pause:
    covers: [ui]
    judge: shot
    flow: pause
    skip: "the pause overlay is shot by the movie pass"
"""
        universe, _d, _p = case_universe(make_flow_tree(decl))
        by_id = {c.id: c for c in universe or []}
        self.assertEqual(by_id["shot-pause"].state, "skipped")
        self.assertEqual(by_id["shot-pause"].origin, "declared")

    def test_same_flow_under_another_id_does_not_suppress(self):
        decl = """cases:
  pause-flow:
    covers: [ui]
    when: ["src/ui/*"]
    judge: shot
    flow: pause
"""
        universe, _d, _p = case_universe(make_flow_tree(decl))
        self.assertEqual(
            [c.id for c in universe or []],
            ["pause-flow", "shot-mapflow", "shot-pause"],
        )


class DerivedSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.stub = StubbedRun()
        self.stub.install()

    def tearDown(self):
        self.stub.restore()

    def test_listing_marks_derived_and_counts_them(self):
        found = cases_listing(make_flow_tree())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["derived"], 2)
        body = "\n".join(found.lines)
        self.assertIn("2 derived", body)
        pause_line = next(l for l in found.lines if l.startswith("shot-pause:"))
        self.assertIn("DERIVED", pause_line)

    def test_declared_only_listing_keeps_the_old_shape(self):
        root = make_tree(
            "cases:\n  guard:\n    covers: [combat]\n"
            '    when: ["src/combat/*"]\n    run: catalogs\n    judge: exit\n'
        )
        found = cases_listing(root)
        self.assertNotIn("derived", found.fields)
        self.assertNotIn("DERIVED", "\n".join(found.lines))

    def test_derived_case_runs_and_ledgers_its_origin(self):
        root = make_flow_tree()
        found = run_one_case(root, "shot-pause", judge=FAKE_JUDGE)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["origin"], "derived")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 1
        self.assertEqual(rows[0].origin, "derived")
        self.assertEqual(rows[0].judge, "shot")

    def test_flow_edit_stales_the_derived_verdict(self):
        root = make_flow_tree()
        run_one_case(root, "shot-pause", judge=FAKE_JUDGE)
        body = "\n".join(prove_coverage(root).lines)
        self.assertNotIn("shot-pause (stale", body)
        data = flow_data("pause", "shop")
        data["steps"][1]["name"] = "shop-front"
        write(root, "tools/data/shot-flows/pause.json", json.dumps(data))
        body = "\n".join(prove_coverage(root).lines)
        self.assertIn("shot-pause (stale", body)

    def test_coverage_counts_the_derived_universe(self):
        found = prove_coverage(make_flow_tree())
        self.assertEqual(found.fields["cases"], 2)
        self.assertEqual(found.fields["derived"], 2)
        self.assertEqual(found.fields["unproved"], 2)
        self.assertEqual(found.fields["uncovered"], 2)
        self.assertEqual(found.fields["shot_unreached"], 3)
        body = "\n".join(found.lines)
        self.assertIn("shot-pause (never run)", body)
        self.assertIn("(0 declared, 2 derived)", body)

    def test_no_code_map_reads_unverified(self):
        found = prove_coverage(make_flow_tree(code_map=False))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["unverified"], "no-code-map")


CLASSES_DECL = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/fail_result.py'
    judge: result
    classes: [drift, stale]
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
    classes: [claim]
"""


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
