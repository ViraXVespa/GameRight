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
    def test_spec_top_level_list_refused(self):
        self._assert_spec_refused("[1, 2]", "is not usable", "not a JSON object")

    def test_spec_without_in_or_montage_refused(self):
        self._assert_spec_refused('{"steps": []}', "is not usable", 'no "in" clip')

    def test_spec_in_not_a_clip_path_refused(self):
        # "in" was the one spec field that reached Path() unchecked:
        # a non-string died as a raw TypeError traceback (exit 120,
        # no RESULT line) where every sibling shape refuses plainly.
        self._assert_spec_refused('{"in": 42, "steps": []}',
                                  "is not usable", '"in" is 42, not a clip path')
        self._assert_spec_refused('{"in": ["a.mp4"], "steps": []}',
                                  "is not usable", "not a clip path")

    def test_spec_steps_not_a_list_refused(self):
        self._assert_spec_refused('{"in": "a.mp4", "steps": {}}',
                                  "is not usable", '"steps" is not a list of objects')

    def test_spec_steps_entry_not_an_object_refused(self):
        self._assert_spec_refused('{"in": "a.mp4", "steps": [5]}',
                                  "is not usable", '"steps" is not a list of objects')

    def test_spec_montage_not_a_list_refused(self):
        self._assert_spec_refused('{"montage": {}}',
                                  "is not usable", '"montage" is not a list')

    def test_spec_montage_single_segment_refused(self):
        # Round-14 audit F2, spec surface: a one-entry "montage"
        # list reached montage() and PASSed as a re-encode of the
        # one clip — the spec twin of the CLI's single-input join.
        # The two-segment montage above is the control.
        self._assert_spec_refused('{"montage": ["a.mp4"]}',
                                  "is not usable", "joins two or more")

    def test_spec_montage_empty_refused(self):
        # Zero segments died inside montage() as a raw IndexError
        # traceback with no RESULT line; the same load refusal
        # covers it (the helper asserts no traceback appears).
        self._assert_spec_refused('{"montage": []}',
                                  "is not usable", "joins two or more")

    def test_spec_invalid_json_refused(self):
        self._assert_spec_refused("not json {", "is not valid JSON")

    def test_spec_caption_start_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "hi", "start": "abc"}]}',
            "is not usable", "\"start\" is 'abc', not a number")

    def test_spec_step_end_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "hi", "end": "abc"}]}',
            "is not usable", "\"end\" is 'abc', not a number")

    def test_spec_hold_at_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "hold", "at": "abc"}]}',
            "is not usable", "\"at\" is 'abc', not a number")

    def test_spec_hold_dur_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "hold", "at": 0.5, "dur": "abc"}]}',
            "is not usable", "\"dur\" is 'abc', not a number")

    def test_spec_lower_third_sub_size_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "title": "T", "sub_size": "abc"}]}',
            "is not usable", "\"sub_size\" is 'abc', not a number")

    def test_spec_montage_hold_end_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "hold_end": "abc"}',
            "is not usable", "\"hold_end\" is 'abc', not a number")

    def test_spec_segment_sub_size_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "title": "One", "sub_size": "abc"}]}',
            "is not usable", "\"sub_size\" is 'abc', not a number")

    def test_spec_segment_callout_start_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "callouts": [{"op": "callout", '
            '"box": "40,30,60,40", "text": "LOOK", "start": "abc"}]}]}',
            "is not usable", "\"start\" is 'abc', not a number")

    def test_spec_step_without_op_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"start": 0, "end": 1}]}',
            "is not usable", 'step 0 has no "op" key')

    def test_spec_lower_third_without_title_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "start": 0, "end": 1}]}',
            "is not usable", '(lower_third) has no "title" key')

    def test_spec_ba_without_after_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "ba", "start": 0, "end": 1}]}',
            "is not usable", '(ba) has no "after" key')

    def test_spec_callout_without_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "callout", "box": "40,30,60,40"}]}',
            "is not usable", '(callout) has no "text" key')

    def test_spec_hold_without_at_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "hold", "dur": 1}]}',
            "is not usable", '(hold) has no "at" key')
