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


class CliDispatch2Tests(CliDispatch2Case):

    def test_zoom_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "s.png", solid(16, 16))
            code, out = self.run_cli(["shot", "zoom", str(png), "--box", "0,0,8,8"])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)

    def test_file_commands_missing_input_is_fail(self):
        # Round-15 audit F1: the shot file commands answered a
        # missing named input with RESULT INFO found=0 and exit 0,
        # so a driver could not tell "the input was missing" from
        # success. `shot show` and the img group refuse the same
        # condition with FAIL + exit 1; now these do too.
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "s.png", solid(16, 16))
            missing = str(Path(td) / "nope.png")
            cases = [
                ["shot", "crop", missing, "--box", "0,0,5,5",
                 "--out", str(Path(td) / "c.png")],
                ["shot", "zoom", missing, "--out", str(Path(td) / "z.png")],
                ["shot", "diff", missing, str(png)],
                ["shot", "diff", str(png), missing],
                ["shot", "inspect", missing],
                ["shot", "inspect", td],
                ["shot", "ocr", missing],
            ]
            for argv in cases:
                code, out = self.run_cli(argv)
                self.assertEqual(code, 1, argv)
                self.assertIn("RESULT FAIL found=0", out, argv)
                self.assertNotIn("Traceback", out, argv)
            # A truncated (unreadable) PNG refuses the same way.
            trunc = Path(td) / "trunc.png"
            trunc.write_bytes(b"\x89PNG\r\n\x1a\nshort")
            code, out = self.run_cli(["shot", "inspect", str(trunc)])
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL found=0", out)
            # A bad --min-conf is an argument refusal: FAIL too.
            code, out = self.run_cli(
                ["shot", "ocr", str(png), "--min-conf", "banana"])
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL found=0", out)
            # Controls: valid inputs behave exactly as before.
            # (Inspect needs a non-uniform image: a solid one is
            # blank, which inspect FAILs on by design.)
            px = bytearray()
            for _y in range(16):
                for x in range(16):
                    px += bytes((200, 30, 30, 255)) if x < 8 else bytes((30, 30, 200, 255))
            varied = write_png(Path(td) / "v.png", pngimg.Image(16, 16, bytes(px)))
            code, out = self.run_cli(["shot", "inspect", str(varied)])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)
            code, out = self.run_cli(["shot", "diff", str(png), str(png)])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)

    def test_capture_missing_steps_file_is_fail(self):
        # Round-15 audit F1 sweep: capture's --steps names an input
        # file; a missing one answered INFO + exit 0 although the
        # run it asks for can never happen (the `shot flow`
        # not-found refusal, round-14 F3, is the model).
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                '; fake\n[application]\nconfig/name="x"\n', encoding="utf-8")
            # The binary is a bystander — the steps refusal
            # precedes any launch — but it must stand on the
            # host for the preflight to pass it over: a
            # planted exit-0 fake in the platform's form
            # (issue #946; "/bin/true" stands only on POSIX).
            fake = root / "true.py"
            fake.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "capture", "--root", td,
                 "--steps", "missing-steps.json",
                 "--godot", str(executable_form(fake))])
            self.assertEqual(code, 1)
            self.assertIn("Steps file not found", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertNotIn("Traceback", out)

    def test_crop_zoom_zero_dispatch_refuses_not_defaults(self):
        # Round-12 audit F4, the handler half: --zoom 0 was read
        # through "or 2", so the explicit 0 never reached the
        # builder's 1-16 refusal and the crop ran at zoom 2.
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "s.png", solid(16, 16))
            target = Path(td) / "c.png"
            code, out = self.run_cli(
                ["shot", "crop", str(png), "--box", "0,0,8,8",
                 "--zoom", "0", "--out", str(target)])
            self.assertIn("--zoom 0 is outside 1-16", out)
            # Round-13 audit F3: argument refusals are FAIL + exit 1.
            self.assertIn("RESULT FAIL", out)
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertFalse(target.exists())
            # Control: the default (no --zoom) still crops at 2.
            code, out = self.run_cli(
                ["shot", "crop", str(png), "--box", "0,0,8,8",
                 "--out", str(target)])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)
            self.assertTrue(target.is_file())

    def test_zoom_scale_zero_dispatch_refuses_not_defaults(self):
        # Round-12 audit F4, the handler half: --scale 0 was read
        # through "or 4" and rendered at scale 4 under PASS.
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "s.png", solid(16, 16))
            target = Path(td) / "z.png"
            code, out = self.run_cli(
                ["shot", "zoom", str(png), "--box", "0,0,8,8",
                 "--scale", "0", "--out", str(target)])
            self.assertIn("not a positive whole number", out)
            # Round-13 audit F3: argument refusals are FAIL + exit 1.
            self.assertIn("RESULT FAIL", out)
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
