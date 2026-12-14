"""Prove shot-case tests (issue #545, slice S3): a shot
case's verdict into the ledger, the flow file in its
fingerprint, and the coverage read's fourth zero. The
adapter's run is stubbed at its own seam (the live run is
the slice's proof on the PR); the rest is real machinery."""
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
    case_fingerprint,
    case_inputs,
    execute_cases,
    prove_cases,
    prove_coverage,
    read_ledger,
)
from test_caserunner import FAKE_JUDGE, write


CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| ui — the screens | `src/ui/` |
"""

DECL = """cases:
  pause-flow:
    covers: [ui]
    when: ["src/ui/*"]
    judge: shot
    flow: pause
  map-flow:
    covers: [ui]
    when: ["src/ui/*"]
    judge: shot
    flow: mapflow
    skip: "the map overlay has no driver yet"
"""

STATES = {
    "sources": [
        {"glob": "scripts/ui/**/*.gd", "regex": 'mode\\s*=\\s*"(\\w+)"', "prefix": "ui:"}
    ],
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



def read_flow(root: Path, name: str) -> dict:
    return json.loads((root / f"tools/data/shot-flows/{name}.json").read_text())


def write_flow(root: Path, name: str, data: dict) -> None:
    write(root, f"tools/data/shot-flows/{name}.json", json.dumps(data))


def make_tree(declaration: str = DECL) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "design/code-map.md", CODE_MAP)
    write(root, "design/prove_cases.yaml", declaration)
    write(root, "src/ui/panel.gd", "extends Node\n")
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(
        root, "scripts/ui/progress_ui.gd",
        'func open():\n\tmode = "shop"\n\tmode = "gear"\n\tmode = "map"\n',
    )
    write(root, "tools/data/shot-flows/states.json", json.dumps(STATES))
    write_flow(root, "pause", flow_data("pause", "shop"))
    write_flow(root, "mapflow", flow_data("mapflow", "map"))
    return root


def parse(root: Path):
    cases, problem = prove_cases(root)
    assert problem == "", problem
    assert cases is not None
    return {case.id: case for case in cases}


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


class ShotCaseRunTests(unittest.TestCase):
    def setUp(self):
        self.stub = StubbedRun()
        self.stub.install()

    def tearDown(self):
        self.stub.restore()

    def test_shot_case_runs_and_records_under_the_judges_stamp(self):
        root = make_tree()
        case = parse(root)["pause-flow"]
        outcomes, problem = execute_cases(root, [case], [], judge=FAKE_JUDGE)
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")
        rows, ledger_problem = read_ledger(root)
        self.assertEqual(ledger_problem, "")
        assert rows is not None and len(rows) == 1
        row = rows[0]
        self.assertEqual(row.case, "pause-flow")
        self.assertEqual(row.judge, "shot")
        self.assertEqual(row.judged_by, "gameright-prove")
        self.assertEqual(row.judge_version, "9.9.9-test")
        self.assertEqual(row.fingerprint, outcomes[0].fingerprint)

    def test_flow_file_is_a_fingerprint_input_whatever_the_route(self):
        # The case routes on src/ui/*; its flow file is not
        # under that route, yet it is an input (S3).
        root = make_tree()
        case = parse(root)["pause-flow"]
        self.assertIn("tools/data/shot-flows/pause.json", case_inputs(root, case))
        before, problem = case_fingerprint(root, case)
        self.assertEqual(problem, "")
        flow = read_flow(root, "pause")
        flow["steps"].append({"op": "shot", "name": "again"})
        write_flow(root, "pause", flow)
        after, _ = case_fingerprint(root, case)
        self.assertNotEqual(before, after)


class ShotCoverageTests(unittest.TestCase):
    def setUp(self):
        self.stub = StubbedRun()
        self.stub.install()

    def tearDown(self):
        self.stub.restore()

    def test_states_counted_reached_skipped_unreached(self):
        root = make_tree()
        found = prove_coverage(root)
        self.assertEqual(found.fields["shot_states"], 3)
        self.assertEqual(found.fields["shot_reached"], 0)
        self.assertEqual(found.fields["shot_skipped"], 1)
        self.assertEqual(found.fields["shot_unreached"], 2)
        body = "\n".join(found.lines)
        self.assertIn("ui:map — the map overlay has no driver yet", body)
        self.assertIn("ui:gear (from scripts/ui/progress_ui.gd)", body)

        case = parse(root)["pause-flow"]
        outcomes, problem = execute_cases(root, [case], [], judge=FAKE_JUDGE)
        self.assertEqual(problem, "")
        found = prove_coverage(root)
        self.assertEqual(found.fields["shot_reached"], 1)
        self.assertEqual(found.fields["shot_skipped"], 1)
        self.assertEqual(found.fields["shot_unreached"], 1)
        self.assertIn(
            "shot states: 3 declared, 1 reached, 1 skipped with a "
            "reason, 1 unreached without a reason",
            "\n".join(found.lines),
        )

    def test_flow_edit_unreaches_the_state_with_the_verdict(self):
        root = make_tree()
        case = parse(root)["pause-flow"]
        execute_cases(root, [case], [], judge=FAKE_JUDGE)
        self.assertEqual(prove_coverage(root).fields["shot_reached"], 1)
        flow = read_flow(root, "pause")
        flow["steps"].append({"op": "shot", "name": "again"})
        write_flow(root, "pause", flow)
        found = prove_coverage(root)
        self.assertEqual(found.fields["shot_reached"], 0)
        self.assertEqual(found.fields["shot_unreached"], 2)
        self.assertIn("pause-flow (stale", "\n".join(found.lines))

    def test_states_file_ignore_is_a_recorded_skip(self):
        root = make_tree()
        data = json.loads((root / "tools/data/shot-flows/states.json").read_text())
        data["ignore"] = {"ui:gear": "the gear screen is shot by the movie pass"}
        write(root, "tools/data/shot-flows/states.json", json.dumps(data))
        found = prove_coverage(root)
        self.assertEqual(found.fields["shot_skipped"], 2)
        self.assertEqual(found.fields["shot_unreached"], 1)
        self.assertIn(
            "ui:gear — the gear screen is shot by the movie pass",
            "\n".join(found.lines),
        )

    def test_broken_states_file_refuses_the_read(self):
        root = make_tree()
        write(root, "tools/data/shot-flows/states.json", json.dumps({"ignore": {}}))
        found = prove_coverage(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "shot-states-unusable")


class RealAdapterTests(unittest.TestCase):
    """No stub: verdicts that never launch."""

    def test_flow_covering_an_undeclared_state_fails(self):
        root = make_tree()
        flow = read_flow(root, "pause")
        flow["covers"] = ["ui:nope"]
        write_flow(root, "pause", flow)
        case = parse(root)["pause-flow"]
        outcomes, problem = execute_cases(root, [case], [], judge=FAKE_JUDGE)
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "FAIL")
        self.assertIn("ui:nope", outcomes[0].detail)

    def test_missing_flow_is_unrunnable(self):
        root = make_tree(
            "cases:\n  one:\n    covers: [ui]\n    judge: shot\n    flow: ghost\n"
        )
        case = parse(root)["one"]
        outcomes, problem = execute_cases(root, [case], [], judge=FAKE_JUDGE)
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "UNRUNNABLE")
        self.assertIn("not found", outcomes[0].detail)


class MissingToolsetTests(unittest.TestCase):
    def setUp(self):
        self._saved = sys.modules.get("gameright.godot_shot.caserun")
        sys.modules["gameright.godot_shot.caserun"] = None

    def tearDown(self):
        if self._saved is None:
            sys.modules.pop("gameright.godot_shot.caserun", None)
        else:
            sys.modules["gameright.godot_shot.caserun"] = self._saved

    def test_shot_case_is_unrunnable_without_the_toolset(self):
        root = make_tree()
        case = parse(root)["pause-flow"]
        outcomes, problem = execute_cases(root, [case], [], judge=FAKE_JUDGE)
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "UNRUNNABLE")
        self.assertIn("gameright-godot-shot", outcomes[0].detail)

    def test_coverage_is_unverified_without_the_toolset(self):
        found = prove_coverage(make_tree())
        self.assertEqual(found.fields["shot_states"], "unavailable")
        self.assertIn("not counted", "\n".join(found.lines))
        self.assertIn("gameright-godot-shot", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
