from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import json
import sys
import tempfile
import unittest
from pathlib import Path
from fakebin import executable_form
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
import test_shot2_gaps as _test_shot2_gaps  # noqa: E402
import test_shot2_movie as _test_shot2_movie  # noqa: E402
import test_shot2_textsize as _test_shot2_textsize  # noqa: E402
import test_shot2_fullmap as _test_shot2_fullmap  # noqa: E402
from shot2kit import _RunCliMixin, solid, write_png

from shot2kit import CliDispatch2Case  # noqa: E402


class CliFullmapTutorialGapsTests(CliDispatch2Case):

    def test_fullmap_out_folder_refused_before_launch(self):
        # Round-11 audit F2 sweep: fullmap's --out is a PNG file
        # path too; a folder there crashed the stitch's write.
        # Round-16 audit F1: the refusal's verdict is FAIL + exit 1
        # now, not INFO + exit 0 — fullmap refuses through the same
        # shared helper as crop/zoom, and the rounds-11-15
        # deliberate leave is overruled.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "fullmap", "--root", td,
                 "--godot", sys.executable, "--out", td])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Output is a folder, not a PNG file", out)
            self.assertIn("RESULT FAIL found=0 error=output-is-folder", out)

    def test_fullmap_out_non_png_extension_refused_before_launch(self):
        # Round-16 audit F2 sweep: fullmap stitches PNG bytes to
        # its --out; a .jpg name there was filled with PNG data
        # under a PASS. The shared helper refuses it before the
        # (long) Godot run ever starts.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "fullmap", "--root", td,
                 "--godot", sys.executable, "--out", "map.jpg"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("not .png", out)
            self.assertIn("RESULT FAIL found=0 error=output-extension", out)
            self.assertFalse((root / "_logs").exists())

    def test_fullmap_bad_zoom_refused_before_launch(self):
        # Round-17 audit F1 instance 1: a --zoom that is not a
        # number printed "Bad --zoom" but answered RESULT INFO +
        # exit 0, where the same command's bad --seed/--floor
        # already refused FAIL + exit 1. The refusal is at load:
        # no tiles folder is ever created.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "fullmap", "--root", td,
                 "--godot", sys.executable, "--zoom", "banana"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Bad --zoom: 'banana' is not a number", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertFalse((root / "fullmap-s42-f1-tiles").exists())

    def test_fullmap_tiles_folder_blocked_refused(self):
        # Round-17 audit F1 instance 2: a regular file sitting
        # where the tiles folder must be created made the mkdir
        # fail, and the output-write failure answered RESULT INFO
        # + exit 0 (the img group refuses an unwritable --out at
        # FAIL + exit 1).
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            (root / "fullmap-s42-f1-tiles").write_text(
                "not a folder\n", encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "fullmap", "--root", td,
                 "--godot", sys.executable, "--out", "fm.png"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Could not create the tiles folder", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_tutorial_nonobject_manifest_refused(self):
        # Round-13 audit F12: a present manifest that is not a JSON
        # object is unreadable state — FAIL found=1 unreadable=1,
        # not the old INFO found=0.
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "tutorial_shots.json"
            data.parent.mkdir(parents=True)
            data.write_text("[1, 2]", encoding="utf-8")
            code, out = self.run_cli(["shot", "tutorial", "--root", td])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("tools/data/tutorial_shots.json is not a JSON object", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1", out)

    def test_gaps_nonobject_states_refused(self):
        # Round-13 audit F12: same posture for the gaps survey.
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / "tools" / "data" / "shot-flows" / "states.json"
            cfg.parent.mkdir(parents=True)
            cfg.write_text("[1, 2]", encoding="utf-8")
            code, out = self.run_cli(["shot", "gaps", "--root", td])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("tools/data/shot-flows/states.json is not a JSON object", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1 problems=1", out)

    def test_gaps_changed_bad_ref_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = _test_shot2_gaps.GapsPublishChangedTests()._root(td)
            code, out = self.run_cli(
                ["shot", "gaps", "--root", str(root), "--changed", "origin/main"])
            self.assertEqual(code, 0)
            self.assertIn("RESULT", out)
