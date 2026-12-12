"""Tests for ``media book`` (the panel-book composer, issue
#379 piece 2) and the book -> animatic hand-off, over the
fixture in test_panelbook.py — the composer's pages, PDF and
emitted data model, and the model feeding ``media animatic``
unchanged. Skipped without Pillow; the animatic leg also
needs ffmpeg.
"""
from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from test_panelbook import PanelBookFixture, run_cli  # noqa: E402

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


class TestBook(PanelBookFixture):
    def test_book_end_to_end(self):
        from PIL import Image

        lettered = self.root / "lettered"
        code, text = self.letter(lettered)
        self.assertEqual(code, 0, text)
        out = self.root / "book"
        code, text = self.book(lettered / "manifest.json", out)
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        # Geometry at width 640, margin 32, gutter 18: content
        # width 576; a 640x360 panel and a 1920x1080 card both
        # scale to 324 high.
        with Image.open(out / "page-01.png") as im:
            self.assertEqual(im.size, (640, 64 + 324 + 324 + 18 + 40))
            self.assertEqual(im.getpixel((30, 100)), (0, 0, 0))
        with Image.open(out / "page-02.png") as im:
            self.assertEqual(im.size, (640, 64 + 324 * 3 + 18 * 2 + 40))
        self.assertTrue((out / "book.pdf").read_bytes().startswith(b"%PDF"))
        manifest = json.loads((out / "manifest.json").read_text())
        self.assertEqual(list(manifest), ["1", "2", "3", "4", "5"])
        for pid, path in manifest.items():
            self.assertTrue(Path(path).is_file(), f"panel {pid}")
        # Composing from the RAW manifest instead: the card
        # entry materialises under the book's own cards/ folder.
        raw_out = self.root / "book-raw"
        code, text = self.book(self.manifest, raw_out)
        self.assertEqual(code, 0, text)
        raw = json.loads((raw_out / "manifest.json").read_text())
        self.assertEqual(Path(raw["4"]).parent.name, "cards")
        self.assertTrue(Path(raw["4"]).is_file())
        self.assertEqual(json.loads((out / "pages.json").read_text()),
                         {"1": 1, "2": 1, "3": 2, "4": 2, "5": 2})
        self.assertEqual(json.loads((out / "dwells.json").read_text()),
                         {k: 0.5 for k in ("1", "2", "3", "4", "5")})

    def test_book_refusals_write_nothing(self):
        cases = [
            ({"1": 1, "2": 1, "3": 2, "4": 2}, "panel 5 has no page"),
            ({"1": 1, "2": 1, "3": 2, "4": 2, "5": 2, "9": 3}, "panel 9"),
        ]
        for i, (pages, needle) in enumerate(cases):
            self.pages = self._json(f"pages-bad{i}.json", pages)
            out = self.root / f"nope{i}"
            code, text = self.book(self.manifest, out)
            self.assertEqual(code, 1, text)
            self.assertIn(needle, text)
            self.assertFalse(out.exists())


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe missing")
class TestBookToAnimatic(PanelBookFixture):
    def test_book_model_feeds_the_animatic(self):
        lettered = self.root / "lettered"
        code, text = self.letter(lettered)
        self.assertEqual(code, 0, text)
        out = self.root / "book"
        code, text = self.book(lettered / "manifest.json", out)
        self.assertEqual(code, 0, text)
        film = self.root / "film.mp4"
        code, text = run_cli(
            ["media", "animatic", str(out / "manifest.json"),
             str(out / "dwells.json"), "--pages", str(out / "pages.json"),
             "--size", "320x180", "--out", str(film),
             "--root", str(self.root)], self.logs)
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        doc = json.loads((self.root / "film.timeline.json").read_text())
        self.assertEqual([p["id"] for p in doc["panels"]],
                         ["1", "2", "3", "4", "5"])
        # Five 0.5s dwells + one 0.13s page-turn flash (the
        # timeline rounds to whole frames: 2.633 at 30 fps).
        self.assertAlmostEqual(doc["total_seconds"], 2.63, delta=0.01)
        self.assertEqual(len(doc["flashes"]), 1)

    def test_panel_loaders_agree_on_the_strict_shape(self):
        from gameright.media.animatic_plan import plan_animatic
        from gameright.media.panelbook import load_panels

        strict = self._json("strict.json",
                            {"2": "p2.png", "1": "p1.png", "3": "p3.png"})
        dwells = self._json("dwells3.json", {"1": 1.0, "2": 1.0, "3": 1.0})
        mine = [p["id"] for p in load_panels(strict)]
        plan = plan_animatic(strict, dwells, None, None, fps=30,
                             zoom_end=1.07, flash_seconds=0.13,
                             size=(320, 180))
        self.assertEqual(mine, [p["id"] for p in plan["panels"]])
        self.assertEqual(mine, ["1", "2", "3"])


if __name__ == "__main__":
    unittest.main()
