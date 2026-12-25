from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from mediakit import HAVE_FFMPEG, HAVE_PIL, _concat_copy, _lavfi_clip, _mean_rgb, run_cli


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestFreezescanCommand(unittest.TestCase):
    """``gameright media freezescan`` (issue #385) against a
    clip with a frozen stretch built into it: testsrc2 at
    10 fps with frame 10 looped 14 extra times by the loop
    filter, in one encode — 4.9 s holding one frozen run of
    about 1.1–1.5 s (freezedetect reports the run it can
    measure; the suite asserts the range, not a point). A
    plain moving clip is the control: no runs at all."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.frozen = self.root / "frozen.mp4"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i",
             "testsrc2=size=160x120:rate=10:duration=3.5",
             "-vf", "loop=loop=14:size=1:start=10",
             "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", str(self.frozen)],
            check=True, capture_output=True, text=True)
        self.moving = self.root / "moving.mp4"
        _lavfi_clip(self.moving, "testsrc2")

    def tearDown(self):
        self._td.cleanup()

    def scan(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "freezescan", *argv], self.logs)

    def test_freeze_statistics(self):
        code, text = self.scan(str(self.frozen))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("1 freeze run(s)", text)
        m = re.search(r"worst run ([0-9.]+)s", text)
        self.assertIsNotNone(m, text)
        self.assertTrue(0.9 <= float(m.group(1)) <= 1.6, text)

    def test_moving_clip_has_no_freeze(self):
        code, text = self.scan(str(self.moving))
        self.assertEqual(code, 0, text)
        self.assertIn("0 freeze run(s)", text)
        self.assertIn("worst run 0.00s", text)

    def test_threshold_verdicts(self):
        code, text = self.scan(str(self.frozen), "--max-worst", "0.5")
        self.assertNotEqual(code, 0, text)
        self.assertIn("worst run: FAIL", text)
        code, text = self.scan(str(self.frozen), "--max-total", "5")
        self.assertEqual(code, 0, text)
        self.assertIn("frozen total: PASS", text)

    def test_missing_clip_refused(self):
        code, text = self.scan(str(self.root / "nope.mp4"))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Clip not found", text)
        self.assertIn("Nothing was checked", text)
