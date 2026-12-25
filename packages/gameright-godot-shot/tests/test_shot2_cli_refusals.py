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


class CliCropCaptureRefusalTests(CliDispatch2Case):

    def test_crop_zoom_out_refusals_are_fail(self):
        # Round-16 audit F1 + F2, the CLI shape: crop/zoom output
        # refusals answered RESULT INFO found=0 with exit 0 — a
        # folder --out (both commands), a non-overlapping crop
        # box, and any non-.png --out name (which PASSed, filled
        # with PNG bytes). All are refusals now: FAIL + exit 1,
        # nothing written, matching the img group and the shot
        # group's own input/argument refusals. The folder and
        # non-overlap INFO shapes were deliberate leaves in rounds
        # 13/15, overruled this round.
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "s.png", solid(16, 16))
            cases = [
                (["shot", "crop", str(png), "--box", "0,0,8,8",
                  "--out", td], "error=output-is-folder"),
                (["shot", "zoom", str(png), "--box", "0,0,8,8",
                  "--out", td], "error=output-is-folder"),
                (["shot", "crop", str(png), "--box", "0,0,8,8",
                  "--out", str(Path(td) / "c.jpg")], "error=output-extension"),
                (["shot", "zoom", str(png), "--box", "0,0,8,8",
                  "--out", str(Path(td) / "z.jpg")], "error=output-extension"),
                (["shot", "crop", str(png), "--box", "0,0,8,8",
                  "--out", str(Path(td) / "noext")], "error=output-extension"),
            ]
            for argv, needle in cases:
                code, out = self.run_cli(argv)
                self.assertEqual(code, 1, argv)
                self.assertIn("RESULT FAIL found=0", out, argv)
                self.assertIn(needle, out, argv)
                self.assertNotIn("Traceback", out, argv)
            self.assertFalse((Path(td) / "c.jpg").exists())
            self.assertFalse((Path(td) / "z.jpg").exists())
            self.assertFalse((Path(td) / "noext").exists())
            # The non-overlapping box: nothing produced, FAIL.
            target = Path(td) / "c.png"
            code, out = self.run_cli(
                ["shot", "crop", str(png), "--box", "100,100,4,4",
                 "--out", str(target)])
            self.assertEqual(code, 1)
            self.assertIn("does not overlap", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertFalse(target.exists())
            # Controls: .png outs still produce and PASS.
            code, out = self.run_cli(
                ["shot", "crop", str(png), "--box", "0,0,8,8",
                 "--out", str(target)])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)
            self.assertTrue(target.is_file())
            z_target = Path(td) / "z.png"
            code, out = self.run_cli(
                ["shot", "zoom", str(png), "--box", "0,0,8,8",
                 "--out", str(z_target)])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)
            self.assertTrue(z_target.is_file())

    def test_capture_out_refusals_are_fail_before_launch(self):
        # Round-16 audit F2 sweep: capture's --out names the PNG
        # file the game writes; a folder there, or a non-.png
        # name, was handed to the run unchecked. It refuses up
        # front through the shared helper, before any launch.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            for out_arg, needle in ((td, "error=output-is-folder"),
                                    ("shot.jpg", "error=output-extension")):
                code, out = self.run_cli(
                    ["shot", "capture", "--root", td,
                     "--godot", sys.executable, "--out", out_arg])
                self.assertEqual(code, 1, out_arg)
                self.assertIn(needle, out)
                self.assertIn("RESULT FAIL found=0", out)
                self.assertNotIn("Traceback", out)
            self.assertFalse((root / "_logs").exists())

    def test_capture_negative_seed_and_bad_scale_refuse_as_fail(self):
        # Round-13 audit F3 + F11: capture's argument refusals
        # (Bad --scale) exited 0 as INFO, and --seed -5 was silently
        # relabelled seed 1 by the protocol clamp. Both refuse as
        # FAIL before any launch.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
            for extra, needle in (
                (["--seed", "-5"], "Bad --seed"),
                (["--floor", "0"], "Bad --floor"),
                (["--scale", "0"], "Bad --scale"),
            ):
                code, out = self.run_cli(
                    ["shot", "capture", "--root", td,
                     "--godot", sys.executable, *extra])
                self.assertEqual(code, 1, extra)
                self.assertIn(needle, out)
                self.assertIn("RESULT FAIL", out)
                self.assertNotIn("Traceback", out)

    def test_review_without_reviewer_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            code, out = self.run_cli(
                ["shot", "review", str(png), "--question", "Is it red?",
                 "--out", str(Path(td) / "stage")])
            self.assertIn("RESULT FAIL", out)
            self.assertIn("No reviewer", out)

    def test_show_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "pics" / "a.png", solid(10, 10))
            code, out = self.run_cli(
                ["shot", "show", str(png), "--root", td, "--no-open"])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)
            self.assertTrue((Path(td) / "_logs" / "prove-view" / "ask").is_dir())
