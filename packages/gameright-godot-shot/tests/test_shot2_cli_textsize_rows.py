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


class CliTextsizeRowsTests(CliDispatch2Case):

    def test_textsize_missing_viewports_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            del cfg["viewports"]
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                'no "viewports"', "[width, height, dpr]")

    def test_textsize_missing_min_css_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            del cfg["min_css"]
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                'no "min_css"')

    def test_textsize_short_viewport_spec_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"],
                       viewports={"css": [1280, 720]})
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                "'css'", "[1280, 720]", "[width, height, dpr]")

    def test_textsize_nonobject_config_refused(self):
        # Round-13 audit F12: a present text-size.json that is not a
        # JSON object is unreadable state, not an absent file — FAIL
        # with unreadable=1 (the flows survey's posture), not the old
        # INFO found=0 this test used to pin. (Round-17 audit F1:
        # bad config/cover content now refuses at FAIL too, via
        # _assert_textsize_refused — the INFO leave noted here in
        # round 13 is overruled.)
        with tempfile.TemporaryDirectory() as td:
            root, run = self._textsize_project(td, "[1, 2]")
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("tools/data/text-size.json is not a JSON object", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1", out)

    def test_textsize_dashless_texts_file_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            root, run = self._textsize_project(
                td, cfg, texts_name="1.texts.json")
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("found=1", out)

    def test_textsize_row_without_text_runs(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            rows = [{"text": "Play", "px": 16, "path": "/root/Play"},
                    {"px": 8, "path": "/root/Tiny"}]
            root, run = self._textsize_project(td, cfg, rows=rows)
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("flow1/main", out)
            self.assertIn("found=1", out)

    def test_textsize_from_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "game"
            cfg_path = root / "tools" / "data" / "text-size.json"
            cfg_path.parent.mkdir(parents=True)
            cfg_path.write_text(json.dumps(_test_shot2_textsize.TextsizeTests.CFG), encoding="utf-8")
            run = _test_shot2_textsize.TextsizeTests()._run_dir(str(Path(td) / "work"))
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertIn("flow1/main", out)

    def test_textsize_run_bad_flow_header_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "proj"
            data = root / "tools" / "data"
            (data / "shot-flows").mkdir(parents=True)
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["badflow"])
            (data / "text-size.json").write_text(
                json.dumps(cfg), encoding="utf-8")
            (data / "shot-flows" / "badflow.json").write_text(json.dumps(
                {"name": "badflow", "width": "720p",
                 "steps": [{"op": "shot", "name": "main"}]}), encoding="utf-8")
            code, out = self.run_cli(["shot", "textsize", "--root", str(root)])
            # Round-17 audit F1: the verdict is FAIL + exit 1 now
            # (was INFO + exit 0); a flow the config names whose
            # header is bad is a refusal, not a survey answer.
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Bad flow in tools/data/shot-flows/badflow.json", out)
            self.assertIn("\"width\" is '720p', not a whole number", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_textsize_bad_allow_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"], allow=[])
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                '"allow" is not an object')
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"],
                       allow={"flow1/main": "big"})
            self._assert_textsize_refused(
                td, cfg, '"allow" entry', "'big'", "not a number")
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"], skip=["["])
            self._assert_textsize_refused(
                td, cfg, '"skip" entry', "not a usable pattern")

    def test_textsize_bad_flows_and_gate_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=5)
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                '"flows" is not a list of names')
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"], gate=5)
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                '"gate" is not a list of names')

    def test_textsize_bad_cover_value_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"],
                       cover={"flow1/main": "lots"})
            self._assert_textsize_refused(
                td, cfg, "Bad cover in tools/data/text-size.json",
                "cover entry 'flow1/main' is 'lots', not a number")
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"],
                       cover=["flow1/main"])
            self._assert_textsize_refused(
                td, cfg, "Bad cover in tools/data/text-size.json",
                '"cover" is not an object')

    def test_textsize_row_with_nonstring_text_or_path_runs(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            rows = [{"text": 5, "px": 20, "path": "/root/Bad"},
                    {"text": "hi", "px": 20, "path": 5},
                    {"text": "Play", "px": 16, "path": "/root/Play"}]
            root, run = self._textsize_project(td, cfg, rows=rows)
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("flow1/main", out)
            self.assertIn('"Play"', out)
            self.assertIn("found=1", out)

    def test_textsize_unusable_cover_doc_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"])
            root, run = self._textsize_project(td, cfg)
            (run / "css" / "flow1" / "01-main.cover.json").write_text(
                "{}", encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("flow1/main", out)
            self.assertNotIn("cover 0.070", out)
            self.assertIn("found=1", out)
