from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from mediakit import HAVE_FFMPEG, run_cli


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestFramesCommand(unittest.TestCase):
    """``gameright media frames`` (issue #380): a 2 s / 10 fps lavfi
    clip has exactly 20 frames, so every position's frame index and
    timestamp are known before the command runs."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.vid = self.root / "vid.mp4"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=10:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
             str(self.vid)],
            check=True, capture_output=True, text=True,
        )
        self.out = self.root / "stills"

    def tearDown(self):
        self._td.cleanup()

    def frames(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "frames", *argv], self.logs)

    def pngs(self) -> list[str]:
        if not self.out.is_dir():
            return []
        return sorted(p.name for p in self.out.glob("*.png"))

    def test_default_head_mid_tail(self):
        code, text = self.frames(str(self.vid), "--out", str(self.out),
                                 "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("20 frames", text)
        self.assertEqual(self.pngs(),
                         ["vid-head.png", "vid-mid.png", "vid-tail.png"])
        # The manifest lines carry source, frame index, timestamp, path.
        self.assertIn(f"head: {self.vid} frame 0 at 0.000s", text)
        self.assertIn(f"mid: {self.vid} frame 10 at 1.000s", text)
        self.assertIn(f"tail: {self.vid} frame 19 at 1.900s", text)
        # The stills are the frames they claim to be: head and tail
        # differ, and mid is byte-identical to a direct extraction of
        # frame 10 through the same ffmpeg select.
        def digest(path: Path) -> str:
            return hashlib.sha256(path.read_bytes()).hexdigest()

        self.assertNotEqual(digest(self.out / "vid-head.png"),
                            digest(self.out / "vid-tail.png"))
        direct = self.root / "direct.png"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(self.vid), "-vf", "select='eq(n\\,10)'",
             "-fps_mode", "vfr", "-frames:v", "1", str(direct)],
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(digest(self.out / "vid-mid.png"), digest(direct))

    def test_default_out_folder_under_root(self):
        code, text = self.frames(str(self.vid), "--root", str(self.root))
        self.assertEqual(code, 0, text)
        landed = self.root / "_logs" / "frames"
        self.assertEqual(sorted(p.name for p in landed.glob("*.png")),
                         ["vid-head.png", "vid-mid.png", "vid-tail.png"])

    def test_named_positions(self):
        code, text = self.frames(
            str(self.vid), "--out", str(self.out), "--root", str(self.root),
            "--at", "10%", "--at", "50%", "--at", "1.0s", "--at", "f3",
        )
        self.assertEqual(code, 0, text)
        self.assertEqual(
            self.pngs(),
            ["vid-1.0s.png", "vid-10pct.png", "vid-50pct.png", "vid-f3.png"],
        )
        self.assertIn("10pct: ", text)
        self.assertIn("frame 2 at 0.200s", text)
        self.assertIn("frame 10 at 1.000s", text)
        self.assertIn("frame 3 at 0.300s", text)

    def test_missing_clip_refused(self):
        code, text = self.frames(str(self.root / "nope.mp4"),
                                 "--out", str(self.out))
        self.assertNotEqual(code, 0)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("Clip not found", text)
        self.assertEqual(self.pngs(), [])

    def test_bad_positions_refused_before_any_write(self):
        # A valid spec rides along in each run: the refusal must land
        # before the head frame is written, not after it.
        for spec, needle in (
            ("bogus", "names no position"),
            ("101%", "past the end"),
            ("2.5s", "past the end"),
            ("f20", "no frame f20"),
        ):
            with self.subTest(spec=spec):
                code, text = self.frames(
                    str(self.vid), "--out", str(self.out),
                    "--at", "head", "--at", spec,
                )
                self.assertNotEqual(code, 0, text)
                self.assertIn("RESULT FAIL", text)
                self.assertIn(needle, text)
                self.assertEqual(self.pngs(), [])
