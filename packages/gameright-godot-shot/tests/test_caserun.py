"""Shot case-runner adapter tests (issue #545, slice S3):
flow resolution and cover, the state universe read, and the
verdict mapping — the launch itself stubbed at the driver's
own seams, so the adapter's logic is what's pinned here.
The live engine run is the slice's proof on the PR."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.godot_shot import caserun
from gameright.godot_shot.protocol import RunOutcome


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_game_tree(root: Path) -> Path:
    """The gaps fixture's shape, one state more: ui:shop is
    covered by the pause flow, ui:gear by nothing, ui:map is
    ignored in states.json with its reason."""
    write(
        root, "scripts/ui/progress_ui.gd",
        'func open():\n\tmode = "shop"\n\tmode = "gear"\n\tmode = "map"\n',
    )
    write(
        root, "tools/data/shot-flows/states.json",
        json.dumps(
            {
                "sources": [
                    {"glob": "scripts/ui/**/*.gd", "regex": 'mode\\s*=\\s*"(\\w+)"', "prefix": "ui:"}
                ],
                "ignore": {"ui:map": "the map overlay is shot by the movie pass"},
            }
        ),
    )
    write(
        root, "tools/data/shot-flows/pause.json",
        json.dumps(
            {
                "name": "pause",
                "covers": ["ui:shop"],
                "steps": [
                    {"op": "assert", "target": "host.ui.mode", "equals": "shop"},
                    {"op": "shot", "name": "shop"},
                ],
            }
        ),
    )
    write(
        root, "tools/data/shot-flows/badcover.json",
        json.dumps(
            {
                "name": "badcover",
                "covers": ["ui:nope"],
                "steps": [
                    {"op": "assert", "target": "host.ui.mode", "equals": "shop"},
                    {"op": "shot", "name": "shop"},
                ],
            }
        ),
    )
    return root


class CoverTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_game_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_flow_cover_is_declared_plus_derived(self):
        states, declared, problem = caserun.flow_cover(self.root, "pause")
        self.assertEqual(problem, "")
        self.assertEqual(declared, ["ui:shop"])
        self.assertEqual(states, ["ui:shop"])

    def test_missing_flow_is_a_plain_problem(self):
        states, declared, problem = caserun.flow_cover(self.root, "ghost")
        self.assertIsNone(states)
        self.assertIsNone(declared)
        self.assertIn("not found", problem)
        self.assertIn("pause", problem)

    def test_universe_reads_states_and_ignore_reasons(self):
        states, ignore, problem = caserun.state_universe(self.root)
        self.assertEqual(problem, "")
        assert states is not None
        self.assertEqual(sorted(states), ["ui:gear", "ui:map", "ui:shop"])
        self.assertEqual(states["ui:shop"], "scripts/ui/progress_ui.gd")
        self.assertEqual(ignore, {"ui:map": "the map overlay is shot by the movie pass"})

    def test_no_states_file_is_no_universe_not_a_problem(self):
        empty = Path(self._tmp.name) / "elsewhere"
        empty.mkdir()
        states, ignore, problem = caserun.state_universe(empty)
        self.assertIsNone(states)
        self.assertEqual(ignore, {})
        self.assertEqual(problem, "")

    def test_states_file_without_sources_is_a_problem(self):
        write(self.root, "tools/data/shot-flows/states.json", json.dumps({"ignore": {}}))
        _states, _ignore, problem = caserun.state_universe(self.root)
        self.assertIn('no "sources"', problem)


class RunTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_game_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_missing_flow_is_unrunnable(self):
        result = caserun.run_shot_case(self.root, "ghost")
        self.assertEqual(result.verdict, "UNRUNNABLE")
        self.assertIn("not found", result.detail)

    def test_flow_covering_an_undeclared_state_fails_on_its_face(self):
        result = caserun.run_shot_case(self.root, "badcover")
        self.assertEqual(result.verdict, "FAIL")
        self.assertIn("ui:nope", result.detail)
        self.assertIn("do not declare", result.detail)

    def test_tree_without_a_project_is_unrunnable(self):
        result = caserun.run_shot_case(self.root, "pause")
        self.assertEqual(result.verdict, "UNRUNNABLE")
        self.assertIn("project.godot", result.detail)

    def _run_with_outcome(self, outcome: RunOutcome):
        def fake_run(root, binary, out_png, cfg, timeout):
            frames = Path(cfg.frames_dir)
            frames.mkdir(parents=True, exist_ok=True)
            (frames / "shop.png").write_bytes(b"png")
            return outcome

        with mock.patch.object(caserun, "_preflight", lambda root, arg: ("/fake/godot", None)), \
            mock.patch.object(caserun, "_ensure_imported", lambda *a: ""), \
            mock.patch.object(caserun, "_run_godot", fake_run):
            return caserun.run_shot_case(self.root, "pause")

    def test_clean_run_passes_with_its_states_and_marks(self):
        result = self._run_with_outcome(
            RunOutcome(
                lines=["png: last.png bytes=4096 size=64x64 band=good"],
                status="PASS",
                fields={"shots": 2},
                output="SHOT: mark name=shop frame=12\n",
            )
        )
        self.assertEqual(result.verdict, "PASS")
        self.assertEqual(result.states, ["ui:shop"])
        self.assertEqual(result.marks, ["shop"])
        self.assertIn("states reached: ui:shop", result.detail)

    def test_error_run_fails_with_the_error_line(self):
        result = self._run_with_outcome(
            RunOutcome(
                lines=["png: last.png bytes=0 size=0x0 band=fail"],
                status="FAIL",
                fields={"shots": 0},
                output="SCRIPT ERROR: Parse Error in progress_ui.gd\n",
            )
        )
        self.assertEqual(result.verdict, "FAIL")
        self.assertIn("SCRIPT ERROR", result.detail)

    def test_unstartable_run_is_unrunnable(self):
        result = self._run_with_outcome(
            RunOutcome(
                lines=["Godot could not be started: no such file"],
                status="INFO",
                fields={"found": 0},
                output="",
            )
        )
        self.assertEqual(result.verdict, "UNRUNNABLE")
        self.assertIn("could not be started", result.detail)


if __name__ == "__main__":
    unittest.main()
