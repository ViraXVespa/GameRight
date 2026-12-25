from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from mediakit import HAVE_FFMPEG, HAVE_PIL, _concat_copy, _lavfi_clip, _mean_rgb, run_cli


@unittest.skipUnless(HAVE_FFMPEG and HAVE_PIL,
                     "ffmpeg/ffprobe not on PATH or Pillow missing")
class TestSeqextractCommand(unittest.TestCase):
    """``gameright media seqextract`` (issue #385) on the
    hazard-shaped fixture: a stream-copy join of a red 160x120
    segment and a blue 128x96 segment, 20 frames each. The
    mid-stream size change restarts ffmpeg's filter counters —
    measured on this fixture's shape, ``select='eq(n,5)'``
    fires twice (once per segment) and ``select='eq(n,25)'``
    never fires — so the known answers are the sequential
    ones: frame 5 is red, frame 25 is blue, the file holds
    exactly 40 frames, and there is no frame 40."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        seg_a = self.root / "seg-a.mp4"
        seg_b = self.root / "seg-b.mp4"
        _lavfi_clip(seg_a, "color=c=red")
        _lavfi_clip(seg_b, "color=c=blue", size="128x96")
        self.seg_a = seg_a
        self.hazard = self.root / "hazard.mkv"
        _concat_copy([seg_a, seg_b], self.hazard)
        self.out = self.root / "stills"

    def tearDown(self):
        self._td.cleanup()

    def extract(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "seqextract", *argv], self.logs)

    def pngs(self) -> list[str]:
        if not self.out.is_dir():
            return []
        return sorted(p.name for p in self.out.glob("*.png"))

    def test_hazard_frames_by_sequential_count(self):
        code, text = self.extract(
            str(self.hazard), "--at", "f5", "--at", "f25",
            "--out", str(self.out), "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("40 frames by sequential count", text)
        self.assertEqual(self.pngs(),
                         ["hazard-f25.png", "hazard-f5.png"])
        r, g, b = _mean_rgb(self.out / "hazard-f5.png")
        self.assertGreater(r, 200)
        self.assertLess(g, 60)
        self.assertLess(b, 60)
        r, g, b = _mean_rgb(self.out / "hazard-f25.png")
        self.assertLess(r, 60)
        self.assertLess(g, 60)
        self.assertGreater(b, 200)
        self.assertIn("f25: ", text)
        self.assertIn("frame 25 at 2.500s", text)

    def test_plain_clip_and_bare_indices(self):
        code, text = self.extract(
            str(self.seg_a), "--at", "0", "--at", "f19",
            "--out", str(self.out), "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("20 frames by sequential count", text)
        self.assertEqual(self.pngs(),
                         ["seg-a-f0.png", "seg-a-f19.png"])

    def test_missing_frame_fails_with_nothing_written(self):
        code, text = self.extract(
            str(self.hazard), "--at", "f5", "--at", "f40",
            "--out", str(self.out), "--root", str(self.root))
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("decoded 40 frames", text)
        self.assertIn("f40", text)
        self.assertEqual(self.pngs(), [])

    def test_no_position_and_bad_grammar_refused(self):
        code, text = self.extract(
            str(self.hazard), "--out", str(self.out))
        self.assertNotEqual(code, 0, text)
        self.assertIn("names no frames", text)
        code, text = self.extract(
            str(self.hazard), "--at", "bogus",
            "--out", str(self.out))
        self.assertNotEqual(code, 0, text)
        self.assertIn("names no frame", text)
        self.assertEqual(self.pngs(), [])

    def test_missing_clip_refused(self):
        code, text = self.extract(
            str(self.root / "nope.mp4"), "--at", "f0",
            "--out", str(self.out))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Clip not found", text)
        self.assertEqual(self.pngs(), [])


@unittest.skipUnless(HAVE_FFMPEG and HAVE_PIL,
                     "ffmpeg/ffprobe not on PATH or Pillow missing")
class TestJoincheckCommand(unittest.TestCase):
    """``gameright media joincheck`` (issue #385) against joins
    whose truth is known by construction: three solid-colour
    segments (red, blue, green; 20 frames each at 160x120).
    The clean stream-copy join of red+blue passes every
    verdict; the same file claimed as red+green is a swapped
    segment and fails at the boundary and the exit contract;
    a crossfade join of red+blue fails the frame count and
    classifies its blend frame as neither side."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.seg = {}
        for name, colour in (("a", "red"), ("b", "blue"),
                             ("c", "green")):
            path = self.root / f"seg-{name}.mp4"
            _lavfi_clip(path, f"color=c={colour}")
            self.seg[name] = path
        self.clean = self.root / "clean.mp4"
        _concat_copy([self.seg["a"], self.seg["b"]], self.clean)

    def tearDown(self):
        self._td.cleanup()

    def check(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "joincheck", *argv], self.logs)

    def test_clean_join_passes(self):
        code, text = self.check(
            str(self.clean), str(self.seg["a"]), str(self.seg["b"]))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn(
            "frames: PASS — the joined file holds 40 frames; "
            "the segments hold 40 (20 + 20)", text)
        self.assertIn("frame 20: PASS", text)
        self.assertIn("exit frame: PASS", text)
        self.assertIn("max channel diff 0", text)

    def test_swapped_segment_fails(self):
        code, text = self.check(
            str(self.clean), str(self.seg["a"]), str(self.seg["c"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("frame 20: FAIL", text)
        self.assertIn("frame 21: FAIL", text)
        self.assertIn("exit frame: FAIL", text)

    def test_blend_join_fails(self):
        blend = self.root / "blend.mp4"
        code, text = run_cli(
            ["media", "clip", "join", str(self.seg["a"]),
             str(self.seg["b"]), "--fade", "0.2",
             "--out", str(blend), "--root", str(self.root)],
            self.logs)
        self.assertEqual(code, 0, text)
        code, text = self.check(
            str(blend), str(self.seg["a"]), str(self.seg["b"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn(
            "frames: FAIL — the joined file holds 38 frames", text)
        self.assertIn("a blend or a foreign frame", text)

    def test_refusals(self):
        code, text = self.check(str(self.clean), str(self.seg["a"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("at least two segments", text)
        code, text = self.check(
            str(self.clean), str(self.seg["a"]),
            str(self.root / "nope.mp4"))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Segment not found", text)
        code, text = self.check(
            str(self.root / "nope.mp4"), str(self.seg["a"]),
            str(self.seg["b"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Joined file not found", text)
