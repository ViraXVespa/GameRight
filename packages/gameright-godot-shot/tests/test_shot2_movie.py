from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import base64
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from fakebin import executable_form
from unittest import mock
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from gameright.media import clip as media_clip
from shot2kit import _RunCliMixin, solid, write_png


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
