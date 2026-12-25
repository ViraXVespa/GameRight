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


class CliTextsizeTests(CliDispatch2Case):

    def test_textsize_binary_config_fails_as_unreadable(self):
        with tempfile.TemporaryDirectory() as td:
            root, run = self._textsize_project(td, None)
            cfg = root / "tools" / "data" / "text-size.json"
            cfg.write_bytes(b"\xff\xfe\x00\x01")
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 1)
            self.assertIn("is not readable JSON", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1", out)

    def test_textsize_bad_cover_key_refused(self):
        # Round-17 audit F1: the verdict is FAIL + exit 1 now
        # (was INFO + exit 0 under the rounds-13/15 leave).
        with tempfile.TemporaryDirectory() as td:
            root, run = self._textsize_project(td, cover={"flow1main": 0.5})
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Bad cover in tools/data/text-size.json", out)
            self.assertIn("'flow1main'", out)
            self.assertIn('"flow/state": share', out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_textsize_bad_min_refused(self):
        # Round-17 audit F1 instance 3: a --min that is not a number
        # printed "Bad --min" but answered RESULT INFO + exit 0.
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            root, run = self._textsize_project(td, cfg)
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root),
                 "--from-dir", str(run), "--min", "banana"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Bad --min: 'banana' is not a number", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_textsize_unknown_viewport_refused(self):
        # Round-17 audit F1 instance 6: an unknown --viewport (or
        # --flow) name answered RESULT INFO + exit 0.
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            root, run = self._textsize_project(td, cfg)
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root),
                 "--from-dir", str(run), "--viewport", "nope"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Unknown viewport or flow: nope", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_textsize_absent_config_stays_info(self):
        # Round-17 control: the boundary the F1 fix must not cross —
        # a tree with no text-size.json at all named nothing against
        # state that does not exist, so the survey answer stays
        # INFO + exit 0.
        with tempfile.TemporaryDirectory() as td:
            code, out = self.run_cli(["shot", "textsize", "--root", td])
            self.assertEqual(code, 0)
            self.assertIn("No tools/data/text-size.json under this root", out)
            self.assertIn("RESULT INFO found=0", out)

    def test_textsize_good_cover_key_runs(self):
        with tempfile.TemporaryDirectory() as td:
            root, run = self._textsize_project(td, cover={"flow1/main": 0.5})
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Bad cover", out)
            self.assertIn("flow1/main", out)
            self.assertIn("cover 0.070", out)
            self.assertIn("found=1", out)
