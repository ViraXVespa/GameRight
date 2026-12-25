from __future__ import annotations
from mediakit import *  # noqa: F401,F403
from mediakit import ClipCommandCase  # noqa: E402
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import HAVE_FFMPEG, HAVE_PIL, run_cli


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestClipCommand(ClipCommandCase):
    def test_caption_text_and_cues(self):
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a), "--text", "Roof: shadows",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())
        target2 = self.out("c2.mp4")
        code, text = self.clip("caption", str(self.a),
                               "--cue", "0,0.5,First", "--cue", "0.5,0,Second",
                               "--out", str(target2))
        self.assertEqual(code, 0, text)
        self.assertTrue(target2.is_file())

    def test_sbs_doubles_width(self):
        target = self.out("s.mp4")
        code, text = self.clip("sbs", str(self.a), str(self.b), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertEqual(clip.info(target)["w"], 320)

    def test_export_x_and_gif(self):
        target = self.out("x.mp4")
        code, text = self.clip("export", str(self.a), "--kind", "x", "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertLessEqual(got["w"], 1280)
        self.assertEqual(got["codec"], "h264")
        gif = self.out("g.gif")
        code, text = self.clip("export", str(self.a), "--kind", "gif", "--width", "80",
                               "--out", str(gif))
        self.assertEqual(code, 0, text)
        self.assertEqual(clip.info(gif)["w"], 80)

    def test_crop_and_fit_sizes(self):
        target = self.out("crop.mp4")
        code, text = self.clip("crop", str(self.a), "--box", "10,10,80,60",
                               "--size", "80x60", "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (80, 60))
        target2 = self.out("fit.mp4")
        code, text = self.clip("fit", str(self.a), "--size", "320x240", "--fill", "blur",
                               "--out", str(target2))
        self.assertEqual(code, 0, text)
        got = clip.info(target2)
        self.assertEqual((got["w"], got["h"]), (320, 240))

    def test_zoom_wipe_pip_produce_output(self):
        for argv, name in (
            (("zoom", str(self.a), "--box", "0,0,160,120", "--to", "40,30,80,60"), "zoom.mp4"),
            (("wipe", str(self.a), str(self.b), "--hold", "0.2", "--sweep", "0.4", "--once"), "wipe.mp4"),
            (("pip", str(self.a), str(self.b), "--scale", "0.5"), "pip.mp4"),
        ):
            target = self.out(name)
            code, text = self.clip(*argv, "--out", str(target))
            self.assertEqual(code, 0, f"{name}: {text}")
            self.assertTrue(target.is_file())

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_mark_produces_output(self):
        target = self.out("mark.mp4")
        code, text = self.clip("mark", str(self.a), "--box", "20,20,60,40",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_default_out_lands_under_root_logs(self):
        code, text = self.clip("trim", str(self.a), "--root", str(self.root),
                               "--start", "0.1", "--end", "0.6")
        self.assertEqual(code, 0, text)
        self.assertTrue((self.root / "_logs" / "clip" / "trim.mp4").is_file())

    def test_missing_input_fails_plainly(self):
        code, text = self.clip("info", str(self.root / "absent.mp4"))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("Input not found", text)

    def test_wrong_input_count_fails_plainly(self):
        code, text = self.clip("sbs", str(self.a))
        self.assertEqual(code, 1)
        self.assertIn("takes 2 input(s)", text)

    def test_crop_without_box_fails_plainly(self):
        code, text = self.clip("crop", str(self.a), "--out", str(self.out("nope.mp4")))
        self.assertEqual(code, 1)
        self.assertIn("needs --box", text)

    def test_bad_cue_fails_plainly(self):
        code, text = self.clip("caption", str(self.a), "--cue", "soon,First",
                               "--out", str(self.out("nope.mp4")))
        self.assertEqual(code, 1)
        self.assertIn("is not START,END,TEXT", text)
