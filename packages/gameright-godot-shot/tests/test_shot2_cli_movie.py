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


class CliMovieTests(CliDispatch2Case):

    def test_movie_binary_catalog_fails_as_unreadable(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td) / "tools" / "data" / "movies.json"
            data.parent.mkdir(parents=True)
            data.write_bytes(b"\xff\xfe\x00\x01")
            code, out = self.run_cli(["shot", "movie", "--root", td, "--list"])
            self.assertEqual(code, 1)
            self.assertIn("is not readable JSON", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1", out)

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
            data.write_text(json.dumps(_test_shot2_movie.MovieTests.DATA), encoding="utf-8")
            code, out = self.run_cli(["shot", "movie", "--root", td, "--list"])
            self.assertEqual(code, 0)
            self.assertIn("movie intro", out)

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
