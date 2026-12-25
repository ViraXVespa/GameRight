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
    def test_spec_montage_segment_without_clip_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"start": 0, "end": 1}]}',
            "is not usable", 'a montage segment has no "clip" key')

    def test_spec_montage_segment_title_not_text_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "title": 7}]}',
            "is not usable", '"title" is 7, not text')

    def test_spec_montage_segment_sub_not_text_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "title": "T", "sub": 42}]}',
            "is not usable", '"sub" is 42, not text')

    def test_spec_montage_segment_clip_not_a_path_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": 5}]}',
            "is not usable", '"clip" is 5, not a path')

    def test_spec_montage_segment_not_a_path_or_object_refused(self):
        self._assert_spec_refused(
            '{"montage": [5]}',
            "is not usable", "is 5, not a clip path or an object")

    def test_spec_montage_segment_trim_not_a_pair_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "trim": "soon"}]}',
            "is not usable", "\"trim\" is 'soon', not an [in, out] pair of numbers")

    def test_spec_montage_segment_trim_bad_entry_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "trim": [0, "x"]}]}',
            "is not usable", "not an [in, out] pair of numbers")

    def test_spec_montage_segment_join_unknown_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "join": "weld"}]}',
            "is not usable", "\"join\" is 'weld', not one of fade, cut, dip, whip")

    def test_spec_montage_segment_callouts_not_a_list_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "callouts": "nope"}]}',
            "is not usable", '"callouts" is not a list of objects')

    def test_spec_montage_segment_box_wrong_shape_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "box": 5}]}',
            "is not usable", '"box" is 5, not X,Y,W,H or a region name')

    def test_spec_montage_join_unknown_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "join": "weld"}',
            "is not usable", "\"join\" is 'weld', not one of fade, cut, dip, whip")

    def test_spec_montage_fade_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "fade": "lots"}',
            "is not usable", "\"fade\" is 'lots', not a number")

    def test_spec_montage_fade_zero_refused(self):
        # Round-18 audit F1: a spec fade of 0 on the default "fade"
        # seams built the same broken xfade as the CLI's --fade 0
        # and dropped every clip after the first under a PASS; the
        # load refuses it where the type is refused.
        self._assert_spec_refused(
            '{"montage": ["a.mp4", "b.mp4"], "fade": 0}',
            "is not usable", "\"fade\" is 0, not a positive number of seconds")

    def test_spec_montage_fade_negative_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4", "b.mp4"], "fade": -0.5}',
            "is not usable", "\"fade\" is -0.5, not a positive number of seconds")

    def test_spec_montage_fade_zero_cut_join_still_runs(self):
        # The control beside the refusals above: with every seam
        # styled "cut" (and no end card) the fade is never spent,
        # so fade 0 is dead config, not a broken crossfade — the
        # montage runs and both clips survive whole.
        _static_clip(self.root / "s1.mp4", dur=1.5)
        _static_clip(self.root / "s2.mp4", dur=1.5)
        spec = {"montage": ["s1.mp4", "s2.mp4"], "join": "cut", "fade": 0}
        sp = self.root / "cutfade.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("cutfade.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 3.0, delta=0.2)

    def test_spec_montage_titles_not_a_list_of_text_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "titles": "notalist"}',
            "is not usable", "\"titles\" is 'notalist', not a list of text")

    def test_spec_montage_end_card_not_a_pair_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "end_card": 5}',
            "is not usable", '"end_card" is 5, not a [title, sub] pair of text')

    def test_spec_montage_title_style_unknown_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "title_style": "big"}',
            "is not usable", "\"title_style\" is 'big', not one of chip, lower")

    def test_spec_montage_full_shape_still_runs(self):
        # The control beside the refusals above: every montage-level
        # and segment field in its proper shape runs, including a
        # numeric-string trim (read as the numbers it names).
        _static_clip(self.root / "s1.mp4", dur=1.5)
        _static_clip(self.root / "s2.mp4", dur=1.5)
        spec = {"montage": [
                    {"clip": "s1.mp4", "title": "One", "trim": ["0", "1.0"], "join": "cut"},
                    {"clip": "s2.mp4", "title": "Two"}],
                "titles": ["One", "Two"],
                "end_card": ["Done", "thanks"],
                "join": "fade", "title_style": "chip", "fade": 0.2}
        sp = self.root / "mont_full.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("mont_full.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_spec_segment_callout_without_text_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "callouts": [{"op": "callout", '
            '"box": "40,30,60,40"}]}]}',
            "is not usable", '(callout) has no "text" key')

    def test_spec_numeric_string_fields_still_run(self):
        # The acceptance is float()'s own: a numeric string is read
        # as the number it names (the load rewrites it, since
        # clip.caption compares the raw value it is handed) — the
        # control beside the refusals above.
        spec = {"in": "a.mp4", "steps": [
            {"op": "caption", "text": "hi", "start": "0.1", "end": "1.0"}]}
        sp = self.root / "strnum.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("strnum.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
