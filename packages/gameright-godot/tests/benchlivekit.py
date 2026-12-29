"""The bench live specimen's fixture (issue #1360, split
out at issue #2647's cure): a specimen Godot project — its
project file, scene, bench script and web export preset —
and the declaration that stands its subjects. The fixture
is a specimen subject; its numbers certify nothing beyond
the machinery carrying them."""
from __future__ import annotations

import json
from pathlib import Path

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
var _web := false
var _target := 240

func _ready() -> void:
\tvar args := OS.get_cmdline_user_args()
\tfor a in args:
\t\tif a.begins_with("--fixture-out="):
\t\t\t_out = a.trim_prefix("--fixture-out=")
\t\tif a.begins_with("--fixture-frames="):
\t\t\t_target = int(a.trim_prefix("--fixture-frames="))
\tif OS.has_feature("web"):
\t\t_web = true
\t\tvar query := str(JavaScriptBridge.eval("window.location.search"))
\t\tif query.contains("fixture-bench"):
\t\t\t_active = true
\t\t\tvar at := query.find("frames=")
\t\t\tif at >= 0:
\t\t\t\t_target = int(query.substr(at + 7))
\t\treturn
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
\tif _frames.size() >= _target:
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
\tif _web:
\t\tJavaScriptBridge.eval("window.__fixtureRows = " + JSON.stringify(lines) + ";")
\t\tJavaScriptBridge.eval("for (const line of window.__fixtureRows) { const x = new XMLHttpRequest(); x.open('POST', '/hitch', false); x.setRequestHeader('Content-Type', 'application/json'); x.send(line); }")
\t\tprint("HB: ok=1 fps_pct=%s frames=%d path=sink" % [snapped(fps_pct, 0.1), n])
\t\tget_tree().quit()
\t\treturn
\tvar f := FileAccess.open(_out, FileAccess.WRITE)
\tfor ln in lines:
\t\tf.store_line(ln)
\tf.close()
\tprint("HB: ok=1 fps_pct=%s frames=%d path=%s" % [snapped(fps_pct, 0.1), n, _out])
\tget_tree().quit()
"""

WEB_PRESET = """[preset.0]

name="Web"
platform="Web"
runnable=true
advanced_options=false
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter=""
exclude_filter=""
export_path="_out/web/index.html"
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false
script_export_mode=2

[preset.0.options]

custom_template/debug=""
custom_template/release=""
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=true
html/custom_html_shell=""
html/head_include=""
html/canvas_resize_policy=2
html/focus_canvas_on_start=true
html/experimental_virtual_keyboard=false
progressive_web_app/enabled=false
progressive_web_app/ensure_cross_origin_isolation_headers=true
progressive_web_app/offline_page=""
progressive_web_app/display=1
progressive_web_app/orientation=0
progressive_web_app/icon_144x144=""
progressive_web_app/icon_180x180=""
progressive_web_app/icon_512x512=""
progressive_web_app/background_color=Color(0, 0, 0, 1)
"""

def stand_fixture(root: Path) -> dict:
    """Write the fixture project into root, stand its bench
    declaration as the tree's data file, and return it."""
    rows_path = root / "rows.jsonl"
    for rel, body in (("project.godot", PROJECT), ("main.tscn", SCENE),
                      ("main.gd", SCRIPT), ("export_presets.cfg", WEB_PRESET)):
        (root / rel).write_text(body, encoding="utf-8", newline="\n")
    decl = {
        "machine": "specimen-box",
        "subjects": {"fixture": {"flag": "--fixture-bench",
                                 "args": ["--fixture-out=%s" % rows_path],
                                 "query": "fixture-bench&frames=90",
                                 "web_export": {"preset": "Web", "debug": True},
                                 "timeout_sec": 180}},
        "loads": {"smoke-load": {"flag": "--fixture-load", "title": "fixture load",
                                 "timeout_sec": 120}},
        "flows": {"title": {"steps": [{"do": "phase", "name": "main"},
                                      {"do": "wait", "sec": 2},
                                      {"do": "shot", "name": "end"}]}},
    }
    data_dir = root / "tools" / "data"
    data_dir.mkdir(parents=True)
    (data_dir / "bench.json").write_text(json.dumps(decl), encoding="utf-8")
    return decl
