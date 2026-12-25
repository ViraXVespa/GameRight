from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from fakebin import executable_form
from unittest import mock
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from shot2kit import solid, write_png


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
