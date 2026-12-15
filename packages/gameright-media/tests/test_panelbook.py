"""Tests for the panel-book package (issue #379, pieces 1–2)
over the shared model in ``gameright.media.panelbook``: this
file carries the five-panel fixture and the ``media letter``
tests; test_book.py carries the composer and the book ->
animatic hand-off over the same fixture. The book is the
issue's end-to-end shape: three drawn panels (speech balloon
with a tail, radio + caption, sfx), a text card, and one
unlettered panel. Skipped without Pillow.
"""
from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli  # noqa: E402

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
try:
    import PIL  # noqa: F401

    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

COLOURS = {"1": (200, 30, 30), "2": (30, 180, 30), "3": (30, 30, 200),
           "5": (120, 120, 120)}


def run_cli(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


@unittest.skipUnless(HAVE_PIL, "Pillow missing")
class PanelBookFixture(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        from PIL import Image

        for pid, colour in COLOURS.items():
            Image.new("RGB", (640, 360), colour).save(self.root / f"p{pid}.png")
        self.manifest = self._json("manifest.json", {
            "1": "p1.png", "2": "p2.png", "3": "p3.png",
            "4": {"card": "Later…"}, "5": "p5.png"})
        self.lettering = self._json("lettering.json", {
            "1": [{"text": "Hello there. This is a longer line that "
                            "wraps inside the balloon.",
                   "kind": "speech", "pos": [40, 30], "tail": [120, 300]}],
            "2": [{"text": "VESWION (RADIO): Next row. Pickup.",
                   "kind": "radio", "pos": [36, 30]},
                  {"text": "Meanwhile…", "kind": "caption", "pos": [36, 220]}],
            "3": [{"text": "SCREEE", "kind": "sfx", "pos": [50, 50]}]})
        self.dwells = self._json("dwells.json",
                                 {k: 0.5 for k in ("1", "2", "3", "4", "5")})
        self.pages = self._json("pages.json",
                                {"1": 1, "2": 1, "3": 2, "4": 2, "5": 2})

    def tearDown(self):
        self._td.cleanup()

    def _json(self, name: str, data) -> Path:
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def letter(self, out: Path, lettering: Path | None = None):
        return run_cli(["media", "letter", str(self.manifest),
                        str(lettering or self.lettering),
                        "--out-dir", str(out), "--root", str(self.root)],
                       self.logs)

    def book(self, manifest: Path, out: Path):
        return run_cli(["media", "book", str(manifest), str(self.pages),
                        "--dwells", str(self.dwells), "--out-dir", str(out),
                        "--page-width", "640", "--root", str(self.root)],
                       self.logs)


class TestLetter(PanelBookFixture):
    def test_letter_end_to_end(self):
        from PIL import Image

        out = self.root / "lettered"
        code, text = self.letter(out)
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        doc = json.loads((out / "manifest.json").read_text())
        self.assertEqual(list(doc), ["1", "2", "3", "4", "5"])
        for pid, name in doc.items():
            self.assertTrue((out / name).is_file(), f"panel {pid}")
        with Image.open(out / doc["1"]) as im:
            # Balloon interior white; the far corner keeps its colour.
            self.assertEqual(im.getpixel((50, 40)), (255, 255, 255))
            self.assertEqual(im.getpixel((620, 340)), COLOURS["1"])
            # The tail runs from the box's bottom edge toward
            # its [120, 300] tip: white reaches deep below the box.
            deepest = max(y for y in range(130, 300)
                          if (255, 255, 255) in
                          [im.getpixel((x, y)) for x in range(40, 584)])
            self.assertGreaterEqual(deepest, 280)
        with Image.open(out / doc["2"]) as im:
            # Radio: outer border plus the inset second border;
            # caption: a single border, no inset line.
            self.assertEqual(im.getpixel((37, 31)), (0, 0, 0))
            self.assertEqual(im.getpixel((41, 35)), (0, 0, 0))
            self.assertEqual(im.getpixel((37, 221)), (0, 0, 0))
            self.assertNotEqual(im.getpixel((41, 225)), (0, 0, 0))
        with Image.open(out / doc["4"]) as im:
            self.assertEqual(im.size, (1920, 1080))
            self.assertEqual(im.getpixel((4, 4)), (0, 0, 0))
        with Image.open(out / doc["5"]) as im:
            # Unlettered panels pass through pixel for pixel.
            self.assertEqual(im.getpixel((320, 180)), COLOURS["5"])

    def test_letter_refusals_write_nothing(self):
        cases = [
            ({"9": [{"text": "Who?", "kind": "speech"}]}, "panel 9"),
            ({"1": [{"text": "Hm.", "kind": "thought"}]}, "thought"),
            ({"3": [{"text": "BANG", "kind": "sfx", "fit": [100, 50]}]}, "sfx"),
        ]
        for i, (data, needle) in enumerate(cases):
            bad = self._json(f"bad{i}.json", data)
            out = self.root / f"nope{i}"
            code, text = self.letter(out, lettering=bad)
            self.assertEqual(code, 1, text)
            self.assertIn("RESULT FAIL", text)
            self.assertIn(needle, text)
            self.assertFalse(out.exists())

    def test_fit_shrinks_the_box_and_unfittable_refuses(self):
        from PIL import Image

        from gameright.media.clip import ClipError
        from gameright.media.lettering import letter_panel
        from gameright.media.panelbook import load_lettering
        from gameright.media.panelbook_draw import resolve_fonts

        fonts = resolve_fonts()
        fit = self._json("fit.json", {
            "1": [{"text": "A long announcement that must shrink to "
                           "fit its allotted band on the panel.",
                   "kind": "caption", "pos": [40, 30], "size": 30,
                   "fit": [220, 70]}]})
        img = letter_panel(Image.new("RGB", (640, 360), COLOURS["1"]),
                           load_lettering(fit)["1"], fonts, panel="1")
        # No white box pixel reaches past the fit box's right edge.
        region = img.crop((40 + 220, 30, 640, 100))
        self.assertNotIn((255, 255, 255), list(region.get_flattened_data()))
        nofit = self._json("nofit.json", {
            "1": [{"text": "Far too much text for a stamp-sized box.",
                   "kind": "caption", "pos": [40, 30], "fit": [40, 24]}]})
        with self.assertRaises(ClipError):
            letter_panel(Image.new("RGB", (640, 360), COLOURS["1"]),
                         load_lettering(nofit)["1"], fonts, panel="1")




if __name__ == "__main__":
    unittest.main()
