"""Shot movie, the real-Godot end-to-end (#389): a fixture whose
driver boots its scenario scene the way the field driver does —
through the engine's scene change, then (for stills) into a
capture SubViewport — and whose game gate reads the scenario
scene through get_tree().current_scene, the shape the game's
playtest gate uses. On a movie run the driver is told it is a
movie and keeps the scene at the root: the gate engages on the
scenario scene and again after the game's own mid-movie scene
change, and the run's full engine output is kept beside the run
log. The fake-Godot movie shapes are in the test_shot2_*.py files."""
from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from gameright.core import cli
from gameright.godot_shot import protocol


def run_cli(argv):
    stream = io.StringIO()
    return cli.main(argv, stream=stream), stream.getvalue()


GODOT = protocol.godot_binary("")

DRIVER = "\n".join([
    "extends Node",
    "",
    "var frames := 0",
    "var args := {}",
    "var snap: SubViewport = null",
    "",
    'const SCENES := {"dungeon": "res://dungeon.tscn", "dungeon2": "res://dungeon2.tscn"}',
    "",
    "func _process(_delta: float) -> void:",
    "\tframes += 1",
    "",
    "func _ready() -> void:",
    "\tfor a in OS.get_cmdline_user_args():",
    '\t\tif a.begins_with("--gameright-shot-"):',
    '\t\t\tvar kv := a.trim_prefix("--gameright-shot-")',
    '\t\t\tvar eq := kv.find("=")',
    "\t\t\tif eq >= 0:",
    "\t\t\t\targs[kv.substr(0, eq)] = kv.substr(eq + 1)",
    "\t\t\telse:",
    '\t\t\t\targs[kv] = "1"',
    '\tcall_deferred("run")',
    "",
    "func _wait_scene(path: String) -> bool:",
    "\tfor i in 600:",
    "\t\tawait get_tree().process_frame",
    "\t\tvar cs: Node = get_tree().current_scene",
    "\t\tif cs != null and cs.scene_file_path == path:",
    "\t\t\treturn true",
    "\treturn false",
    "",
    "func _mount(host: Node) -> void:",
    "\tvar win: Window = get_tree().root",
    "\tsnap = SubViewport.new()",
    '\tsnap.name = "ShotCapture"',
    "\tsnap.size = Vector2i(320, 180)",
    "\twin.add_child(snap)",
    "\twin.remove_child(host)",
    "\tsnap.add_child(host)",
    "",
    "func run() -> void:",
    '\tprint("FIXTURE: driver booted, plain engine line")',
    '\tvar scene_name: String = args.get("scene", "dungeon")',
    '\tvar want: String = SCENES.get(scene_name, "")',
    '\tif want == "":',
    '\t\tprinterr("FIXTURE: unknown scene ", scene_name)',
    "\t\tget_tree().quit(1)",
    "\t\treturn",
    "\tget_tree().change_scene_to_file(want)",
    "\tif not await _wait_scene(want):",
    '\t\tprinterr("FIXTURE: scene never loaded ", want)',
    "\t\tget_tree().quit(1)",
    "\t\treturn",
    '\tif args.has("movie"):',
    '\t\tprint("FIXTURE: movie run: scenario scene left at the root as current_scene")',
    "\telse:",
    "\t\t_mount(get_tree().current_scene)",
    '\t\tprint("FIXTURE: stills shape: scenario scene mounted in the capture viewport")',
    "\tvar steps: Array = []",
    '\tvar steps_path: String = args.get("steps", "")',
    '\tif steps_path != "":',
    "\t\tvar text := FileAccess.get_file_as_string(steps_path)",
    "\t\tvar flow = JSON.parse_string(text)",
    "\t\tif flow is Dictionary:",
    '\t\t\tsteps = flow.get("steps", [])',
    "\tfor step in steps:",
    "\t\tif not (step is Dictionary):",
    "\t\t\tcontinue",
    '\t\tmatch str(step.get("op", "")):',
    '\t\t\t"mark":',
    '\t\t\t\tprint("SHOT: mark name=%s frame=%d" % [str(step.get("name", "")), frames])',
    '\t\t\t"wait":',
    '\t\t\t\tvar target: int = frames + int(step.get("frames", 0))',
    "\t\t\t\twhile frames < target:",
    "\t\t\t\t\tawait get_tree().process_frame",
    '\t\t\t"gate":',
    "\t\t\t\tvar cs: Node = get_tree().current_scene",
    '\t\t\t\tvar has: int = 1 if (cs != null and cs.get("data") != null) else 0',
    '\t\t\t\tprint("SHOT: gate scene=%s data=%d" % [cs.name if cs != null else "none", has])',
    '\t\t\t"self_change":',
    '\t\t\t\tvar to: String = SCENES.get(str(step.get("scene", "")), "")',
    "\t\t\t\tget_tree().change_scene_to_file(to)",
    "\t\t\t\tawait _wait_scene(to)",
    '\t\t\t"shot":',
    "\t\t\t\tawait get_tree().process_frame",
    "\t\t\t\tawait get_tree().process_frame",
    "\t\t\t\tvar img: Image",
    "\t\t\t\tif snap != null:",
    "\t\t\t\t\timg = snap.get_texture().get_image()",
    "\t\t\t\telse:",
    "\t\t\t\t\timg = get_viewport().get_texture().get_image()",
    '\t\t\t\timg.save_png(args.get("out", ""))',
    '\t\t\t\tprint("SHOT: shot name=%s" % str(step.get("name", "")))',
    '\tprint("FIXTURE: session done")',
    "\tget_tree().quit(0)",
    "",
])


