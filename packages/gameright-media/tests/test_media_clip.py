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
    def test_info(self):
        code, text = self.clip("info", str(self.a))
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", text)
        self.assertIn('"w": 160', text)

    def test_trim(self):
        target = self.out("t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 0.5, delta=0.15)

    def test_trim_negative_start_refused(self):
        # Round-13 audit F11: --start -1 was silently treated as 0
        # (ffmpeg clamps a negative -ss). Negative times refuse.
        target = self.out("t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "-1", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("must be 0 or more", text)
        self.assertFalse(target.exists())

    def test_trim_reversed_range_refused(self):
        # Round-18 audit F2: a reversed range reached ffmpeg, whose
        # refusal was its own raw wording ("Error opening output
        # files: Invalid argument"); caption/zoom refuse the same
        # shape at load in plain words, and now trim does too. The
        # happy path is test_trim above; end 0 (to the end) stays
        # sanctioned.
        target = self.out("t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0.7", "--end", "0.2",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("trim ends at 0.2 but starts at 0.7", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_trim_extensionless_out_refused_plainly(self):
        # Round-19 audit F5: an --out with no extension reached
        # ffmpeg, which cannot infer a format from it, and the
        # refusal was ffmpeg's raw text. The destination now
        # refuses up front in plain words, like the folder and
        # uncreatable-parent destinations already did.
        target = self.out("t")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("has no extension", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_trim_unknown_extension_out_refused_plainly(self):
        target = self.out("t.xyz")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a format ffmpeg can write", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_extensionless_out_refused_for_other_ops(self):
        # The validation sits in build_clip, so every op that
        # takes --out gets it, not just trim.
        target = self.out("z")
        code, text = self.clip("zoom", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("has no extension", text)
        self.assertFalse(target.exists())

    def test_trim_to_another_video_extension_still_runs(self):
        # Happy-path control: a non-default but real video
        # extension is a legitimate destination.
        target = self.out("t.mkv")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertTrue(target.is_file())

    def test_info_on_a_text_file_named_png_fails(self):
        # Round-13 audit F9: ffprobe invents a 0x0 "video" stream
        # for a text file named .png, and info PASSed w=0 h=0.
        fake = self.root / "fake.png"
        fake.write_text("not an image at all\n", encoding="utf-8")
        code, text = self.clip("info", str(fake))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("no real video stream", text)

    def test_caption_without_text_or_cues_refused(self):
        # Round-13 audit F8: caption with nothing to caption PASSed
        # as an uncaptioned re-encode.
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a), "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("nothing to caption", text)
        self.assertFalse(target.exists())

    def test_caption_reversed_range_refused(self):
        # Round-13 audit F8: a cue (or single caption) whose end is
        # not after its start can never display; trim refuses the
        # same shape and now caption does too.
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a), "--text", "hi",
                               "--start", "0.8", "--end", "0.2",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())
        code, text = self.clip("caption", str(self.a),
                               "--cue", "0.8,0.2,late", "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())

    def test_caption_empty_cue_text_refused(self):
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a),
                               "--cue", "0.1,0.5,", "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())

    def test_zoom_reversed_range_refused(self):
        # Round-13 audit F11 sweep: zoom's reversed range clamped
        # to a zero duration, which zoom() reads as the whole clip.
        target = self.out("z.mp4")
        code, text = self.clip("zoom", str(self.a), "--box", "0,0,80,60",
                               "--start", "0.8", "--end", "0.2",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())
