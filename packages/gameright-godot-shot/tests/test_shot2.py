"""Tests for the shot group's batch 2: zoom, ocr, textsize, movie,
fullmap, review, show, tutorial, and the gaps publish/--changed pass.

Same shape as test_shot.py: the pure builders are tested directly on
synthetic fixtures, the OCR measurements run against a fake tesseract
(and the real one when installed), and CLI dispatch goes through
cli.main. Godot runs are not faked here — the run-side handlers share
batch 1's machinery, which test_shot.py covers.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fakebin import executable_form
from gameright.core import platformfact
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from gameright.core import cli
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from gameright.godot_shot import flows as shot_flows
from gameright.media import clip as media_clip


def solid(w: int, h: int, rgba=(200, 30, 30, 255)) -> pngimg.Image:
    return pngimg.Image(w, h, bytes(rgba) * (w * h))


def write_png(path: Path, image: pngimg.Image) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(path, image)
    return path


class ZoomTests(unittest.TestCase):
    def test_to_full_exact_double(self):
        box, clamped = images.zoom_to_full((1, 1, 3, 3), (4, 4), (8, 8))
        self.assertEqual(box, (2, 2, 6, 6))
        self.assertFalse(clamped)

    def test_to_full_rounds_outward_on_odd_sizes(self):
        box, _ = images.zoom_to_full((4, 4, 5, 5), (5, 5), (8, 8))
        self.assertEqual(box, (6, 6, 8, 8))

    def test_to_full_clamps_and_says_so(self):
        box, clamped = images.zoom_to_full((-1, -1, 2, 2), (8, 8), (8, 8))
        self.assertEqual(box, (0, 0, 2, 2))
        self.assertTrue(clamped)

    def test_regions_box_center_norm(self):
        regs, err = images.zoom_regions(
            ["10,10,20,20"], ["50,50"], "10,10", ["0,0,0.5,0.5"],
            "down", (100, 100), (100, 100))
        self.assertEqual(err, "")
        boxes = [b for _label, b in regs]
        self.assertEqual(boxes, [(10, 10, 30, 30), (45, 45, 55, 55), (0, 0, 50, 50)])

    def test_regions_reject_bad_numbers(self):
        _regs, err = images.zoom_regions(["1,2,3"], [], "64,64", [], "down", (10, 10), (10, 10))
        self.assertIn("needs 4", err)

    def test_resolve_original_rules(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "shot.png", solid(4, 4))
            self.assertIsNone(images.zoom_resolve(src)[0])
            full = write_png(Path(td) / "full" / "shot.png", solid(8, 8))
            got, _note = images.zoom_resolve(src)
            self.assertEqual(got, full)
            stale = os.stat(src).st_mtime - 200
            os.utime(full, (stale, stale))
            got, note = images.zoom_resolve(src)
            self.assertIsNone(got)
            self.assertIn("stale", note)
            write_png(full, solid(8, 4))
            now = os.stat(src).st_mtime
            os.utime(full, (now, now))
            got, note = images.zoom_resolve(src)
            self.assertIsNone(got)
            self.assertIn("does not match", note)

    def test_build_zoom_without_original(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64", norms=[],
                space="down", scale=2, grid=False, out=None)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["original"], 0)
            out = Path(td) / "s-zoom.png"
            self.assertTrue(out.is_file())
            self.assertEqual(pngimg.png_size(out), (16, 16))

    def test_build_zoom_montage_for_several_regions(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(32, 32))
            out = Path(td) / "z.png"
            found = images.build_zoom(
                src, boxes=["0,0,8,8", "16,16,8,8"], centers=[], size_text="64,64",
                norms=[], space="down", scale=1, grid=False, out=out)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["regions"], 2)
            self.assertGreater(pngimg.png_size(out)[0], 8)

    def test_build_zoom_out_folder_refused_not_traceback(self):
        # Round-11 audit F2, the zoom half: --out naming a folder
        # died as a raw IsADirectoryError, no RESULT line.
        # Round-16 audit F1: the refusal's verdict is FAIL now, not
        # INFO — the rounds-11-15 deliberate leave is overruled.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64", norms=[],
                space="down", scale=2, grid=False, out=Path(td))
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "output-is-folder")
            self.assertIn("Output is a folder, not a PNG file",
                          "\n".join(found.lines))

    def test_build_zoom_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1, the zoom half: --out under an existing
        # file passed the folder check and died in the writer's
        # mkdir as a raw FileExistsError traceback.
        # Round-16 audit F1: the write refusal's verdict is FAIL
        # now, not INFO — the deliberate leave is overruled.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            blocker = Path(td) / "blocker"
            blocker.write_bytes(b"a file, not a folder")
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64", norms=[],
                space="down", scale=2, grid=False, out=blocker / "z.png")
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 0)
            self.assertIn("cannot write", "\n".join(found.lines))
            self.assertNotIn("Traceback", "\n".join(found.lines))

    def test_build_zoom_out_non_png_extension_refused(self):
        # Round-16 audit F2, the zoom half: --out z.jpg (or no
        # extension) was silently filled with PNG bytes under a
        # PASS. Refused up front as FAIL, nothing written.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            for name in ("z.jpg", "noext"):
                target = Path(td) / name
                found = images.build_zoom(
                    src, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                    norms=[], space="down", scale=2, grid=False, out=target)
                self.assertEqual(found.status, "FAIL", name)
                self.assertEqual(found.fields["found"], 0)
                self.assertEqual(found.fields["error"], "output-extension")
                self.assertIn("not .png", "\n".join(found.lines))
                self.assertFalse(target.exists(), name)
            # Control: a .png name still zooms.
            out = Path(td) / "z.png"
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                norms=[], space="down", scale=2, grid=False, out=out)
            self.assertEqual(found.status, "PASS")
            self.assertTrue(out.is_file())

    def test_build_zoom_missing_and_unreadable_are_fail(self):
        # Round-15 audit F1: a missing or unreadable named input is
        # a refusal (FAIL), not INFO — matching `shot show` and the
        # img group; a driver could not tell "input missing" from
        # success by exit code.
        with tempfile.TemporaryDirectory() as td:
            missing = images.build_zoom(
                Path(td) / "nope.png", boxes=["0,0,8,8"], centers=[],
                size_text="64,64", norms=[], space="down", scale=2,
                grid=False, out=None)
            self.assertEqual(missing.status, "FAIL")
            self.assertEqual(missing.fields["found"], 0)
            bad = Path(td) / "bad.png"
            bad.write_bytes(b"this is not a png\n")
            unreadable = images.build_zoom(
                bad, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                norms=[], space="down", scale=2, grid=False, out=None)
            self.assertEqual(unreadable.status, "FAIL")
            self.assertEqual(unreadable.fields["found"], 0)
            self.assertIn("is not readable", "\n".join(unreadable.lines))

    def test_build_zoom_nonpositive_scale_refused(self):
        # Round-12 audit F4: --scale 0 was silently defaulted by the
        # handler and --scale -2 silently clamped to 1 by the tile
        # renderer; both rendered a different command under PASS.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            for scale in (0, -2):
                found = images.build_zoom(
                    src, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                    norms=[], space="down", scale=scale, grid=False,
                    out=Path(td) / "z.png")
                # Round-13 audit F3: the refusal is FAIL, not INFO.
                self.assertEqual(found.status, "FAIL", scale)
                self.assertEqual(found.fields["found"], 0)
                self.assertIn("not a positive whole number",
                              "\n".join(found.lines))
                self.assertFalse((Path(td) / "z.png").exists())


class MontageTests(unittest.TestCase):
    def test_montage_geometry(self):
        sheet = imgops.montage([solid(10, 10), solid(10, 10)], ["a", "b"])
        self.assertEqual((sheet.width, sheet.height), (44, 40))

    def test_grid_shape(self):
        self.assertEqual(imgops.grid_shape(2, 10, 20), (2, 1))
        self.assertEqual(imgops.grid_shape(2, 20, 10), (1, 2))
        self.assertEqual(imgops.grid_shape(9, 10, 10), (3, 3))
        self.assertEqual(imgops.grid_shape(1, 10, 10), (1, 1))

    def test_compose_group_fits_smallest(self):
        sheet = imgops.compose_group([solid(20, 10), solid(20, 10)], ["x", "y"])
        self.assertEqual((sheet.width, sheet.height), (36, 72))


FAKE_TESSERACT = """#!/usr/bin/env python3
import sys
rows = [
    "level\\tpage_num\\tblock_num\\tpar_num\\tline_num\\tword_num\\tleft\\ttop\\twidth\\theight\\tconf\\ttext",
    "5\\t1\\t1\\t1\\t1\\t1\\t20\\t20\\t120\\t80\\t95\\tHello",
    "5\\t1\\t1\\t1\\t1\\t2\\t160\\t20\\t120\\t80\\t93\\tworld",
]
print("\\n".join(rows))
"""


class OcrTests(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(images.ocr_rate(90, 10, 5, 3), "ok")
        self.assertEqual(images.ocr_rate(70, 10, 5, 3), "weak")
        self.assertEqual(images.ocr_rate(90, 10, 5, 3, 0.5), "fail")
        self.assertEqual(images.ocr_rate(90, 10, 5, 0), "fail")

    def test_x_height(self):
        words = [{"text": "Hello", "height": 20}]
        self.assertEqual(images.ocr_x_height(words, 1080), 11.0)
        words = [{"text": "OK", "height": 20}]
        self.assertEqual(images.ocr_x_height(words, 1080), 14.0)

    def test_contrast_black_on_white(self):
        px = bytearray(bytes((255, 255, 255, 255)) * (20 * 10))
        for y in range(2, 7):
            for x in range(2, 12):
                o = (y * 20 + x) * 4
                px[o : o + 4] = bytes((0, 0, 0, 255))
        image = pngimg.Image(20, 10, bytes(px))
        words = [{"left": 2, "top": 2, "width": 10, "height": 5}]
        self.assertGreater(images.ocr_contrast(image, words), 10)

    def _word_image(self) -> pngimg.Image:
        px = bytearray(bytes((255, 255, 255, 255)) * (200 * 60))
        for (x0, y0, w, h) in ((10, 10, 60, 40), (80, 10, 60, 40)):
            for y in range(y0, y0 + h):
                for x in range(x0, x0 + w):
                    o = (y * 200 + x) * 4
                    px[o : o + 4] = bytes((0, 0, 0, 255))
        return pngimg.Image(200, 60, bytes(px))

    def test_analyse_with_fake_tesseract(self):
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "faketesseract"
            exe.write_text(FAKE_TESSERACT, encoding="utf-8")
            exe.chmod(0o755)
            exe = executable_form(exe)
            png = write_png(Path(td) / "t.png", self._word_image())
            row = images.ocr_analyse(str(exe), png, None, "Hello world", 6)
            self.assertEqual(row["text"], "Hello world")
            self.assertEqual(row["conf"], 94.0)
            self.assertEqual(row["match"], 1.0)
            self.assertEqual(row["read"], "ok")

    def test_box_outside_image_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "t.png", solid(10, 10))
            with self.assertRaises(ValueError):
                images.ocr_analyse("unused", png, (5, 5, 20, 20), "", 6)

    def test_missing_input_is_fail(self):
        # Round-15 audit F1: a missing named input is a refusal
        # (FAIL), not INFO — the check runs before tesseract is
        # even looked for, matching `shot show` and the img group.
        with tempfile.TemporaryDirectory() as td:
            found = images.build_ocr([Path(td) / "nope.png"])
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 0)
            self.assertIn("Not a file", "\n".join(found.lines))
            # A directory where a file is required refuses the same.
            found = images.build_ocr([Path(td)])
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 0)

    def test_missing_tesseract_fails_in_words(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "t.png", solid(10, 10))
            with mock.patch("gameright.godot_shot.images.ocr.tesseract_exe", return_value=""):
                found = images.build_ocr([png])
            self.assertEqual(found.status, "FAIL")
            self.assertTrue(any("not installed" in ln for ln in found.lines))
            self.assertTrue(any("never" in ln or "not skip" in ln or "does not skip" in ln
                                for ln in found.lines))

    @unittest.skipUnless(shutil.which("tesseract"), "tesseract not installed")
    def test_real_tesseract_reads_rendered_text(self):
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            self.skipTest("Pillow not available to render the fixture")
        with tempfile.TemporaryDirectory() as td:
            img = Image.new("RGB", (900, 140), "white")
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 56)
            except OSError:
                font = ImageFont.load_default(size=56)
            draw.text((30, 40), "Report bug to the guild", fill="black", font=font)
            png = Path(td) / "text.png"
            img.save(png)
            try:
                row = images.ocr_analyse(images.tesseract_exe(), png, None,
                                       "Report bug to the guild", 6)
            except RuntimeError as exc:
                if "timed out" in str(exc):
                    self.skipTest("tesseract starved under load; the fake-"
                                  "tesseract test covers the pipeline")
                raise
            self.assertGreaterEqual(row["match"], 0.8, row)
            self.assertIn(row["read"], ("ok", "weak"), row)
            self.assertGreater(row["conf"], 50, row)


class TesseractExeTests(unittest.TestCase):
    """Issue #303: the Tesseract setting's name is $GAMERIGHT_TESSERACT.
    Issue #404: the one-release legacy fallback is removed — the old
    name is not read at all."""

    def _exe_file(self, td: str) -> Path:
        exe = Path(td) / "faketesseract"
        exe.write_text(FAKE_TESSERACT, encoding="utf-8")
        exe.chmod(0o755)
        return executable_form(exe)

    def _exe_with_env(self, env: dict) -> tuple[str, str]:
        err = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=True):
            os.environ.update(env)
            with mock.patch.object(sys, "stderr", err):
                return images.tesseract_exe(), err.getvalue()

    def test_primary_name_wins_and_is_quiet(self):
        with tempfile.TemporaryDirectory() as td:
            exe = self._exe_file(td)
            got, err = self._exe_with_env(
                {"GAMERIGHT_TESSERACT": str(exe)})
            self.assertEqual(got, str(exe))
            self.assertEqual(err, "")

    def test_env_names_naming_no_file_fall_through_to_path(self):
        got, err = self._exe_with_env(
            {"PATH": os.environ.get("PATH", ""),
             "GAMERIGHT_TESSERACT": "/no/such/tesseract"})
        self.assertEqual(got, shutil.which("tesseract") or "")
        self.assertEqual(err, "")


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


class MovieTests(unittest.TestCase):
    DATA = {
        "movies": {"intro": {"scenario": "at-camp", "about": "walk in",
                             "timeline": [{"op": "key", "name": "up"}]}},
        "scenarios": {"at-camp": {"flow": "enter", "state": "camp",
                                  "steps": [{"op": "wait", "ms": 100}]}},
        "views": {}, "sets": {},
    }
    FLOWS = {"enter": {"scene": "camp", "steps": [
        {"op": "shot", "name": "intro"},
        {"op": "assert_texts", "has": ["x"]},
        {"op": "key", "name": "w"},
        {"op": "shot", "name": "camp"},
        {"op": "key", "name": "s"},
    ]}}

    def test_state_flow_cut(self):
        cut = record.movie_state_flow(self.FLOWS["enter"], "camp")
        ops = [(s.get("op"), s.get("name")) for s in cut["steps"]]
        self.assertEqual(ops, [("key", "w"), ("shot", "camp")])
        self.assertIsNone(record.movie_state_flow(self.FLOWS["enter"], "nope"))

    def test_compose(self):
        flow, err = record.movie_compose(self.DATA, "intro", Path("/x"), self.FLOWS)
        self.assertEqual(err, "")
        ops = [s.get("op") for s in flow["steps"]]
        self.assertEqual(ops, ["key", "wait", "mark", "key", "mark", "shot"])
        self.assertEqual(flow["scene"], "camp")
        self.assertEqual(flow["fixed_fps"], 30)
        self.assertEqual((flow["width"], flow["height"]), (1280, 720))

    def test_compose_unknown_movie(self):
        _flow, err = record.movie_compose(self.DATA, "nope", Path("/x"), self.FLOWS)
        self.assertIn("no movie", err)

    def test_marks(self):
        at = record.movie_marks(["SHOT: mark name=start frame=12", "noise",
                               "SHOT: mark name=end frame=99"])
        self.assertEqual(at, {"start": 12, "end": 99})

    def test_list_lines(self):
        lines = record.build_movie_list(self.DATA)
        self.assertTrue(any(ln.startswith("movie intro") for ln in lines))
        self.assertTrue(any(ln.startswith("scenario at-camp") for ln in lines))

    def test_catalog_error_accepts_the_fixture_and_absent_sections(self):
        self.assertEqual(record.movie_catalog_error(self.DATA), "")
        self.assertEqual(record.movie_catalog_error({}), "")
        self.assertEqual(record.movie_catalog_error(
            {"sets": {"wide": ["a", "b"]}}), "")

    def test_catalog_error_names_wrong_typed_sections(self):
        for data, needle in (
            ({"movies": [1]}, '"movies" is not an object'),
            ({"scenarios": [1]}, '"scenarios" is not an object'),
            ({"views": "x"}, '"views" is not an object'),
            ({"sets": [1]}, '"sets" is not an object'),
            ({"movies": None}, '"movies" is not an object'),
        ):
            self.assertIn(needle, record.movie_catalog_error(data), data)

    def test_catalog_error_names_wrong_typed_entries(self):
        for data, needle in (
            ({"movies": {"a": 5}}, "\"movies\" entry 'a' is not an object"),
            ({"scenarios": {"a": "x"}}, "\"scenarios\" entry 'a' is not an object"),
            ({"views": {"a": [1]}}, "\"views\" entry 'a' is not an object"),
            ({"sets": {"a": {"b": 1}}}, "\"sets\" entry 'a' is not a list of view names"),
            ({"sets": {"a": [1]}}, "\"sets\" entry 'a' is not a list of view names"),
        ):
            self.assertIn(needle, record.movie_catalog_error(data), data)

    def test_catalog_error_names_bad_entry_fields(self):
        for data, needle in (
            ({"movies": {"a": {"fps": "thirty"}}},
             "\"fps\" is 'thirty', not a whole number"),
            ({"movies": {"a": {"width": "wide"}}},
             "\"width\" is 'wide', not a whole number"),
            ({"movies": {"a": {"height": [720]}}},
             "\"height\" is [720], not a whole number"),
            ({"movies": {"a": {"seed": None}}},
             "\"seed\" is None, not a whole number"),
            ({"movies": {"a": {"timeline": {"x": 1}}}},
             "\"timeline\" is not a list"),
            ({"scenarios": {"a": {"steps": {"x": 1}}}},
             "\"steps\" is not a list"),
            ({"scenarios": {"a": {"floor": "first"}}},
             "\"floor\" is 'first', not a whole number"),
        ):
            self.assertIn(needle, record.movie_catalog_error(data), data)
        # Numeric strings parse, as they always have through the compose.
        self.assertEqual(record.movie_catalog_error(
            {"movies": {"a": {"fps": "30", "width": "1280"}}}), "")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_encode_seq_and_cut(self):
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td) / "raw"
            raw.mkdir()
            for i in range(3):
                write_png(raw / f"f{i:08d}.png", solid(16, 16, (i * 60, 0, 0, 255)))
            out = Path(td) / "clip.mp4"
            media_clip.encode_seq(raw / "f%08d.png", 30, 0, 3, out)
            self.assertGreater(out.stat().st_size, 0)
            out2 = Path(td) / "clip2.mp4"
            first, count, err = record.movie_cut(raw, {"start": 0, "end": 2}, 30, out2)
            self.assertEqual((first, count, err), (0, 3, ""))
            self.assertTrue(out2.is_file())

    def test_cut_without_media_toolset_refuses_plainly(self):
        # A core+godot-shot-only install has no gameright.media: the
        # encode door returns the plain install instruction as its
        # error instead of dying on the import (audit S1). The
        # instruction names the declared `movie` extra — the one
        # command that completes a standalone install (issue #209) —
        # with the direct distribution install as the alternative.
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td) / "raw"
            raw.mkdir()
            write_png(raw / "f00000000.png", solid(16, 16))
            with mock.patch.object(record.movie_flows, "_media_clip", return_value=None):
                first, count, err = record.movie_cut(
                    raw, {"start": 0, "end": 0}, 30, Path(td) / "clip.mp4")
            self.assertEqual((first, count), (0, 0))
            self.assertEqual(err, record.MEDIA_MISSING)
            self.assertIn('pip install "gameright-godot-shot[movie]"', err)
            self.assertIn("pip install gameright-media", err)

    def test_media_clip_found_when_media_installed(self):
        # Control beside the refusal: with the media toolset present
        # the helper hands back the real module.
        self.assertIs(record._media_clip(), media_clip)


class _RunCliMixin:
    """The one shared copy of the in-process CLI runner (F-007); the
    four classes below used to redefine this identical method each."""

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream)
        return code, stream.getvalue()


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class MovieCutGateTests(_RunCliMixin, unittest.TestCase):
    """The movie cut gate (#230, #233): a refused cut reports the
    verdict's real reasons and the marks' true state — never a
    missed end mark that was reached — and names the raw frames it
    kept; --lenient cuts over a failed verdict when the end mark
    was reached, labelled, and still refuses when it was not."""

    DATA = {
        "movies": {"intro": {"scenario": "at-camp", "about": "walk in",
                             "width": 16, "height": 16, "fps": 30}},
        "scenarios": {"at-camp": {"scene": "camp", "steps": []}},
        "views": {}, "sets": {},
    }
    ERROR_LINE = ("ERROR: Failed to instantiate an autoload, "
                  "can't load from path: res://addons/godot_ai/helper.gd")
    MARKS = ["SHOT: mark name=start frame=0", "SHOT: mark name=end frame=4"]

    def _tree(self, td):
        root = Path(td) / "tree"
        (root / "tools" / "data").mkdir(parents=True)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        (root / "tools" / "data" / "movies.json").write_text(
            json.dumps(self.DATA), encoding="utf-8")
        return root

    def _fake_godot(self, folder, *, marks, errors=(), plain=()):
        png = write_png(folder / "seed.png", solid(64, 64))
        blob = base64.b64encode(png.read_bytes()).decode("ascii")
        prints = "".join(f"    print({ln!r})\n" for ln in [*plain, *marks, *errors])
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOB = {blob!r}\n"
            "argv = sys.argv[1:]\n"
            "if '--write-movie' not in argv:\n"
            "    sys.exit(0)  # the import pass: nothing to record\n"
            "stem = Path(argv[argv.index('--write-movie') + 1])\n"
            "out = None\n"
            "for arg in argv:\n"
            "    if arg.startswith('--gameright-shot-out='):\n"
            "        out = Path(arg.split('=', 1)[1])\n"
            "stem.parent.mkdir(parents=True, exist_ok=True)\n"
            "for i in range(5):\n"
            "    (stem.parent / ('f%08d.png' % i)).write_bytes(base64.b64decode(BLOB))\n"
            "if out:\n"
            "    out.parent.mkdir(parents=True, exist_ok=True)\n"
            "    out.write_bytes(base64.b64decode(BLOB))\n"
            + prints,
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _movie(self, root, fake, *extra):
        return self.run_cli(
            ["shot", "movie", "--name", "intro", "--root", str(root),
             "--godot", str(fake), "--out", str(root / "clip.mp4"), *extra])

    def test_failed_verdict_refusal_names_the_real_reason(self):
        # The GR-F1 case: the end mark was reached and the movie
        # recorded completely; one autoload ERROR failed the verdict.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS, errors=[self.ERROR_LINE])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 1, out)
            self.assertIn("no clip was cut: the run's verdict is FAIL", out)
            self.assertIn("1 error line(s) in the run output", out)
            self.assertIn("Failed to instantiate an autoload", out)
            self.assertIn("end mark at frame 4", out)
            self.assertIn("the recording ran to its end mark", out)
            self.assertNotIn("did not reach its end mark", out)
            self.assertIn("raw frames kept: 5 frame(s) in raw", out)
            self.assertIn("re-run with --lenient", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("raw_frames=5", out)
            self.assertFalse((root / "clip.mp4").exists())
            self.assertTrue((root / "raw" / "f00000004.png").is_file())

    PLAIN_LINE = "the engine narrates its own boot, in plain words"

    def _engine_logs(self, root):
        return sorted((root / "_logs" / "movie").glob("*-shots-engine.log"))

    def test_engine_log_kept_beside_the_run_log_on_pass(self):
        # #389: the run log's lines are an extract (the SHOT lines);
        # the engine's plain lines — the game's own narration of
        # its state, the lines a gate probe is read from in the
        # field — used to be discarded with the rest of the output.
        # The full output is now kept beside the run log, named in
        # it, on the same stamp.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS, plain=[self.PLAIN_LINE])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            engines = self._engine_logs(root)
            self.assertEqual(len(engines), 1)
            kept = engines[0].read_text(encoding="utf-8")
            self.assertIn(self.PLAIN_LINE, kept)
            self.assertIn(self.MARKS[0], kept)
            run_logs = sorted((root / "_logs" / "movie").glob("*-shots.txt"))
            self.assertEqual(len(run_logs), 1)
            self.assertEqual(run_logs[0].stem.replace("-shots", ""),
                             engines[0].name.replace("-shots-engine.log", ""))
            self.assertIn(f"engine log: {engines[0].name}",
                          run_logs[0].read_text(encoding="utf-8"))

    def test_engine_log_kept_on_a_refused_run_too(self):
        # The refused run is the one whose engine output is needed
        # most: the failure's own story lives in the lines the
        # extract drops.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS,
                                    errors=[self.ERROR_LINE], plain=[self.PLAIN_LINE])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 1, out)
            engines = self._engine_logs(root)
            self.assertEqual(len(engines), 1)
            kept = engines[0].read_text(encoding="utf-8")
            self.assertIn(self.PLAIN_LINE, kept)
            self.assertIn(self.ERROR_LINE, kept)

    def test_lenient_cuts_over_a_failed_verdict_labelled(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS, errors=[self.ERROR_LINE])
            code, out = self._movie(root, fake, "--lenient")
            # The clip is cut, but the verdict stands: exit and
            # RESULT stay FAIL, carrying the failures it cut over.
            self.assertEqual(code, 1, out)
            self.assertTrue((root / "clip.mp4").is_file())
            self.assertIn("--lenient: cutting the clip anyway, over the failed verdict", out)
            self.assertIn("1 error line(s) in the run output", out)
            self.assertIn("frames 0..4 (5)", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("lenient=1", out)
            self.assertIn("errors=1", out)
            self.assertIn("frames=5", out)
            self.assertNotIn("RESULT PASS", out)

    def test_missing_end_mark_refuses_with_and_without_lenient(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS[:1])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 1, out)
            self.assertIn("no clip was cut: the run passed its verdict", out)
            self.assertIn("the end mark was never printed", out)
            self.assertFalse((root / "clip.mp4").exists())
            code, out = self._movie(root, fake, "--lenient")
            self.assertEqual(code, 1, out)
            self.assertNotIn("cutting the clip anyway", out)
            self.assertIn("the end mark was never printed", out)
            self.assertFalse((root / "clip.mp4").exists())

    def test_failed_verdict_without_end_mark_refuses_under_lenient(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS[:1],
                                    errors=[self.ERROR_LINE])
            code, out = self._movie(root, fake, "--lenient")
            self.assertEqual(code, 1, out)
            self.assertIn("no clip was cut: the run's verdict is FAIL", out)
            self.assertNotIn("cutting the clip anyway", out)
            self.assertNotIn("re-run with --lenient", out)
            self.assertFalse((root / "clip.mp4").exists())

    def test_clean_run_cuts_as_before(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS)
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("frames 0..4 (5)", out)
            self.assertTrue((root / "clip.mp4").is_file())
            self.assertFalse((root / "raw").exists())  # cut consumes the frames

    def test_verdict_reasons_and_marks_line_units(self):
        outcome = protocol.RunOutcome(
            lines=[], status="FAIL",
            output="SHOT: hi\nERROR: Failed to load res://x.gd\n",
            fields={"errors": 1, "band": "good", "rc": 0})
        reasons = record._movie_verdict_reasons(outcome)
        self.assertEqual(len(reasons), 1)
        self.assertIn("1 error line(s) in the run output", reasons[0])
        self.assertIn("Failed to load", reasons[0])
        outcome = protocol.RunOutcome(
            lines=[], status="FAIL", output="",
            fields={"errors": 0, "band": "fail", "rc": 3})
        reasons = record._movie_verdict_reasons(outcome)
        self.assertTrue(any("closing still" in r for r in reasons))
        self.assertTrue(any("exited with code 3" in r for r in reasons))
        outcome = protocol.RunOutcome(
            lines=[], status="PASS", output="",
            fields={"errors": 0, "band": "good", "rc": 0})
        self.assertEqual(record._movie_verdict_reasons(outcome), [])
        self.assertIn("ran to its end mark",
                      record._movie_marks_line({"start": 0, "end": 99}))
        self.assertIn("end mark was never printed",
                      record._movie_marks_line({"start": 3}))
        self.assertIn("neither the start nor the end mark",
                      record._movie_marks_line({}))


class FullmapTests(unittest.TestCase):
    def _sweep(self, td: str) -> Path:
        tiles = Path(td) / "tiles"
        (tiles / "tiles").mkdir(parents=True)

        def canvas_px(x, y):
            return (x * 8 % 256, y * 8 % 256, 128, 255)

        def tile_image(ox):
            px = bytearray()
            for y in range(16):
                for x in range(16):
                    px += bytes(canvas_px(ox + x, y))
            return pngimg.Image(16, 16, bytes(px))

        write_png(tiles / "tiles" / "t0.png", tile_image(0))
        write_png(tiles / "tiles" / "t1.png", tile_image(12))
        meta = {
            "ppu": 1, "sinp": 1, "tile_w": 16, "tile_h": 16,
            "crop_x": 4, "crop_y": 0, "w": 28, "h": 16, "x0": 0, "z0": 0,
            "cols": 2, "rows": 1,
            "tiles": [
                {"px": 0, "pz": 0, "ux": 0, "uy": 0, "r": 0, "c": 0, "file": "t0.png"},
                {"px": 12, "pz": 0, "ux": 0, "uy": 0, "r": 0, "c": 1, "file": "t1.png"},
            ],
        }
        (tiles / "sweep.json").write_text(json.dumps(meta), encoding="utf-8")
        return tiles

    def test_stitch(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            out = Path(td) / "map.png"
            facts = record.stitch_full_map(tiles, out, 8192, keep=True)
            self.assertEqual(facts["out"], (28, 16))
            self.assertEqual(facts["tiles"], 2)
            self.assertEqual(facts["seam_bad_px"], 0)
            self.assertEqual(facts["seam_mean_diff"], 0)
            image = pngimg.read(out)
            self.assertEqual(image.pixel(20, 4), (160, 32, 128, 255))

    def test_stitch_reduces(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            out = Path(td) / "map.png"
            facts = record.stitch_full_map(tiles, out, 10, keep=True)
            self.assertEqual(facts["reduce"], 4)
            self.assertEqual(facts["out"], (7, 4))

    def test_stitch_without_sweep_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                record.stitch_full_map(Path(td), Path(td) / "m.png", 8192, keep=True)

    def test_stitch_missing_key_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            meta = json.loads((tiles / "sweep.json").read_text(encoding="utf-8"))
            del meta["sinp"]
            (tiles / "sweep.json").write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                record.stitch_full_map(tiles, Path(td) / "m.png", 8192, keep=True)
            self.assertIn("'sinp'", str(cm.exception))
            self.assertIn("stale or partial", str(cm.exception))

    def test_stitch_nonobject_sweep_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = Path(td) / "tiles"
            tiles.mkdir(parents=True)
            (tiles / "sweep.json").write_text("[1, 2]", encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                record.stitch_full_map(tiles, Path(td) / "m.png", 8192, keep=True)
            self.assertIn("not a JSON object", str(cm.exception))

    def test_stitch_tile_missing_key_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            meta = json.loads((tiles / "sweep.json").read_text(encoding="utf-8"))
            del meta["tiles"][0]["px"]
            (tiles / "sweep.json").write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                record.stitch_full_map(tiles, Path(td) / "m.png", 8192, keep=True)
            self.assertIn("tile entry", str(cm.exception))


FAKE_REVIEWER = """#!/usr/bin/env python3
from pathlib import Path
Path("report.md").write_text("Looks right.\\n\\nVERDICT: PASS\\n")
"""

FAKE_REVIEWER_DIR = """#!/usr/bin/env python3
import sys
from pathlib import Path
(Path(sys.argv[1]) / "report.md").write_text("Looks right.\\n\\nVERDICT: PASS\\n")
"""


class ReviewTests(unittest.TestCase):
    def test_turn_budget(self):
        self.assertEqual(images.review_turn_budget(1, 0), 8)
        self.assertEqual(images.review_turn_budget(4, 0), 10)
        self.assertEqual(images.review_turn_budget(4, 2), 14)
        self.assertEqual(images.review_turn_budget(30, 0), 16)
        self.assertEqual(images.review_turn_budget(1, 0, requested=12), 12)

    def test_job_text_contract(self):
        text = images.review_job_text("Is it red?", "", ["01-a.png"], "somewhere")
        self.assertIn("VERDICT: PASS", text)
        self.assertIn("report.md", text)
        self.assertIn("Is it red?", text)

    def test_run_review_with_fake_reviewer(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            script = Path(td) / "reviewer.py"
            script.write_text(FAKE_REVIEWER, encoding="utf-8")
            found = images.run_review(
                [png], Path(td) / "stage", f"{sys.executable} {script}", [],
                "Is it red?", "", 60)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["verdict"], "PASS")

    def test_run_review_splits_the_reviewer_by_the_windows_grammar(self):
        # Issue #946: the reviewer command is split with the
        # platform's grammar — under the Windows grammar a
        # quoted backslash path arrives as one argument with
        # its backslashes intact (the POSIX split eats them).
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            script = Path(td) / "reviewer.py"
            script.write_text(
                "import sys\n"
                "from pathlib import Path\n"
                "Path('argv.txt').write_text(repr(sys.argv[1:]), "
                "encoding='utf-8')\n"
                "Path('report.md').write_text("
                "'Looks right.\\n\\nVERDICT: PASS\\n')\n",
                encoding="utf-8")
            stage = Path(td) / "stage"
            with mock.patch.object(
                    platformfact, "detect_platform", lambda: "windows"):
                found = images.run_review(
                    [png], stage,
                    f'{sys.executable} {script} "C:\\reviews\\final check.py"',
                    [], "Is it red?", "", 60)
            self.assertEqual(found.status, "PASS")
            argv = (stage / "argv.txt").read_text(encoding="utf-8")
            self.assertEqual(
                argv, repr(["C:\\reviews\\final check.py", str(stage.resolve())]))

    def test_run_review_without_reviewer_fails_in_words(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            found = images.run_review([png], Path(td) / "stage", "", [], "Q?", "", 60)
            self.assertEqual(found.status, "FAIL")
            self.assertTrue(any("No reviewer" in ln for ln in found.lines))

    def test_run_review_failed_reviewer(self):
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            found = images.run_review(
                [png], Path(td) / "stage", f"{sys.executable} -c \"import sys; sys.exit(3)\"",
                [], "Q?", "", 60)
            self.assertEqual(found.status, "FAIL")

    def test_run_review_relative_out_dir_is_not_doubled(self):
        # The reviewer subprocess runs with cwd=out_dir and is handed
        # out_dir as its {dir} argument: a relative out_dir was
        # applied twice (relstage/relstage), so a reviewer that wrote
        # its report into {dir} "left no report.md" and the review
        # failed. The staged folder is resolved before either use.
        with tempfile.TemporaryDirectory() as td:
            png = write_png(Path(td) / "a.png", solid(8, 8))
            script = Path(td) / "reviewer.py"
            script.write_text(FAKE_REVIEWER_DIR, encoding="utf-8")
            cwd = os.getcwd()
            os.chdir(td)
            try:
                found = images.run_review(
                    [png], Path("relstage"),
                    f"{sys.executable} {script} {{dir}}",
                    [], "Is it red?", "", 60)
            finally:
                os.chdir(cwd)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["verdict"], "PASS")
            self.assertTrue((Path(td) / "relstage" / "report.md").is_file())
            self.assertFalse((Path(td) / "relstage" / "relstage").exists())


class ShowTests(unittest.TestCase):
    def test_split_item(self):
        self.assertEqual(images.show_split_item("a/b.png"), ("a/b.png", ""))
        self.assertEqual(images.show_split_item("a/b.png=The gate"), ("a/b.png", "The gate"))
        self.assertEqual(images.show_split_item("weird=name"), ("weird=name", ""))

    def test_sanitize(self):
        self.assertEqual(images.show_sanitize("My Ask!"), "My-Ask")
        self.assertEqual(images.show_sanitize("..."), "sheet")

    def test_parse_groups_flow_grouping(self):
        groups = images.show_parse_groups(
            ["_logs/shot-flow/gate/01-a.png", "_logs/shot-flow/gate/02-b.png",
             "other/c.png"], [])
        names = [n for n, _m in groups]
        self.assertEqual(names, ["gate", "other"])
        self.assertEqual(len(groups[0][1]), 2)

    def test_build_show_stages_sheets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            a = write_png(root / "pics" / "a.png", solid(10, 10))
            b = write_png(root / "pics" / "b.png", solid(10, 10, (0, 200, 0, 255)))
            groups = images.show_parse_groups([str(a), str(b)], [])
            found = images.build_show(root, groups, "ask", open_first=False)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["sheets"], 1)
            folder = root / "_logs" / "prove-view" / "ask"
            self.assertEqual(len(list(folder.glob("*.png"))), 1)

    def test_build_show_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            groups = images.show_parse_groups([str(Path(td) / "nope.png")], [])
            found = images.build_show(Path(td), groups, "ask", open_first=False)
            self.assertEqual(found.status, "FAIL")


class TutorialTests(unittest.TestCase):
    def _root(self, td: str) -> Path:
        root = Path(td)
        flow = root / "tools" / "data" / "shot-flows" / "intro.json"
        flow.parent.mkdir(parents=True)
        flow.write_text(json.dumps({"steps": [
            {"op": "repeat", "steps": [{"op": "shot", "name": "gate"}]},
        ]}), encoding="utf-8")
        return root

    def test_problems_clean_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            data = {"dest": "assets/ui/tutorial",
                    "topics": {"gate": {"flow": "intro", "shot": "gate"}}}
            self.assertEqual(record.tutorial_problems(root, data), [])

    def test_problems_flag_bad_topics(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            data = {"dest": "assets/ui/tutorial", "topics": {
                "Gate": {"flow": "intro", "shot": "gate"},
                "lost": {"flow": "intro", "shot": "nope"},
                "gone": {"flow": "nope", "shot": "gate"},
            }}
            problems = record.tutorial_problems(root, data)
            self.assertEqual(len(problems), 3)

    def test_problems_flag_bad_flow_header(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            flow = root / "tools" / "data" / "shot-flows" / "intro.json"
            flow.parent.mkdir(parents=True)
            flow.write_text(json.dumps({"seed": "first", "steps": [
                {"op": "shot", "name": "gate"}]}), encoding="utf-8")
            data = {"dest": "assets/ui/tutorial",
                    "topics": {"gate": {"flow": "intro", "shot": "gate"}}}
            problems = record.tutorial_problems(root, data)
            self.assertEqual(len(problems), 1)
            self.assertIn('"seed"', problems[0])
            self.assertIn("not a whole number", problems[0])

    def test_run_refuses_a_bad_header_at_the_run_load(self):
        # tutorial_problems validated the flow file IT read; the
        # run loop coerces the header from its own load, so a
        # header that is bad in THAT load refuses in plain words
        # instead of dying inside _cfg_from_flow's bare int()
        # (the GR-04 sweep's _cfg_from_flow finding). The flaky
        # load below stands in for the file the run loop reads.
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            manifest = root / "tools" / "data" / "tutorial_shots.json"
            manifest.write_text(json.dumps(
                {"dest": "assets/ui/tutorial",
                 "topics": {"gate": {"flow": "intro", "shot": "gate"}}}),
                encoding="utf-8")
            fake = root / "fake-godot.py"
            fake.write_text("#!/usr/bin/env python3\nimport sys\nsys.exit(0)\n",
                            encoding="utf-8")
            fake.chmod(0o755)
            real_load = record.load_flow
            loads = []

            def flaky_load(path):
                loads.append(path)
                if len(loads) > 1:
                    return {"seed": "first",
                            "steps": [{"op": "shot", "name": "gate"}]}
                return real_load(path)

            stream = io.StringIO()
            with mock.patch("gameright.godot_shot.record.tutorial.load_flow", side_effect=flaky_load):
                code = cli.main(
                    ["shot", "tutorial", "--root", td, "--run",
                     "--godot", str(fake)], stream=stream)
            out = stream.getvalue()
            self.assertEqual(code, 1, out)
            self.assertIn("flow intro header", out)
            self.assertIn("\"seed\" is 'first', not a whole number", out)


class GapsPublishChangedTests(unittest.TestCase):
    def _root(self, td: str, publish=None) -> Path:
        root = Path(td)
        flows = root / "tools" / "data" / "shot-flows"
        flows.mkdir(parents=True)
        (flows / "states.json").write_text(json.dumps({"sources": []}), encoding="utf-8")
        flow = {"steps": [{"op": "shot", "name": "a"}, {"op": "assert", "target": "x"}]}
        if publish:
            flow["publish"] = publish
        (flows / "pub.json").write_text(json.dumps(flow), encoding="utf-8")
        return root

    def test_publish_manifest_missing_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, {"dir": "docs/shots", "prefix": ""})
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "FAIL")
            self.assertTrue(any("publish manifest" in ln for ln in found.lines))

    def test_publish_manifest_sha_checked(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, {"dir": "docs/shots", "prefix": ""})
            shots_dir = root / "docs" / "shots"
            shots_dir.mkdir(parents=True)
            frame = shots_dir / "a.png"
            write_png(frame, solid(4, 4))
            digest = hashlib.sha256(frame.read_bytes()).hexdigest()
            (shots_dir / "shots.json").write_text(json.dumps(
                {"frames": [{"file": "a.png", "sha256": digest}]}), encoding="utf-8")
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.fields["problems"], 0)
            write_png(frame, solid(4, 4, (1, 2, 3, 255)))
            found = shot_flows.build_gaps(root)
            self.assertTrue(any("sha mismatch" in ln for ln in found.lines))

    def test_publish_under_assets_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, {"dir": "assets/shots", "prefix": ""})
            found = shot_flows.build_gaps(root)
            self.assertTrue(any("under assets/" in ln for ln in found.lines))

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_changed_flags_new_uncovered_state(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            flows = root / "tools" / "data" / "shot-flows"
            flows.mkdir(parents=True)
            (flows / "states.json").write_text(json.dumps({"sources": [
                {"glob": "scripts/*.gd", "regex": "ui_mode\\(\"(\\w+)\"\\)", "prefix": "ui:"},
            ]}), encoding="utf-8")
            (flows / "camp.json").write_text(json.dumps({
                "covers": ["ui:camp"],
                "steps": [{"op": "shot", "name": "a"}, {"op": "assert", "target": "x"}],
            }), encoding="utf-8")
            src = root / "scripts"
            src.mkdir()
            ui = src / "ui.gd"
            ui.write_text('ui_mode("camp")\n', encoding="utf-8")
            env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                       GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
            subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, env=env)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "one"], check=True, env=env)
            ui.write_text('ui_mode("camp")\nui_mode("pause")\n', encoding="utf-8")
            found = shot_flows.build_gaps(root, changed="HEAD")
            self.assertEqual(found.fields["new_gaps"], 1)
            self.assertEqual(found.status, "FAIL")
            soft = shot_flows.build_gaps(root, changed="HEAD", advisory=True)
            self.assertEqual(soft.status, "INFO")
            bogus = shot_flows.build_gaps(root, changed="no-such-ref")
            self.assertTrue(any("not a readable git ref" in ln for ln in bogus.lines))


class GapsMalformedInputTests(unittest.TestCase):
    """states.json and flow files that cannot be read, or whose
    "sources" is the wrong shape, refuse in plain words instead of
    escaping as a traceback. Round-13 audit F12: the states file
    itself being unreadable is FAIL found=1 unreadable=1 (it used to
    claim found=0, as if absent); unreadable FLOW files stay
    per-file problems inside a survey that still runs."""

    def _root(self, td: str, states: bytes) -> Path:
        root = Path(td)
        flows = root / "tools" / "data" / "shot-flows"
        flows.mkdir(parents=True)
        (flows / "states.json").write_bytes(states)
        return root

    def test_non_utf8_states_refuses_plainly(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, b'\xff\xfe{"sources": []}')
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 1)
            self.assertEqual(found.fields["unreadable"], 1)
            self.assertTrue(any("not readable JSON" in ln for ln in found.lines))

    def test_non_utf8_flow_is_a_problem_not_a_crash(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, json.dumps({"sources": []}).encode())
            (root / "tools" / "data" / "shot-flows" / "camp.json").write_bytes(
                b'\xff\xfe{"steps": []}')
            found = shot_flows.build_gaps(root)
            self.assertTrue(any("camp: unreadable JSON" in ln for ln in found.lines))
            survey = shot_flows.build_flows(root)
            self.assertTrue(any("(unreadable JSON)" in ln for ln in survey.lines))

    def test_non_list_covers_is_flagged_not_counted(self):
        for covers in (5, "ab"):
            with tempfile.TemporaryDirectory() as td:
                root = self._root(td, json.dumps({"sources": []}).encode())
                (root / "tools" / "data" / "shot-flows" / "camp.json").write_text(
                    json.dumps({"steps": [], "covers": covers}), encoding="utf-8")
                survey = shot_flows.build_flows(root)
                self.assertEqual(survey.status, "INFO", covers)
                self.assertEqual(survey.fields["unreadable"], 1, covers)
                self.assertTrue(
                    any('camp: ("covers" is not a list)' in ln
                        for ln in survey.lines), (covers, survey.lines))
                found = shot_flows.build_gaps(root)
                self.assertTrue(
                    any('camp: "covers" is not a list' in ln
                        for ln in found.lines), (covers, found.lines))

    def test_sources_wrong_shapes_refuse_plainly(self):
        for bad in ("abc", {"a": 1}, [5], ["x"]):
            with tempfile.TemporaryDirectory() as td:
                root = self._root(td, json.dumps({"sources": bad}).encode())
                found = shot_flows.build_gaps(root)
                # Round-13 audit F12: present-but-bad state is
                # found=1 unreadable=1 FAIL, not found=0.
                self.assertEqual(found.status, "FAIL", bad)
                self.assertEqual(found.fields["found"], 1, bad)
                self.assertEqual(found.fields["unreadable"], 1, bad)
                self.assertTrue(
                    any('"sources"' in ln and "list of objects" in ln
                        for ln in found.lines), (bad, found.lines))

    def test_missing_sources_key_refuses_plainly(self):
        # Round-19 audit F3: a states file with no "sources" key
        # at all — coverage data under a misspelled or renamed
        # key — read as the sanctioned empty list and PASSed
        # having examined nothing. Missing key is a problem;
        # only a present, empty list is the empty case.
        for states in (b"{}", b'{"states": []}'):
            with tempfile.TemporaryDirectory() as td:
                root = self._root(td, states)
                found = shot_flows.build_gaps(root)
                self.assertEqual(found.status, "FAIL", states)
                self.assertEqual(found.fields["found"], 1, states)
                self.assertEqual(found.fields["problems"], 1, states)
                self.assertTrue(
                    any('has no "sources"' in ln for ln in found.lines),
                    (states, found.lines))

    def test_empty_sources_list_still_passes(self):
        # Control: the sanctioned empty case is untouched.
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, b'{"sources": []}')
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["states"], 0)

    def test_folder_at_states_path_is_unreadable_not_absent(self):
        # Round-19 audit F3 (companion): a directory at the
        # states.json path was reported with the absent message —
        # factually wrong about a path that exists.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            flows = root / "tools" / "data" / "shot-flows"
            flows.mkdir(parents=True)
            (flows / "states.json").mkdir()
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 1)
            self.assertEqual(found.fields["unreadable"], 1)
            self.assertTrue(
                any("is a folder" in ln for ln in found.lines), found.lines)
            self.assertFalse(
                any("No tools/data" in ln for ln in found.lines), found.lines)

    def test_sources_well_formed_still_scans(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, json.dumps({"sources": [
                {"glob": "scripts/*.gd", "regex": "ui_mode\\(\"(\\w+)\"\\)",
                 "prefix": "ui:"}]}).encode())
            src = root / "scripts"
            src.mkdir()
            (src / "ui.gd").write_text('ui_mode("camp")\n', encoding="utf-8")
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.fields["states"], 1)
            self.assertEqual(found.fields["gaps"], 1)


class FlowHeaderTests(unittest.TestCase):
    def test_int_helper(self):
        self.assertEqual(parse._int("720", 0), (720, ""))
        self.assertEqual(parse._int(7.9, 0), (7, ""))
        self.assertEqual(parse._int("", 5), (5, ""))
        self.assertEqual(parse._int(None, 5), (5, ""))
        for bad in ("720p", "first", [2], {"a": 1}, True):
            _value, err = parse._int(bad, 0)
            self.assertIn("not a whole number", err, bad)

    def test_header_error_accepts_numbers_and_numeric_strings(self):
        self.assertEqual(shot_flows.flow_header_error({}), "")
        self.assertEqual(shot_flows.flow_header_error(
            {"seed": 7, "width": "720", "floor": 2.0}), "")

    def test_header_error_names_the_bad_key(self):
        for data, needle in (
            ({"width": "720p"}, "\"width\" is '720p'"),
            ({"seed": "first"}, "\"seed\" is 'first'"),
            ({"floor": [2]}, "\"floor\" is [2]"),
            ({"settle_ms": None}, "\"settle_ms\" is None"),
            ({"fixed_fps": True}, "\"fixed_fps\" is True"),
            ({"height": {"a": 1}}, "\"height\" is {'a': 1}"),
        ):
            err = shot_flows.flow_header_error(data)
            self.assertIn(needle, err, data)
            self.assertIn("not a whole number", err, data)

    def test_cfg_from_flow_coerces_numeric_strings(self):
        cfg = shot_flows._cfg_from_flow(
            {"width": "720", "seed": "42", "scene": "hub"})
        self.assertEqual((cfg.width, cfg.seed, cfg.scene), (720, 42, "hub"))

    def test_steps_error_accepts_runnable_flows(self):
        self.assertEqual(shot_flows.flow_steps_error(
            {"steps": [{"op": "shot", "name": "s1"}]}), "")
        self.assertEqual(shot_flows.flow_steps_error(
            {"steps": [{"op": "group",
                        "steps": [{"op": "shot", "name": "s1"}]}]}), "")

    def test_steps_error_names_the_bad_shape(self):
        for data, needle in (
            ({}, '"steps" is missing'),
            ({"steps": "notalist"}, "\"steps\" is 'notalist', not a list of steps"),
            ({"steps": []}, '"steps" is an empty list'),
            ({"steps": [42]}, "step 0 is 42, not a step object"),
            ({"steps": [{"op": "group", "steps": "x"}]},
             "step 0's \"steps\" is 'x', not a list of steps"),
        ):
            err = shot_flows.flow_steps_error(data)
            self.assertIn(needle, err, data)


class OpCountsTests(unittest.TestCase):
    """_op_counts: the surveys' one-walk counter must agree with
    the per-op _count_ops walks it replaces (three walks per flow
    in build_flows/build_gaps), nesting included."""

    STEPS = [
        {"op": "shot", "name": "a"},
        {"op": "repeat", "steps": [
            {"op": "shot", "name": "b"},
            {"op": "assert", "target": "x"},
            {"op": "group", "steps": [{"op": "assert_texts", "target": "y"}]},
        ]},
        {"op": "assert", "target": "z"},
        "not-a-step",
        {"steps": [{"op": "shot", "name": "c"}]},
    ]

    def test_counts_agree_with_count_ops(self):
        counts = shot_flows._op_counts(self.STEPS)
        for op in ("shot", "assert", "assert_texts", "repeat", "group"):
            self.assertEqual(
                counts.get(op, 0), shot_flows._count_ops(self.STEPS, op), op)
        self.assertEqual(counts.get("shot", 0), 3)

    def test_non_list_steps_count_nothing(self):
        self.assertEqual(shot_flows._op_counts("nope"), {})
        self.assertEqual(shot_flows._op_counts(None), {})


class GlobReTests(unittest.TestCase):
    """_glob_re: the states-glob translator. "*", "?" and "**/"
    keep their path meaning; "[...]" classes and "{a,b}"
    alternation — silently literal before the GR-04 fix, so a
    source using them examined no files — now translate."""

    def assertMatch(self, pat, name):
        self.assertIsNotNone(shot_flows._glob_re(pat).match(name), (pat, name))

    def assertNoMatch(self, pat, name):
        self.assertIsNone(shot_flows._glob_re(pat).match(name), (pat, name))

    def test_star_and_question_stay_in_segment(self):
        self.assertMatch("scripts/*.gd", "scripts/ui.gd")
        self.assertNoMatch("scripts/*.gd", "scripts/sub/ui.gd")
        self.assertMatch("scripts/?.gd", "scripts/a.gd")
        self.assertNoMatch("scripts/?.gd", "scripts/ab.gd")

    def test_double_star_spans_directories(self):
        self.assertMatch("**/*.gd", "ui.gd")
        self.assertMatch("**/*.gd", "scripts/sub/ui.gd")
        self.assertMatch("scripts/**/ui.gd", "scripts/ui.gd")
        self.assertMatch("scripts/**/ui.gd", "scripts/a/b/ui.gd")

    def test_character_classes(self):
        self.assertMatch("src/[a-c]*.gd", "src/boss.gd")
        self.assertNoMatch("src/[a-c]*.gd", "src/dog.gd")
        self.assertMatch("src/[!a]*.gd", "src/boss.gd")
        self.assertNoMatch("src/[!a]*.gd", "src/ape.gd")
        self.assertMatch("src/[]a]*.gd", "src/].gd")
        self.assertMatch("src/[]a]*.gd", "src/ape.gd")
        self.assertNoMatch("src/[]a]*.gd", "src/boss.gd")

    def test_unterminated_class_is_literal(self):
        self.assertMatch("src/[abc", "src/[abc")
        self.assertNoMatch("src/[abc", "src/a")

    def test_brace_alternation(self):
        self.assertMatch("*.{gd,tscn}", "ui.gd")
        self.assertMatch("*.{gd,tscn}", "ui.tscn")
        self.assertNoMatch("*.{gd,tscn}", "ui.txt")
        self.assertMatch("{ui,menus}/*.gd", "menus/main.gd")
        self.assertMatch("src/{a[0-9],b}*.gd", "src/a3x.gd")
        self.assertMatch("src/{a[0-9],b}*.gd", "src/bx.gd")
        self.assertNoMatch("src/{a[0-9],b}*.gd", "src/ax.gd")

    def test_unterminated_brace_is_literal(self):
        self.assertMatch("src/{abc", "src/{abc")
        self.assertNoMatch("src/{abc", "src/abc")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class FindStatesAtRefTests(unittest.TestCase):
    """find_states_at_ref reads the object store in bulk: one
    ls-tree + one cat-file --batch for the whole read, however
    many files the sources match — it used to spawn a git show
    per matched file per source (the GR-04 flows cluster)."""

    CFG = {"sources": [
        {"glob": "scripts/*.gd", "regex": "ui_mode\\(\"(\\w+)\"\\)", "prefix": "ui:"},
        {"glob": "scripts/*.gd", "regex": "hud_mode\\(\"(\\w+)\"\\)", "prefix": "hud:"},
    ]}

    def _repo(self, td) -> Path:
        root = Path(td)
        src = root / "scripts"
        src.mkdir(parents=True)
        (src / "ui.gd").write_text(
            'ui_mode("camp")\nui_mode("pause")\n', encoding="utf-8")
        (src / "hud.gd").write_text(
            'ui_mode("hud")\nhud_mode("top")\n', encoding="utf-8")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, env=env)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "one"],
                       check=True, env=env)
        return root

    def test_states_from_overlapping_sources(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._repo(td)
            states, ok = shot_flows.find_states_at_ref(root, self.CFG, "HEAD")
            self.assertTrue(ok)
            self.assertEqual(states.get("ui:camp"), "scripts/ui.gd")
            self.assertEqual(states.get("ui:pause"), "scripts/ui.gd")
            self.assertEqual(states.get("hud:top"), "scripts/hud.gd")

    def test_one_batch_for_all_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._repo(td)
            real_run = subprocess.run
            calls = []

            def counting(*a, **kw):
                calls.append(a[0])
                return real_run(*a, **kw)

            with mock.patch.object(shot_flows.subprocess, "run",
                                   side_effect=counting):
                states, ok = shot_flows.find_states_at_ref(root, self.CFG, "HEAD")
            self.assertTrue(ok)
            self.assertEqual(states.get("hud:top"), "scripts/hud.gd")
            verbs = [cmd[3] for cmd in calls]
            self.assertEqual(verbs, ["ls-tree", "cat-file"])

    def test_class_and_brace_globs_match_at_ref(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._repo(td)
            cfg = {"sources": [
                {"glob": "scripts/{ui,hud}.gd",
                 "regex": "ui_mode\\(\"(\\w+)\"\\)", "prefix": "ui:"},
                {"glob": "scripts/[h]*.gd",
                 "regex": "hud_mode\\(\"(\\w+)\"\\)", "prefix": "hud:"},
            ]}
            states, ok = shot_flows.find_states_at_ref(root, cfg, "HEAD")
            self.assertTrue(ok)
            self.assertEqual(states.get("ui:pause"), "scripts/ui.gd")
            self.assertEqual(states.get("hud:top"), "scripts/hud.gd")


class CaptureArgvTests(unittest.TestCase):
    def test_flow_header_scene_passes_through(self):
        # A flow header's scene reaches the protocol argument
        # unchanged, like a capture's: flow files are the tree's
        # own data, and the tree's driver resolves its own names.
        cfg = shot_flows._cfg_from_flow({"scene": "arena"})
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-scene=arena", argv)

    def test_flow_header_show_reaches_the_protocol(self):
        # A flow header's "show" rides _cfg_from_flow into the
        # protocol argument (#231), like hud does; no header
        # value keeps the hidden default.
        cfg = shot_flows._cfg_from_flow({"show": 1})
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-show=1", argv)
        cfg = shot_flows._cfg_from_flow({})
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-show=0", argv)

    def test_movie_texts_dpr_args(self):
        cfg = protocol.ShotConfig(movie="/tmp/raw/f.png", texts=True, dpr=1.5)
        argv = protocol.capture_argv(Path("/game"), "godot", Path("/tmp/o.png"), cfg)
        self.assertIn("--write-movie", argv)
        self.assertLess(argv.index("--write-movie"), argv.index("--path"))
        self.assertIn("--gameright-shot-texts=1", argv)
        self.assertIn("--gameright-shot-dpr=1.5", argv)

    def test_movie_run_carries_the_movie_flag(self):
        # #389: a movie run tells the driver it is a movie, so the
        # driver keeps the scenario scene as the tree's current
        # scene for the recording (the movie maker records the root
        # viewport; a scene reparented into a capture SubViewport
        # stops being current_scene and current_scene-keyed game
        # systems never engage). A stills run carries no flag and
        # keeps the capture mount.
        cfg = protocol.ShotConfig(movie="/tmp/raw/f.png")
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-movie=1", argv)
        cfg = protocol.ShotConfig(scene="camp")
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertNotIn("--gameright-shot-movie=1", argv)


class CliDispatch2Tests(_RunCliMixin, unittest.TestCase):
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

    def test_gaps_binary_states_file_fails_as_unreadable(self):
        # Round-13 audit F12: a binary states.json reported
        # found=0, as if absent. It is present but unreadable.
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / "tools" / "data" / "shot-flows" / "states.json"
            cfg.parent.mkdir(parents=True)
            cfg.write_bytes(b"\xff\xfe\x00\x01")
            code, out = self.run_cli(["shot", "gaps", "--root", td])
            self.assertEqual(code, 1)
            self.assertIn("is not readable JSON", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1 problems=1", out)

    def test_movie_binary_catalog_fails_as_unreadable(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_bytes(b"\xff\xfe\x00\x01")
            code, out = self.run_cli(["shot", "movie", "--root", td, "--list"])
            self.assertEqual(code, 1)
            self.assertIn("is not readable JSON", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1", out)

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

    def _textsize_project(self, td: str, cfg=None, *, cover: dict = None,
                          texts_name="01-main.texts.json",
                          rows=None) -> tuple[Path, Path]:
        # One builder for the textsize project trees (#426): pass a
        # full cfg (a dict, a raw string, or None) to write it
        # verbatim, or pass cover= to compose the standard CFG with
        # that cover map — the two shapes the tests need, one
        # implementation, one run-dir construction.
        if cover is not None:
            if cfg is not None:
                raise ValueError("pass either a full cfg or cover=, not both")
            cfg = dict(TextsizeTests.CFG, flows=["flow1"], cover=cover)
        root = Path(td) / "proj"
        data = root / "tools" / "data"
        (data / "shot-flows").mkdir(parents=True)
        (data / "text-size.json").write_text(
            cfg if isinstance(cfg, str) else json.dumps(cfg), encoding="utf-8")
        (data / "shot-flows" / "flow1.json").write_text(json.dumps(
            {"name": "flow1", "scene": "main",
             "steps": [{"op": "shot", "name": "main"}]}), encoding="utf-8")
        run_dir = Path(td) / "run" / "css" / "flow1"
        run_dir.mkdir(parents=True)
        if rows is None:
            rows = [{"text": "Play", "px": 16, "path": "/root/Play"},
                    {"text": "Tiny", "px": 8, "path": "/root/Tiny"}]
        (run_dir / texts_name).write_text(json.dumps(rows), encoding="utf-8")
        (run_dir / "01-main.cover.json").write_text(json.dumps(
            {"vp": [400, 800], "rects": [[0, 0, 200, 112]]}), encoding="utf-8")
        return root, Path(td) / "run"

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
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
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
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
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

    def _assert_textsize_refused(self, td: str, cfg, *needles: str):
        # Round-17 audit F1: this helper used to pin exit 0 /
        # RESULT INFO for config and cover refusals (the rounds-13/15
        # deliberate leave); a named config that fails validation is
        # a refusal, so the verdict is FAIL + exit 1 now, like this
        # command's unreadable-config refusal.
        root, run = self._textsize_project(td, cfg)
        code, out = self.run_cli(
            ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out)
        for needle in needles:
            self.assertIn(needle, out)
        self.assertIn("RESULT FAIL found=0", out)

    def test_textsize_missing_viewports_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
            del cfg["viewports"]
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                'no "viewports"', "[width, height, dpr]")

    def test_textsize_missing_min_css_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
            del cfg["min_css"]
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                'no "min_css"')

    def test_textsize_short_viewport_spec_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"],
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
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
            root, run = self._textsize_project(
                td, cfg, texts_name="1.texts.json")
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("found=1", out)

    def test_textsize_row_without_text_runs(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
            rows = [{"text": "Play", "px": 16, "path": "/root/Play"},
                    {"px": 8, "path": "/root/Tiny"}]
            root, run = self._textsize_project(td, cfg, rows=rows)
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("flow1/main", out)
            self.assertIn("found=1", out)

    def test_movie_unknown_name_refused(self):
        # Round-17 audit F1 instance 7: a --name that resolves to
        # no movie in the catalog printed "Cannot compose movie"
        # but answered RESULT INFO + exit 0, where `shot flow` on a
        # missing flow is FAIL + exit 1.
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_text(json.dumps({"movies": {}}), encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "movie", "--root", td, "--name", "ghost-movie"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Cannot compose movie: no movie 'ghost-movie'", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_movie_absent_catalog_stays_info(self):
        # Round-17 control: a tree with no movies.json at all keeps
        # the honest survey answer, INFO + exit 0 — even with a
        # --name, nothing was named against state that exists.
        with tempfile.TemporaryDirectory() as td:
            code, out = self.run_cli(
                ["shot", "movie", "--root", td, "--name", "anything"])
            self.assertEqual(code, 0)
            self.assertIn("No tools/data/movies.json under this root", out)
            self.assertIn("RESULT INFO found=0", out)

    def test_movie_list_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_text(json.dumps(MovieTests.DATA), encoding="utf-8")
            code, out = self.run_cli(["shot", "movie", "--root", td, "--list"])
            self.assertEqual(code, 0)
            self.assertIn("movie intro", out)

    def test_tutorial_check_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = TutorialTests()._root(td)
            manifest = root / "tools" / "data" / "tutorial_shots.json"
            manifest.write_text(json.dumps(
                {"dest": "assets/ui/tutorial",
                 "topics": {"gate": {"flow": "intro", "shot": "gate"}}}), encoding="utf-8")
            code, out = self.run_cli(["shot", "tutorial", "--root", td])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)

    def test_textsize_from_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "game"
            cfg_path = root / "tools" / "data" / "text-size.json"
            cfg_path.parent.mkdir(parents=True)
            cfg_path.write_text(json.dumps(TextsizeTests.CFG), encoding="utf-8")
            run = TextsizeTests()._run_dir(str(Path(td) / "work"))
            code, out = self.run_cli(
                ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
            self.assertEqual(code, 0)
            self.assertIn("flow1/main", out)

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

    def test_movie_list_nonobject_catalog_refused(self):
        # Round-13 audit F12: a present movies.json that is not a
        # JSON object is unreadable state — FAIL found=1
        # unreadable=1, not the old INFO found=0.
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_text("[1, 2]", encoding="utf-8")
            code, out = self.run_cli(["shot", "movie", "--root", td, "--list"])
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("tools/data/movies.json is not a JSON object", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1", out)

    def test_movie_list_wrong_typed_sections_refused(self):
        for payload, needle in (
            ({"movies": [1]}, '"movies" is not an object'),
            ({"movies": {}, "scenarios": [1]}, '"scenarios" is not an object'),
            ({"movies": {}, "views": "x"}, '"views" is not an object'),
            ({"movies": {}, "sets": [1]}, '"sets" is not an object'),
            ({"movies": {"a": 5}}, "\"movies\" entry 'a' is not an object"),
        ):
            with tempfile.TemporaryDirectory() as td:
                data = Path(td) / "tools" / "data" / "movies.json"
                data.parent.mkdir(parents=True)
                data.write_text(json.dumps(payload), encoding="utf-8")
                code, out = self.run_cli(["shot", "movie", "--root", td, "--list"])
                # Round-13 audit F12: bad catalog content is
                # unreadable state — FAIL, not INFO found=0.
                self.assertEqual(code, 1, payload)
                self.assertNotIn("Traceback", out)
                self.assertIn("Bad catalog in tools/data/movies.json", out)
                self.assertIn(needle, out)
                self.assertIn("RESULT FAIL found=1 unreadable=1", out)

    def test_flow_bad_header_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            flow = root / "tools" / "data" / "shot-flows" / "badflow.json"
            flow.parent.mkdir(parents=True)
            flow.write_text(json.dumps(
                {"name": "badflow", "width": "720p",
                 "steps": [{"op": "shot", "name": "s1"}]}), encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "flow", "badflow", "--root", td,
                 "--godot", sys.executable])
            # Round-14 audit F3: this asserted exit 0 / RESULT INFO
            # when the refusal was all that was pinned; the refusal
            # shape is now FAIL + exit 1, like every sibling shot
            # refusal, so a driver can tell "the flow never ran".
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Bad flow in badflow.json", out)
            self.assertIn("\"width\" is '720p', not a whole number", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_flow_unrunnable_steps_refused_before_launch(self):
        # Round-11 audit F4: a flow with no steps (or a steps value
        # that is not a list of step objects) launched Godot and
        # burned the whole per-flow timeout before failing. The
        # runner must refuse at load — observable here as the plain
        # refusal and no run ever starting (no _logs run folder).
        for payload, needle in (
            ({"name": "badflow", "steps": []}, '"steps" is an empty list'),
            ({"name": "badflow", "steps": "notalist"},
             "\"steps\" is 'notalist', not a list of steps"),
            ({"name": "badflow"}, '"steps" is missing'),
            ({"name": "badflow", "steps": [42]},
             "step 0 is 42, not a step object"),
        ):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / "project.godot").write_text(
                    "; fake project\n", encoding="utf-8")
                flow = root / "tools" / "data" / "shot-flows" / "badflow.json"
                flow.parent.mkdir(parents=True)
                flow.write_text(json.dumps(payload), encoding="utf-8")
                code, out = self.run_cli(
                    ["shot", "flow", "badflow", "--root", td,
                     "--godot", sys.executable])
                # Round-14 audit F3: the verdict shape is FAIL +
                # exit 1 now (was INFO + exit 0); the round-11
                # point stands — the refusal is at load and no run
                # ever starts.
                self.assertEqual(code, 1, payload)
                self.assertNotIn("Traceback", out)
                self.assertIn("Bad flow in badflow.json", out)
                self.assertIn(needle, out, payload)
                self.assertIn("RESULT FAIL found=0", out)
                self.assertFalse((root / "_logs").exists(), payload)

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

    def test_textsize_run_bad_flow_header_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "proj"
            data = root / "tools" / "data"
            (data / "shot-flows").mkdir(parents=True)
            cfg = dict(TextsizeTests.CFG, flows=["badflow"])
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
            cfg = dict(TextsizeTests.CFG, flows=["flow1"], allow=[])
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                '"allow" is not an object')
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"],
                       allow={"flow1/main": "big"})
            self._assert_textsize_refused(
                td, cfg, '"allow" entry', "'big'", "not a number")
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"], skip=["["])
            self._assert_textsize_refused(
                td, cfg, '"skip" entry', "not a usable pattern")

    def test_textsize_bad_flows_and_gate_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=5)
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                '"flows" is not a list of names')
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"], gate=5)
            self._assert_textsize_refused(
                td, cfg, "Bad config in tools/data/text-size.json",
                '"gate" is not a list of names')

    def test_textsize_bad_cover_value_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"],
                       cover={"flow1/main": "lots"})
            self._assert_textsize_refused(
                td, cfg, "Bad cover in tools/data/text-size.json",
                "cover entry 'flow1/main' is 'lots', not a number")
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"],
                       cover=["flow1/main"])
            self._assert_textsize_refused(
                td, cfg, "Bad cover in tools/data/text-size.json",
                '"cover" is not an object')

    def test_movie_bad_entry_field_refused_on_list_and_compose(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_text(json.dumps({
                "movies": {"m1": {"scenario": "s1", "fps": "thirty"}},
                "scenarios": {"s1": {"steps": []}},
            }), encoding="utf-8")
            for argv in (["shot", "movie", "--root", td, "--list"],
                         ["shot", "movie", "--root", td, "--name", "m1",
                          "--dry-run"]):
                code, out = self.run_cli(argv)
                # Round-13 audit F12: a present-but-bad catalog is
                # unreadable state — FAIL, not INFO found=0.
                self.assertEqual(code, 1, argv)
                self.assertNotIn("Traceback", out)
                self.assertIn("Bad catalog in tools/data/movies.json", out)
                self.assertIn("\"fps\" is 'thirty', not a whole number", out)
                self.assertIn("RESULT FAIL found=1 unreadable=1", out)

    def test_movie_scenario_flow_bad_header_refused(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_text(json.dumps({
                "movies": {"m1": {"scenario": "s1"}},
                "scenarios": {"s1": {"flow": "enter", "state": "camp"}},
            }), encoding="utf-8")
            flow = Path(td) / "tools" / "data" / "shot-flows" / "enter.json"
            flow.parent.mkdir(parents=True)
            flow.write_text(json.dumps({
                "name": "enter", "seed": "first",
                "steps": [{"op": "shot", "name": "camp"}],
            }), encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "movie", "--root", td, "--name", "m1", "--dry-run"])
            # Round-17 audit F1: the verdict is FAIL + exit 1 now
            # (was INFO + exit 0); a compose refusal is a refusal,
            # like this command's bad-catalog FAIL.
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Cannot compose movie: composed flow header", out)
            self.assertIn("\"seed\" is 'first', not a whole number", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_textsize_row_with_nonstring_text_or_path_runs(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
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

    def test_textsize_unusable_cover_doc_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = dict(TextsizeTests.CFG, flows=["flow1"])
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

    def test_gaps_changed_bad_ref_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = GapsPublishChangedTests()._root(td)
            code, out = self.run_cli(
                ["shot", "gaps", "--root", str(root), "--changed", "origin/main"])
            self.assertEqual(code, 0)
            self.assertIn("RESULT", out)


class SceneDeclarationTests(_RunCliMixin, unittest.TestCase):
    """`shot capture`'s scenes are the tree's declaration in
    tools/data/scenes.json (#207): a declaring tree's vocabulary is
    enforced before any launch, an undeclaring tree accepts any
    name, passed through verbatim (#239)."""

    def _tree(self, td, scenes=None):
        root = Path(td)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        if scenes is not None:
            path = root / "tools" / "data" / "scenes.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
        return root

    def _fake_godot(self, folder):
        png = write_png(folder / "seed.png", solid(32, 32))
        blob = base64.b64encode(png.read_bytes()).decode("ascii")
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOB = {blob!r}\n"
            "out = scene = None\n"
            "for arg in sys.argv[1:]:\n"
            "    if arg.startswith('--gameright-shot-out='):\n"
            "        out = arg.split('=', 1)[1]\n"
            "    elif arg.startswith('--gameright-shot-scene='):\n"
            "        scene = arg.split('=', 1)[1]\n"
            "if out:\n"
            "    Path(out).parent.mkdir(parents=True, exist_ok=True)\n"
            "    Path(out).write_bytes(base64.b64decode(BLOB))\n"
            "    Path(out + '.scene').write_text(scene or '', encoding='utf-8')\n"
            "    print('SHOT: fake capture')\n",
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _capture(self, root, fake, *extra):
        return self.run_cli(
            ["shot", "capture", "--root", str(root),
             "--godot", str(fake), "--no-pixels", *extra])

    def test_load_scenes_shapes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            scenes, err = shot_flows.load_scenes(root)
            self.assertIsNone(scenes)
            self.assertEqual(err, "")
            path = root / "tools" / "data" / "scenes.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"scenes": [
                {"name": "arena"}, {"name": "lobby", "flag": "menu"}]}),
                encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertEqual(err, "")
            self.assertEqual(scenes, [("arena", ""), ("lobby", "menu")])
            path.write_text(json.dumps({"scenes": [
                {"name": "arena"}, {"name": "arena"}]}), encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertIsNone(scenes)
            self.assertIn("declared twice", err)
            path.write_text(json.dumps({"scenes": [{"flag": "menu"}]}),
                            encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertIsNone(scenes)
            self.assertIn('"name" is None', err)
            path.write_text(json.dumps({"scenes": []}), encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertEqual((scenes, err), ([], ""))

    def test_undeclared_scene_refuses_before_launch(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, [{"name": "arena"},
                                    {"name": "lobby", "flag": "menu"}])
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "dungeon")
            self.assertEqual(code, 1)
            self.assertIn("is not declared in tools/data/scenes.json", out)
            self.assertIn("arena, lobby", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertNotIn("Traceback", out)
            self.assertFalse((root / "_logs").exists())

    def test_declared_scene_captures_with_its_flag(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, [{"name": "arena"},
                                    {"name": "lobby", "flag": "menu"}])
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "lobby")
            self.assertEqual(code, 0, out)
            self.assertIn("# shot capture: scene=lobby", out)
            self.assertIn("RESULT PASS", out)
            sidecar = root / "_logs" / "shots" / "lobby-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "menu")

    def test_no_scene_asked_shoots_the_first_declared(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, [{"name": "arena"},
                                    {"name": "lobby", "flag": "menu"}])
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake)
            self.assertEqual(code, 0, out)
            self.assertIn("# shot capture: scene=arena", out)
            sidecar = root / "_logs" / "shots" / "arena-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "arena")

    def test_broken_scenes_file_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            path = root / "tools" / "data" / "scenes.json"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"\xff\xfe\x00\x01")
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "arena")
            self.assertEqual(code, 1)
            self.assertIn("tools/data/scenes.json is not readable JSON", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertFalse((root / "_logs").exists())

    def test_undeclaring_tree_accepts_any_name(self):
        # No scenes.json: any name is accepted and passed to the
        # driver verbatim — GameRight maps no name to another.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "hub")
            self.assertEqual(code, 0, out)
            sidecar = root / "_logs" / "shots" / "hub-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "hub")
            code, out = self._capture(root, fake, "--scene", "arena")
            self.assertEqual(code, 0, out)
            sidecar = root / "_logs" / "shots" / "arena-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "arena")


class ShowFlagTests(_RunCliMixin, unittest.TestCase):
    """`--show` reaches the game as `--gameright-shot-show=`
    (#231): capture and movie both carry it, the default stays
    hidden (0), and a movie catalog entry can declare it — the
    supported way to record through a shot host that hides the
    game in an uncontained viewport, whose root viewport the
    movie maker would otherwise record black."""

    def _tree(self, td, movies=None):
        root = Path(td)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        if movies is not None:
            path = root / "tools" / "data" / "movies.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(movies), encoding="utf-8")
        return root

    def _fake_godot(self, folder):
        # Records the show value it was launched with in
        # <root>/show-seen.txt; serves a still for --gameright-shot-out=
        # and, for a --write-movie stem, three frames plus the marks.
        png = write_png(folder / "seed.png", solid(64, 64))
        blob = base64.b64encode(png.read_bytes()).decode("ascii")
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOB = {blob!r}\n"
            "root = out = stem = None\n"
            "show = None\n"
            "args = sys.argv[1:]\n"
            "for i, arg in enumerate(args):\n"
            "    if arg == '--path':\n"
            "        root = Path(args[i + 1])\n"
            "    elif arg.startswith('--gameright-shot-out='):\n"
            "        out = arg.split('=', 1)[1]\n"
            "    elif arg.startswith('--gameright-shot-show='):\n"
            "        show = arg.split('=', 1)[1]\n"
            "    elif arg == '--write-movie':\n"
            "        stem = Path(args[i + 1])\n"
            "if show is not None and root is not None:\n"
            "    (root / 'show-seen.txt').write_text(show, encoding='utf-8')\n"
            "if out:\n"
            "    Path(out).parent.mkdir(parents=True, exist_ok=True)\n"
            "    Path(out).write_bytes(base64.b64decode(BLOB))\n"
            "    print('SHOT: fake capture')\n"
            "if stem is not None:\n"
            "    stem.parent.mkdir(parents=True, exist_ok=True)\n"
            "    for n in range(3):\n"
            "        p = stem.parent / ('f%08d.png' % n)\n"
            "        p.write_bytes(base64.b64decode(BLOB))\n"
            "    print('SHOT: mark name=start frame=0')\n"
            "    print('SHOT: mark name=end frame=2')\n",
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _seen(self, root):
        return (root / "show-seen.txt").read_text(encoding="utf-8")

    def test_capture_show_reaches_the_game(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root)
            code, out = self.run_cli(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(fake), "--no-pixels"])
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "0")
            code, out = self.run_cli(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(fake), "--no-pixels", "--show", "1"])
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "1")

    def test_capture_bad_show_refuses_before_launch(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root)
            code, out = self.run_cli(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(fake), "--no-pixels", "--show", "2"])
            self.assertEqual(code, 1)
            self.assertIn("Bad --show: 2 is not 0 or 1", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertFalse((root / "show-seen.txt").exists())

    CATALOG = {
        "scenarios": {"walk": {"scene": "dungeon", "steps": []}},
        "movies": {"clip": {"scenario": "walk", "width": 64, "height": 64,
                            "fps": 30, "timeline": []}},
    }

    def _movie(self, root, fake, *extra):
        return self.run_cli(
            ["shot", "movie", "--name", "clip", "--root", str(root),
             "--godot", str(fake), "--keep-raw", *extra])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_movie_show_default_catalog_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.CATALOG)
            fake = self._fake_godot(root)
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertEqual(self._seen(root), "0")
            code, out = self._movie(root, fake, "--show", "1")
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "1")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_movie_catalog_show_and_cli_override(self):
        catalog = json.loads(json.dumps(self.CATALOG))
        catalog["movies"]["clip"]["show"] = 1
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, catalog)
            fake = self._fake_godot(root)
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "1")
            code, out = self._movie(root, fake, "--show", "0")
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "0")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_movie_bad_show_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.CATALOG)
            fake = self._fake_godot(root)
            code, out = self._movie(root, fake, "--show", "7")
            self.assertEqual(code, 1)
            self.assertIn("Bad --show: 7 is not 0 or 1", out)
            self.assertFalse((root / "show-seen.txt").exists())


