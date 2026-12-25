from __future__ import annotations
from mediakit import *  # noqa: F401,F403
from mediakit import ClipComposeCase  # noqa: E402
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import HAVE_FFMPEG, HAVE_PIL, _banded_clip, _frame_pixel, _static_clip, run_cli


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestClipComposeCommand(ClipComposeCase):
    def test_spec_caption_text_not_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": 123}]}',
            "is not usable", "\"text\" is 123, not text")

    def test_spec_caption_without_text_refused(self):
        # Round-13 audit F8, the spec half: a caption step with no
        # text rendered an uncaptioned re-encode under PASS.
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption"}]}',
            "is not usable", "captions nothing")
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "  "}]}',
            "is not usable", "captions nothing")

    def test_spec_caption_reversed_range_refused(self):
        # Round-13 audit F8, the spec half: end at or before start
        # (end 0 stays the sanctioned to-the-end).
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "hi",'
            ' "start": 0.8, "end": 0.2}]}',
            "is not usable", "can never display")

    def test_spec_lower_third_title_not_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "title": 42}]}',
            "is not usable", "\"title\" is 42, not text")

    def test_spec_lower_third_sub_not_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "title": "T", "sub": 42}]}',
            "is not usable", "\"sub\" is 42, not text")

    def test_spec_export_width_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "width": "wide"}]}',
            "is not usable", "\"width\" is 'wide', not a number")

    def test_spec_export_negative_width_refused(self):
        # Round-12 audit F2, the spec half: a negative width passed
        # load validation and produced the same nonsense-scaled
        # video as the CLI flag did.
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "width": -100}]}',
            "is not usable", "\"width\" is -100, not 0 or more")

    def test_spec_export_for_not_a_kind_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "for": "banana"}]}',
            "is not usable", "(export) \"for\" is 'banana', not one of x, gif, portrait")

    def test_spec_export_kind_not_a_kind_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "kind": "banana"}]}',
            "is not usable", "(export) \"kind\" is 'banana', not one of x, gif, portrait")

    def test_spec_export_width_numeric_string_still_runs(self):
        # The control beside the export refusals: a numeric-string
        # width is read as the number it names, and a valid kind runs.
        spec = {"in": "a.mp4", "steps": [
            {"op": "export", "for": "x", "width": "120"}]}
        sp = self.root / "expw.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("expw.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertEqual(clip.info(target)["w"], 120)
