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
    def test_failed_trim_preserves_the_previous_output(self):
        # Round-11 audit F3: a render that fails midway wrote its
        # partial file straight onto the destination, destroying the
        # previous good output and leaving a corrupt husk. The write
        # now stages beside the destination and renames on success,
        # so a failed run leaves the old output byte-identical.
        target = self.out("keep.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        before = target.read_bytes()
        code, text = self.clip("trim", str(self.a), "--start", "10", "--end", "20",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertEqual(target.read_bytes(), before)
        self.assertFalse(self.out("keep.part.mp4").exists())

    def test_failed_trim_preserves_the_default_output(self):
        # The same guarantee on the default _logs/clip destination.
        dest = self.root / "_logs" / "clip" / "trim.mp4"
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertTrue(dest.is_file())
        before = dest.read_bytes()
        code, text = self.clip("trim", str(self.a), "--start", "10", "--end", "20",
                               "--root", str(self.root))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertEqual(dest.read_bytes(), before)

    def test_out_folder_refused_plainly(self):
        code, text = self.clip("trim", str(self.a), "--out", str(self.root))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("output is a folder", text)
        self.assertNotIn("Traceback", text)

    def test_trim_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: --out under an existing file died in
        # the destination mkdir as a raw FileExistsError traceback
        # with no RESULT line.
        blocker = self.root / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--out", str(blocker / "t.mp4"))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("cannot be created", text)
        self.assertNotIn("Traceback", text)
        # Control: a creatable missing parent still trims.
        target = self.out("new/t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_export_negative_width_refused(self):
        # Round-12 audit F2: --width -100 PASSed and produced a
        # nonsense-scaled video through ffmpeg's scale expression;
        # types were validated at the argument point, ranges were not.
        target = self.out("x.mp4")
        code, text = self.clip("export", str(self.a), "--out", str(target),
                               "--width", "-100")
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("export width is -100, not 0", text)
        self.assertFalse(target.exists())

    def test_pip_nonpositive_scale_refused(self):
        # Round-12 audit F2: --scale -1 and 0 PASSed with a
        # meaningless scale baked into the overlay expression.
        target = self.out("p.mp4")
        for scale in ("-1", "0"):
            code, text = self.clip("pip", str(self.a), str(self.b),
                                   "--scale", scale, "--out", str(target))
            self.assertEqual(code, 1, (scale, text))
            self.assertIn("RESULT FAIL", text)
            self.assertIn("not a positive share", text)
            self.assertFalse(target.exists())

    def test_fit_zero_width_refused(self):
        # Round-12 audit F2: a 0 in --size reached ffmpeg's scale
        # expression; the size parser now refuses non-positives.
        code, text = self.clip("fit", str(self.a), "--size", "0x720",
                               "--out", str(self.out("f.mp4")))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("must be positive", text)

    def test_join_crossfade_duration(self):
        target = self.out("j.mp4")
        code, text = self.clip("join", str(self.a), str(self.b), "--fade", "0.3",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 1.7, delta=0.15)

    def test_join_fade_zero_refused(self):
        # Round-18 audit F1: --fade 0 built an xfade of duration 0,
        # which ends the output at the first cut's offset — the
        # join PASSed at ~1 s with the second 1 s clip silently
        # dropped. Join has no concat path (every join crossfades;
        # the hard cut is the montage "cut" join), so a fade of 0
        # or less refuses plainly instead.
        target = self.out("j0.mp4")
        code, text = self.clip("join", str(self.a), str(self.b), "--fade", "0",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a positive number of seconds", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_join_fade_negative_refused(self):
        # Round-18 audit F1: a negative fade died as raw ffmpeg text
        # ("Numerical result out of range"); it refuses in the same
        # plain words as zero.
        target = self.out("jn.mp4")
        code, text = self.clip("join", str(self.a), str(self.b), "--fade", "-0.5",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a positive number of seconds", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_montage_fade_zero_refused(self):
        # Round-18 audit F1, the montage surface: the CLI montage's
        # seams are styled "fade", so --fade 0 spent the same broken
        # xfade and dropped the second clip under a PASS. The
        # control is test_montage_two_inputs_still_runs (the
        # default fade) — and a spec montage whose seams are all
        # "cut" never spends the fade at all (see the spec tests).
        target = self.out("m0.mp4")
        code, text = self.clip("montage", str(self.a), str(self.b), "--fade", "0",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a positive number of seconds", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_join_single_input_refused(self):
        # Round-14 audit F2: join (and montage) accepted one input
        # and PASSed a plain re-encode — nothing was joined, and an
        # agent that lost its second input got a green PASS. The
        # two-input siblings (sbs/wipe/pip/ba) already refused in
        # this shape; join/montage now refuse too. The two-input
        # join above is the control.
        target = self.out("j1.mp4")
        code, text = self.clip("join", str(self.a), "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("clip join takes 2 input(s); got 1.", text)
        self.assertFalse(target.exists())

    def test_montage_single_input_refused(self):
        target = self.out("m1.mp4")
        code, text = self.clip("montage", str(self.a), "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("clip montage takes 2 input(s); got 1.", text)
        self.assertFalse(target.exists())

    def test_montage_two_inputs_still_runs(self):
        target = self.out("m2.mp4")
        code, text = self.clip("montage", str(self.a), str(self.b),
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())