class AbsentRefPreflightTests(unittest.TestCase):
    """#232: a project.godot entry (autoload, enabled editor plugin)
    whose file is not in the tree fails every shot verdict on its
    engine ERROR lines, with no hint at the cause — the fresh-clone
    shape, where an addon is fetched by the project's own setup and
    never committed. The preflight names each missing path before
    the run; the run still proceeds."""

    PROJECT = (
        "; Engine configuration file.\n"
        "\n"
        "[autoload]\n"
        "\n"
        'App="*res://scripts/app.gd"\n'
        '_mcp_game_helper="*res://addons/godot_ai/runtime/game_helper.gd"\n'
        "\n"
        "[editor_plugins]\n"
        "\n"
        'enabled=PackedStringArray("res://addons/godot_ai/plugin.cfg")\n'
    )

    def _tree(self, td, project_text, present=()):
        root = Path(td)
        (root / "project.godot").write_text(project_text, encoding="utf-8")
        for rel in present:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("; present\n", encoding="utf-8")
        return root

    def test_present_autoload_and_plugin_stay_silent(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.PROJECT, present=(
                "scripts/app.gd",
                "addons/godot_ai/runtime/game_helper.gd",
                "addons/godot_ai/plugin.cfg",
            ))
            self.assertEqual(_absent_ref_notes(root), [])

    def test_absent_autoload_is_named_with_its_path(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.PROJECT, present=("scripts/app.gd",))
            notes = _absent_ref_notes(root)
            autoload_notes = [n for n in notes if "autoload" in n]
            self.assertEqual(len(autoload_notes), 1)
            self.assertIn("_mcp_game_helper", autoload_notes[0])
            self.assertIn("res://addons/godot_ai/runtime/game_helper.gd",
                          autoload_notes[0])
            self.assertIn("not in this tree", autoload_notes[0])
            plugin_notes = [n for n in notes if "editor plugin" in n]
            self.assertEqual(len(plugin_notes), 1)
            self.assertIn("res://addons/godot_ai/plugin.cfg", plugin_notes[0])

    def test_no_autoload_section_is_silent(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, "; fake project\n\n[application]\n")
            self.assertEqual(_absent_ref_notes(root), [])
            (root / "project.godot").unlink()
            self.assertEqual(_absent_ref_notes(root), [])

    def test_commented_out_entry_is_not_a_declaration(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td, '[autoload]\n\n;_mcp_game_helper="*res://gone.gd"\n')
            self.assertEqual(_absent_ref_notes(root), [])

    def test_capture_prints_the_note_before_the_run_and_proceeds(self):
        stream = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.PROJECT, present=(
                "scripts/app.gd", "addons/godot_ai/plugin.cfg"))
            png = write_png(root / "seed.png", solid(32, 32))
            blob = base64.b64encode(png.read_bytes()).decode("ascii")
            fake = root / "fake-godot.py"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import base64, sys\n"
                "from pathlib import Path\n"
                f"BLOB = {blob!r}\n"
                "out = None\n"
                "for arg in sys.argv[1:]:\n"
                "    if arg.startswith('--gameright-shot-out='):\n"
                "        out = arg.split('=', 1)[1]\n"
                "if out:\n"
                "    Path(out).parent.mkdir(parents=True, exist_ok=True)\n"
                "    Path(out).write_bytes(base64.b64decode(BLOB))\n"
                "    print('SHOT: fake capture')\n",
                encoding="utf-8")
            fake.chmod(0o755)
            code = cli.main(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(executable_form(fake)), "--no-pixels"], stream=stream)
            out = stream.getvalue()
            # The run proceeded and its verdict stands on its own
            # output (the fake prints no error, so it passes) — the
            # note is information, not a refusal.
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("preflight: project.godot declares autoload "
                          "_mcp_game_helper", out)
            self.assertLess(out.index("preflight:"), out.index("png:"))


if __name__ == "__main__":
    unittest.main()
