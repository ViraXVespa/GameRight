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
    def test_spec_comparison_sidecar_malformed_refused(self):
        self._assert_sidecar_refused("not json {", "not readable JSON")

    def test_spec_comparison_sidecar_missing_after_refused(self):
        self._assert_sidecar_refused(
            json.dumps({"before": "a.mp4"}), '"before" and "after"')

    def test_spec_comparison_sidecar_nonobject_refused(self):
        self._assert_sidecar_refused("[1, 2]", '"before" and "after"')

    def test_spec_comparison_sidecar_valid_runs(self):
        (self.root / "a.comparison.json").write_text(
            json.dumps({"before": "a.mp4", "after": "plain.mp4"}), encoding="utf-8")
        target = self.out("sc_ok.mp4")
        code, text = self.clip("spec", str(self._native_spec()),
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (120, 150))

    def test_spec_montage_dict_segments_with_callouts(self):
        one = _static_clip(self.root / "s1.mp4", dur=1.5)
        two = _static_clip(self.root / "s2.mp4", dur=1.5)
        spec = {"montage": [
                    {"clip": "s1.mp4", "title": "One", "callouts": [
                        {"op": "callout", "box": "40,30,60,40", "text": "LOOK",
                         "start": 0.2, "end": 1.2}]},
                    "s2.mp4"],
                "join": "cut"}
        sp = self.root / "mont.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("mont.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 3.0, delta=0.3)

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_compose_runs_do_not_share_regions(self):
        # Issue #294: compose kept a run's callout/track regions in
        # a module global (REGIONS) that spec() emptied on entry but
        # montage() never touched, so a montage's regions stayed
        # visible to any later step that read them — a caller who
        # did not know the clearing ritual got the previous run's
        # regions. Regions now live on a per-run object. First run:
        # a montage whose segment callout sits in the left (red)
        # band. Second run: a montage whose only step is a portrait
        # export with fill track and no regions of its own — it
        # must crop to the fallback centre region (the green band),
        # not to the first run's callout box.
        banded = _banded_clip(self.root / "banded.mp4")
        compose.montage(
            [{"clip": str(banded), "callouts": [
                {"op": "callout", "box": "8,60,40,40", "text": "LOOK",
                 "start": 0.2, "end": 1.2}]}],
            self.out("runs1.mp4"))
        second = self.out("runs2.mp4")
        compose.montage(
            [{"clip": str(banded), "callouts": [
                {"op": "export", "for": "portrait", "fill": "track",
                 "size": "120x150"}]}],
            second)
        centre = _frame_pixel(second, 0.5, (60, 75), self.root)
        self.assertGreater(centre[1], centre[0])   # green centre band
        self.assertGreater(centre[1], centre[2])   # not red, not blue
