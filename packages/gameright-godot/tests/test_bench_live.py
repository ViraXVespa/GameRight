"""The bench machinery's live specimen (issue #1360): a
fixture Godot project declares a frame subject and a load leg
through the declaration form, and the machinery runs them —
the frame subject's own bench flag on the desktop leg
(windowed, xvfb where no display stands), the load leg
headless. The fixture is a specimen subject; its numbers
certify nothing beyond the machinery carrying them."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.godot.bench import frame, load
from gameright.godot.gates.runner import godot_bin

PROJECT = """config_version=5

[application]

config/name="Bench Fixture"
run/main_scene="res://main.tscn"

[rendering]

renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
"""

SCENE = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node"]
script = ExtResource("1")
"""

SCRIPT = """extends Node

var _frames: Array = []
var _out := ""
var _active := false
const TARGET := 240

func _ready() -> void:
\tvar args := OS.get_cmdline_user_args()
\tfor a in args:
\t\tif a.begins_with("--fixture-out="):
\t\t\t_out = a.trim_prefix("--fixture-out=")
\tif "--fixture-load" in args:
\t\tprint("LOAD: mark=boot t=40 dt=40")
\t\tprint("LOAD: mark=world t=180 dt=140")
\t\tprint("LOAD: total_ms=180 ok=true")
\t\tget_tree().quit()
\t\treturn
\tif "--fixture-bench" in args:
\t\t_active = true

func _process(dt: float) -> void:
\tif not _active:
\t\treturn
\t_frames.append(dt * 1000.0)
\tif _frames.size() >= TARGET:
\t\t_active = false
\t\t_finish()

func _finish() -> void:
\tvar sorted_frames := _frames.duplicate()
\tsorted_frames.sort()
\tvar n := sorted_frames.size()
\tvar p50: float = sorted_frames[n / 2]
\tvar p95: float = sorted_frames[int(n * 0.95)]
\tvar at_pace := 0
\tfor d in _frames:
\t\tif d <= 25.0:
\t\t\tat_pace += 1
\tvar fps_pct := 100.0 * float(at_pace) / float(n)
\tvar lines: Array[String] = []
\tvar bench := {
\t\t"ev": "bench", "bench_gen": 1,
\t\t"vsync": int(DisplayServer.window_get_vsync_mode()),
\t\t"max_fps": Engine.max_fps,
\t\t"refresh_hz": 60,
\t\t"paced": true,
\t\t"renderer": RenderingServer.get_current_rendering_method(),
\t\t"win_w": 1152, "win_h": 648,
\t\t"screen_w": 1920, "screen_h": 1080,
\t\t"dt_p50_ms": snapped(p50, 0.1), "dt_p95_ms": snapped(p95, 0.1),
\t\t"fps_pct": snapped(fps_pct, 0.1),
\t}
\tlines.append(JSON.stringify(bench))
\tvar frame_no := 0
\tfor d in _frames:
\t\tframe_no += 1
\t\tif d >= 16.0:
\t\t\tvar hitch := {"ev": "hitch", "bench_gen": 1, "dt_ms": snapped(d, 0.1),
\t\t\t\t"frame": frame_no, "t": snapped(frame_no * 0.0167, 0.001),
\t\t\t\t"script_ms": snapped(d * 0.3, 0.1)}
\t\t\tlines.append(JSON.stringify(hitch))
\tlines.append(JSON.stringify({"ev": "hb", "bench_gen": 1, "line": "ok=1 frames=%d" % n}))
\tvar f := FileAccess.open(_out, FileAccess.WRITE)
\tfor ln in lines:
\t\tf.store_line(ln)
\tf.close()
\tprint("HB: ok=1 fps_pct=%s frames=%d path=%s" % [snapped(fps_pct, 0.1), n, _out])
\tget_tree().quit()
"""


@unittest.skipUnless(godot_bin() is not None, "no Godot binary stands on this machine")
class LiveSpecimenTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        for rel, text in (("project.godot", PROJECT), ("main.tscn", SCENE),
                          ("main.gd", SCRIPT)):
            (self.root / rel).write_text(text, encoding="utf-8", newline="\n")
        self.rows_path = self.root / "rows.jsonl"
        self.decl = {
            "machine": "specimen-box",
            "subjects": {"fixture": {"flag": "--fixture-bench",
                                     "args": ["--fixture-out=%s" % self.rows_path],
                                     "timeout_sec": 180}},
            "loads": {"smoke-load": {"flag": "--fixture-load", "title": "fixture load",
                                     "timeout_sec": 120}},
        }
        data_dir = self.root / "tools" / "data"
        data_dir.mkdir(parents=True)
        (data_dir / "bench.json").write_text(json.dumps(self.decl), encoding="utf-8")

    def test_the_frame_form_runs_a_declared_subject(self):
        lines, status, fields = frame.desktop_leg(self.root, self.decl, "fixture",
                                                  display=True)
        self.assertEqual(status, "PASS", lines)
        self.assertTrue(any(ln.startswith("present:") for ln in lines), lines)
        self.assertGreaterEqual(fields["fps_pct"], 99.0)
        self.assertTrue(self.rows_path.exists())

    def test_the_load_form_reads_a_declared_leg(self):
        lines, status, fields = load.run_leg(self.root, self.decl, "smoke-load")
        self.assertEqual(status, "PASS", lines)
        self.assertEqual(fields["total_ms"], 180.0)
        self.assertTrue(any("slowest mark world" in ln for ln in lines), lines)


if __name__ == "__main__":
    unittest.main()