def _scene_script(floor: int, colour: str, label: str) -> str:
    return "\n".join([
        "extends Node2D",
        "",
        f'var data = {{"floor": {floor}}}',
        "",
        "func _ready() -> void:",
        f'\tprint("{label}: ready, plain engine line")',
        "\tqueue_redraw()",
        "",
        "func _draw() -> void:",
        f"\tdraw_rect(Rect2(0, 0, 320, 180), Color({colour}))",
        "",
    ])


def _scene_tscn(script: str, node: str) -> str:
    return ('[gd_scene load_steps=2 format=3]\n\n'
            f'[ext_resource type="Script" path="res://{script}" id="1"]\n\n'
            f'[node name="{node}" type="Node2D"]\nscript = ExtResource("1")\n')


@unittest.skipUnless(GODOT and shutil.which("ffmpeg"), "no Godot binary or ffmpeg on this machine")
class MovieFixtureTests(unittest.TestCase):
    """The #389 proof, end to end on the real engine: the gate the
    issue measured (current_scene.get("data") != null, the game's
    own playtest gate shape) engages under shot movie — on the
    scenario scene the driver booted and on the scene the game
    itself changes to mid-recording — and the full engine log is
    retained beside the run log."""

    def _tree(self, td):
        root = Path(td) / "fixture"
        (root / "tools" / "data").mkdir(parents=True)
        # Imported by construction (issue #2635): the
        # .godot/imported dir the preflight checks for —
        # the run passes whole unimported, measured.
        (root / ".godot" / "imported").mkdir(parents=True)
        (root / "project.godot").write_text(
            'config_version=5\n\n[application]\n\nconfig/name="Gate Fixture"\n'
            'run/main_scene="res://boot.tscn"\n\n'
            '[autoload]\n\nShotDriver="*res://driver.gd"\n\n'
            '[display]\n\nwindow/size/viewport_width=320\nwindow/size/viewport_height=180\n\n'
            '[rendering]\n\nrenderer/rendering_method="gl_compatibility"\n',
            encoding="utf-8")
        (root / "boot.tscn").write_text(
            '[gd_scene format=3]\n\n[node name="Boot" type="Node"]\n', encoding="utf-8")
        (root / "driver.gd").write_text(DRIVER, encoding="utf-8")
        (root / "dungeon.gd").write_text(
            _scene_script(1, "0.8, 0.2, 0.2", "DUNGEON"), encoding="utf-8")
        (root / "dungeon2.gd").write_text(
            _scene_script(2, "0.2, 0.8, 0.2", "DUNGEON2"), encoding="utf-8")
        (root / "dungeon.tscn").write_text(_scene_tscn("dungeon.gd", "Dungeon"), encoding="utf-8")
        (root / "dungeon2.tscn").write_text(_scene_tscn("dungeon2.gd", "Dungeon2"), encoding="utf-8")
        catalog = {
            "movies": {"gate": {"scenario": "in-dungeon", "about": "current_scene gate fixture",
                                "width": 320, "height": 180, "fps": 30,
                                "timeline": [
                                    {"op": "gate"},
                                    {"op": "wait", "frames": 10},
                                    {"op": "self_change", "scene": "dungeon2"},
                                    {"op": "wait", "frames": 10},
                                    {"op": "gate"},
                                    {"op": "wait", "frames": 10},
                                ]}},
            "scenarios": {"in-dungeon": {"scene": "dungeon", "steps": []}},
            "views": {}, "sets": {},
        }
        (root / "tools" / "data" / "movies.json").write_text(
            json.dumps(catalog), encoding="utf-8")
        return root

    def test_movie_gate_engages_and_engine_log_is_kept(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            code, out = run_cli(
                ["shot", "movie", "--name", "gate", "--root", str(root),
                 "--godot", GODOT, "--timeout", "600"])
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("SHOT: gate scene=Dungeon data=1", out)
            self.assertIn("SHOT: gate scene=Dungeon2 data=1", out)
            log_dir = root / "_logs" / "movie"
            engines = sorted(log_dir.glob("*-shots-engine.log"))
            self.assertEqual(len(engines), 1)
            kept = engines[0].read_text(encoding="utf-8")
            self.assertIn("FIXTURE: driver booted, plain engine line", kept)
            self.assertIn("DUNGEON: ready, plain engine line", kept)
            self.assertIn("DUNGEON2: ready, plain engine line", kept)
            run_logs = sorted(log_dir.glob("*-shots.txt"))
            self.assertEqual(len(run_logs), 1)
            self.assertIn(f"engine log: {engines[0].name}",
                          run_logs[0].read_text(encoding="utf-8"))
            # The pass stands un-fired by name (issue #2635).
            state = [str(p.relative_to(root))
                     for p in (root / ".godot").rglob("*")]
            self.assertEqual(state, [".godot/imported"])


if __name__ == "__main__":
    unittest.main()
