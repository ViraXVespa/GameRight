"""Timeline mode, the real-Godot end-to-end (issue #354): a
built stage fixture — a frame-driven director compositing
frame-keyed shapes, the Attempt-3 stage in miniature — captured
by the new mode and checked against the contract. The fake-Godot
dispatch shapes are in test_timeline_cli.py."""
from __future__ import annotations

import hashlib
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

DIRECTOR = "\n".join([
    "extends Node2D",
    "",
    "var f := 0",
    "const TOTAL := 6",
    "",
    "func _process(_delta: float) -> void:",
    "\tf += 1",
    "\tqueue_redraw()",
    "\tif f >= TOTAL:",
    "\t\tget_tree().quit()",
    "",
    "func _draw() -> void:",
    "\tdraw_rect(Rect2(0, 0, 320, 180), Color(0.05, 0.05, 0.08))",
    "\tdraw_rect(Rect2(10 + f * 20, 60, 40, 60), Color(0.9, 0.3, 0.2))",
    "\tdraw_rect(Rect2(280, 170 - f * 10, 20, f * 10), Color(0.2, 0.8, 0.4))",
    "",
])


@unittest.skipUnless(GODOT, "no Godot binary on this machine")
class TimelineStageTests(unittest.TestCase):
    """The end-to-end proof: a real deterministic stage captured
    by the new mode, its frames and manifest checked against the
    contract, a second capture byte-identical to the first."""

    def _tree(self, td_, imported=False, **over):
        root = Path(td_) / "stage"
        (root / "tools" / "data").mkdir(parents=True)
        if imported:
            # The fixture stands imported by construction: the
            # .godot/imported dir the handler's preflight checks
            # for, stood up empty. The stage run writes the same
            # frames on a never-imported tree (measured, issue
            # #2630: byte-identical, sha256 per frame), so the
            # refusal tests below — which judge the recording
            # against the declaration, never the import pass's
            # note — do not pay the pass's editor startup. The
            # capture test keeps the fresh-tree form, where the
            # pass fires as a real first capture's does.
            (root / ".godot" / "imported").mkdir(parents=True)
        (root / "project.godot").write_text(
            'config_version=5\n\n[application]\n\nconfig/name="Timeline Fixture"\n'
            'run/main_scene="res://stage.tscn"\n\n[display]\n\n'
            "window/size/viewport_width=320\nwindow/size/viewport_height=180\n",
            encoding="utf-8")
        (root / "director.gd").write_text(DIRECTOR, encoding="utf-8")
        (root / "stage.tscn").write_text(
            '[gd_scene load_steps=2 format=3]\n\n'
            '[ext_resource type="Script" path="res://director.gd" id="1"]\n\n'
            '[node name="Stage" type="Node2D"]\nscript = ExtResource("1")\n',
            encoding="utf-8")
        entry = {"about": "fixture stage", "args": ["a"], "fps": 30,
                 "width": 320, "height": 180, "frames": 6}
        entry.update(over)
        (root / "tools" / "data" / "timelines.json").write_text(
            json.dumps({"timelines": {"stage": entry}}), encoding="utf-8")
        return root

    def _run(self, root, *extra):
        return run_cli(["shot", "timeline", "--name", "stage", "--root", str(root),
                        "--godot", GODOT, "--timeout", "180", *extra])

    def test_capture_verify_and_determinism(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_)
            code, out = self._run(root, "--frames-only", "--verify")
            self.assertEqual(code, 0, out)
            self.assertIn("verify: the second run's 6 frame(s) are byte-identical", out)
            work = root / "_logs" / "timeline" / "stage"
            man = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
            self.assertEqual(man["frames"], 6)
            self.assertEqual(man["size"], [320, 180])
            self.assertEqual(man["declared"], {"frames": 6, "width": 320, "height": 180})
            frames = sorted((work / "frames").glob("f*.png"))
            self.assertEqual(len(frames), 6)
            on_disk = [hashlib.sha256(p.read_bytes()).hexdigest() for p in frames]
            self.assertEqual(man["sha256"], on_disk)
            # The composition moves every frame: no two frames alike.
            self.assertEqual(len(set(on_disk)), 6)
            # A separate capture of the same stage is byte-identical,
            # and (with ffmpeg) encodes: the frames are the same,
            # only the product differs.
            extra = [] if shutil.which("ffmpeg") else ["--frames-only"]
            code, out = self._run(root, *extra)
            self.assertEqual(code, 0, out)
            man2 = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
            self.assertEqual(man2["sha256"], man["sha256"])
            if not extra:
                self.assertTrue((work / "stage.mp4").is_file())

    def test_declared_count_mismatch_refuses(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_, imported=True, frames=5)
            code, out = self._run(root, "--frames-only")
            self.assertEqual(code, 1, out)
            self.assertNotIn("ran a Godot import pass", out)
            self.assertIn("the stage wrote 6 frame(s); the timeline declares 5", out)
            kept = list((root / "_logs" / "timeline" / "stage" / "frames").glob("f*.png"))
            self.assertEqual(len(kept), 6)

    def test_declared_size_mismatch_refuses(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_, imported=True, width=640)
            code, out = self._run(root, "--frames-only")
            self.assertEqual(code, 1, out)
            self.assertNotIn("ran a Godot import pass", out)
            self.assertIn("frames are 320x180; the timeline declares 640x180", out)


if __name__ == "__main__":
    unittest.main()
