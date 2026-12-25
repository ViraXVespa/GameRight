from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record


class TextsizeTests(unittest.TestCase):
    CFG = {
        "min_css": 12, "viewports": {"css": [400, 800, 1.0]},
        "gate": ["css"], "skip": [], "allow": {}, "cover": {"flow1/main": 0.5},
    }

    def _run_dir(self, td: str) -> Path:
        run = Path(td) / "run" / "css" / "flow1"
        run.mkdir(parents=True)
        (run / "01-main.texts.json").write_text(json.dumps([
            {"text": "Play", "px": 16, "path": "/root/Play"},
            {"text": "Tiny", "px": 8, "path": "/root/Tiny"},
        ]), encoding="utf-8")
        (run / "01-main.cover.json").write_text(json.dumps(
            {"vp": [400, 800], "rects": [[0, 0, 200, 112]]}), encoding="utf-8")
        return Path(td) / "run"

    def test_cover_share(self):
        self.assertEqual(
            record.textsize_cover_share({"vp": [100, 50], "rects": [[0, 0, 10, 10], [5, 5, 10, 10]]}),
            0.035)
        self.assertEqual(
            record.textsize_cover_share({"vp": [400, 800], "rects": [[0, 0, 200, 112]]}), 0.07)

    def test_summarize_and_gate(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            rep = record.textsize_summarize(run, self.CFG)
            row = rep["css"]["flow1/main"]
            self.assertEqual(row["min"], 8.0)
            self.assertEqual(row["under"], 1)
            cov = record.textsize_covers(run, self.CFG, ["css"])
            self.assertEqual(cov["css"]["flow1/main"], 0.07)
            gated = record.build_textsize(Path(td), self.CFG, rep, cov,
                                        vps=["css"], gate=True, run_errors=[])
            self.assertEqual(gated.status, "FAIL")
            self.assertEqual(gated.fields["under"], 1)
            noted = record.build_textsize(Path(td), self.CFG, rep, cov,
                                        vps=["css"], gate=False, run_errors=[])
            self.assertEqual(noted.status, "INFO")

    def test_covers_skip_unusable_cover_doc(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            cover = run / "css" / "flow1" / "01-main.cover.json"
            for bad in ("[1, 2]", "{}", json.dumps({"vp": [400, 800]}),
                        json.dumps({"rects": []}),
                        json.dumps({"vp": [400, 800], "rects": [["a", 0, 1, 1]]})):
                cover.write_text(bad, encoding="utf-8")
                self.assertEqual(record.textsize_covers(run, self.CFG, ["css"]), {})
            cover.write_text(json.dumps(
                {"vp": [400, 800], "rects": [[0, 0, 200, 112]]}), encoding="utf-8")
            self.assertEqual(record.textsize_covers(run, self.CFG, ["css"]),
                             {"css": {"flow1/main": 0.07}})

    def test_cover_key_shape(self):
        self.assertEqual(record.textsize_cover_error(self.CFG), "")
        self.assertEqual(record.textsize_cover_error({}), "")
        for bad in ("flow1main", "flow1/", "/main"):
            err = record.textsize_cover_error({"cover": {bad: 0.5}})
            self.assertIn(repr(bad), err)
            self.assertIn('"flow/state"', err)

    def test_cover_value_shape(self):
        self.assertEqual(record.textsize_cover_error(self.CFG), "")
        self.assertIn('"cover" is not an object',
                      record.textsize_cover_error({"cover": ["flow1/main"]}))
        err = record.textsize_cover_error({"cover": {"flow1/main": "lots"}})
        self.assertIn("'flow1/main'", err)
        self.assertIn("'lots'", err)
        self.assertIn("not a number", err)

    def test_config_shape(self):
        self.assertEqual(record.textsize_config_error(self.CFG), "")
        no_vps = {k: v for k, v in self.CFG.items() if k != "viewports"}
        self.assertIn('no "viewports"', record.textsize_config_error(no_vps))
        self.assertIn('"viewports" is not an object',
                      record.textsize_config_error({"viewports": [400, 800]}))
        short = dict(self.CFG, viewports={"css": [1280, 720]})
        err = record.textsize_config_error(short)
        self.assertIn("'css'", err)
        self.assertIn("[width, height, dpr]", err)
        wordy = dict(self.CFG, viewports={"css": [400, 800, "one"]})
        self.assertIn("'css'", record.textsize_config_error(wordy))
        no_min = {k: v for k, v in self.CFG.items() if k != "min_css"}
        self.assertIn('no "min_css"', record.textsize_config_error(no_min))
        self.assertIn('"min_css" is', record.textsize_config_error(
            dict(self.CFG, min_css="12")))

    def test_config_secondary_sections(self):
        self.assertEqual(record.textsize_config_error(dict(
            self.CFG, allow={"flow1/main": 9}, skip=["Tiny"],
            flows=["flow1"], gate=["css"])), "")
        for cfg, needle in (
            (dict(self.CFG, allow=[]), '"allow" is not an object'),
            (dict(self.CFG, allow={"flow1/main": "big"}), '"allow" entry'),
            (dict(self.CFG, allow={"[": 5}), '"allow" key'),
            (dict(self.CFG, skip="Tiny"), '"skip" is not a list of patterns'),
            (dict(self.CFG, skip=[5]), '"skip" is not a list of patterns'),
            (dict(self.CFG, skip=["["]), '"skip" entry'),
            (dict(self.CFG, flows=5), '"flows" is not a list of names'),
            (dict(self.CFG, flows=[5]), '"flows" is not a list of names'),
            (dict(self.CFG, gate=5), '"gate" is not a list of names'),
            (dict(self.CFG, gate=[5]), '"gate" is not a list of names'),
        ):
            self.assertIn(needle, record.textsize_config_error(cfg), cfg)
        err = record.textsize_config_error(
            dict(self.CFG, allow={"flow1/main": "big"}))
        self.assertIn("'big'", err)
        self.assertIn("not a number", err)
        err = record.textsize_config_error(dict(self.CFG, skip=["["]))
        self.assertIn("not a usable pattern", err)

    def test_screen_rows_skips_dashless_dump(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            fdir = run / "css" / "flow1"
            (fdir / "1.texts.json").write_text(json.dumps(
                [{"text": "Stray", "px": 30, "path": "/root/Stray"}]),
                encoding="utf-8")
            rows = record.textsize_screen_rows(fdir, 1.0, [])
            self.assertEqual(sorted(rows), ["main"])

    def test_screen_rows_skips_non_numeric_px(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            fdir = run / "css" / "flow1"
            (fdir / "01-main.texts.json").write_text(json.dumps([
                {"text": "Wordy", "px": "big", "path": "/root/Wordy"},
                {"text": "Listy", "px": [16], "path": "/root/Listy"},
                {"text": "Play", "px": 16, "path": "/root/Play"},
            ]), encoding="utf-8")
            rows = record.textsize_screen_rows(fdir, 1.0, [])
            self.assertEqual([r["text"] for r in rows["main"]], ["Play"])
            self.assertEqual(rows["main"][0]["css"], 16.0)

    def test_screen_rows_skips_nonstring_text_or_path(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            fdir = run / "css" / "flow1"
            (fdir / "01-main.texts.json").write_text(json.dumps([
                {"text": 5, "px": 20, "path": "/root/Bad"},
                {"text": "hi", "px": 20, "path": 5},
                {"text": "Play", "px": 16, "path": "/root/Play"},
            ]), encoding="utf-8")
            rows = record.textsize_screen_rows(fdir, 1.0, [])
            self.assertEqual([r["text"] for r in rows["main"]], ["Play"])
            rep = record.textsize_summarize(run, self.CFG)
            self.assertEqual(rep["css"]["flow1/main"]["text"], "Play")

    def test_screen_rows_skips_non_utf8_dump(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            fdir = run / "css" / "flow1"
            (fdir / "01-main.texts.json").write_bytes(b'\xff\xfe[{"text": "x", "px": 9}]')
            self.assertEqual(record.textsize_screen_rows(fdir, 1.0, []), {})

    def test_summarize_row_without_text(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            (run / "css" / "flow1" / "01-main.texts.json").write_text(
                json.dumps([
                    {"text": "Play", "px": 16, "path": "/root/Play"},
                    {"px": 8, "path": "/root/Tiny"},
                ]), encoding="utf-8")
            rep = record.textsize_summarize(run, self.CFG)
            row = rep["css"]["flow1/main"]
            self.assertEqual(row["min"], 8.0)
            self.assertEqual(row["text"], "")

    def test_skip_regex_drops_rows(self):
        with tempfile.TemporaryDirectory() as td:
            run = self._run_dir(td)
            cfg = dict(self.CFG, skip=["Tiny"])
            rows = record.textsize_screen_rows(run / "css" / "flow1", 1.0, cfg["skip"])
            self.assertEqual([r["text"] for r in rows["main"]], ["Play"])
