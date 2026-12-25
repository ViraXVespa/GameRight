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
from shot2kit import MovieCutGateCase  # noqa: E402


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class MovieLenientCutTests(MovieCutGateCase):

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
