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
    def test_montage_duration_includes_fades_and_end_card(self):
        one = _static_clip(self.root / "m1.mp4", dur=1.5)
        two = _static_clip(self.root / "m2.mp4", dur=1.5)
        target = self.out("montage.mp4")
        code, text = self.clip("montage", str(one), str(two), "--labels", "First,Second",
                               "--end-card", "Thanks|bye", "--out", str(target))
        self.assertEqual(code, 0, text)
        sec = clip.info(target)["sec"]    # 1.5+1.5-0.5 join + 1.8 card - 0.5 join
        self.assertTrue(3.5 <= sec <= 4.1, sec)

    def test_ba_small_change_zooms_and_wipes(self):
        target = self.out("ba.mp4")
        code, text = self.clip("ba", str(self.ba_a), str(self.ba_b), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("layout=wipe", text)
        pick = json.loads(text.split("ba pick: ", 1)[1].splitlines()[0])
        bx, by, bw, bh = pick["box"]            # the found box covers the drawn block
        self.assertLessEqual(bx, 96)
        self.assertLessEqual(by, 66)
        self.assertGreaterEqual(bx + bw, 136)
        self.assertGreaterEqual(by + bh, 96)

    def test_ba_big_change_goes_side_by_side(self):
        target = self.out("ba_sbs.mp4")
        code, text = self.clip("ba", str(self.ba_a), str(self.ba_big), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("layout=sbs", text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (640, 240))

    def test_wipe_promo_writes_recipe_sidecar(self):
        target = self.out("promo.mp4")
        code, text = self.clip("wipe", str(self.ba_a), str(self.ba_b), "--style", "promo",
                               "--subs", "Week 8,Week 9", "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("promo:", text)
        sidecar = self.root / "promo.comparison.json"
        self.assertTrue(sidecar.is_file())
        recipe = json.loads(sidecar.read_text(encoding="utf-8"))
        self.assertEqual(recipe["labels"], ["Before", "After"])
        self.assertEqual(recipe["subs"], ["Week 8", "Week 9"])

    def test_fit_fill_box_crops_to_portrait(self):
        target = self.out("fitbox.mp4")
        code, text = self.clip("fit", str(self.a), "--fill", "box", "--box", "40,30,60,40",
                               "--size", "120x150", "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (120, 150))

    def test_spec_runs_steps_in_order(self):
        spec = {"in": "a.mp4", "steps": [
            {"op": "punch", "box": "96,66,40,30", "start": 0.5, "dur": 0.4, "hold": 1.0},
            {"op": "callout", "box": "96,66,40,30", "text": "LOOK", "start": 1.0, "end": 2.5},
            {"op": "export", "for": "x"},
        ]}
        sp = self.root / "edit.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("spec.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        rows = json.loads(text.split("spec: ", 1)[1].splitlines()[0])
        self.assertEqual([r["op"] for r in rows], ["punch", "callout", "export"])

    def test_spec_native_portrait_track_export(self):
        spec = {"in": "a.mp4", "steps": [
            {"op": "callout", "box": "96,66,40,30", "text": "LOOK", "start": 0.5, "end": 2.5},
            {"op": "export", "for": "portrait", "fill": "track", "size": "120x150"},
        ]}
        sp = self.root / "native.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("native.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (120, 150))
