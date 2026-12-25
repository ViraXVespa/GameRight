from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402


class MoviesJsonRefusals(unittest.TestCase):
    """Malformed or mis-shaped user JSON refuses as ClipError naming
    the file, never a traceback out of region()/keys() (audit F5)."""

    def make_root(self, td: str, movies_text: str) -> Path:
        root = Path(td)
        data_dir = root / "tools" / "data"
        data_dir.mkdir(parents=True)
        (data_dir / "movies.json").write_text(movies_text, encoding="utf-8")
        return root

    def test_region_happy_path(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": {"intro": [0.1, 0.2, 0.3, 0.4]}}}}))
            self.assertEqual(clip.region(root, "intro"), [0.1, 0.2, 0.3, 0.4])

    def test_region_malformed_movies_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, "not json {")
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not usable", str(cm.exception))

    def test_region_movies_json_without_movies(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, '{"films": {}}')
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn('no "movies" object', str(cm.exception))

    def test_region_regions_not_an_object(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": ["intro"]}}}))
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn('"regions" is not an object', str(cm.exception))

    def test_region_value_is_an_object(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": {"intro": {"x": 1}}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not a list of numbers", str(cm.exception))

    def test_region_value_has_non_numeric_entry(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": {"intro": [0.1, "x", 0.2, 0.2]}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not a list of numbers", str(cm.exception))

    def test_keys_malformed_movies_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, "not json {")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn("is not usable", str(cm.exception))

    def test_keys_movies_json_without_movies(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, '{"films": {}}')
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn('no "movies" object', str(cm.exception))

    def test_keys_malformed_frame_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text("not json {", encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))

    def test_keys_frame_rows_missing_t_or_box(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": 0}, {"box": [1, 2, 3, 4]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn('"t" and "box"', str(cm.exception))

    def test_keys_frame_row_string_t_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": "abc", "box": [0, 0, 10, 10]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a number", str(cm.exception))

    def test_keys_frame_row_string_box_entry_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": 0, "box": [0, 0, "x", 10]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a number", str(cm.exception))

    def test_keys_frame_row_short_box_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": 0, "box": [0, 0]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a [t, x, y, w, h] row", str(cm.exception))

    def test_keys_movies_track_string_t_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"tracks": {"hero": [["abc", 0, 0, 10, 10]]}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a number", str(cm.exception))

    def test_keys_movies_track_not_a_list_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"tracks": {"hero": {"t": 0}}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a list of rows", str(cm.exception))
