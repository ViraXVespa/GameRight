"""Tests for ``gameright media animatic`` (issue #379, piece 3).

The fixtures are synthetic: three solid-colour panels, a dwell map,
a pages map with one page turn, and a stdlib-written sine cue. The
build tests probe the rendered film itself — duration against the
plan's frame math, the flash frame's pixels at the page boundary
and a panel frame's pixels mid-page, the cue's samples at its
anchor against the silence around it — and read the timeline
manifest back as the record it is meant to be. The refusal tests
pin the plain-words, before-any-rendering refusals. Skipped when
ffmpeg/ffprobe or Pillow are unavailable.
"""
from __future__ import annotations

import io
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli  # noqa: E402
from gameright.media import clip  # noqa: E402

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
try:
    import PIL  # noqa: F401

    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

COLOURS = ((200, 30, 30), (30, 180, 30), (30, 30, 200))


def run_cli(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


def _sine_wav(path: Path, seconds: float = 0.3) -> Path:
    rate, amp = 44100, 12000
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(
            struct.pack("<h", int(amp * math.sin(2 * math.pi * 880 * i / rate)))
            for i in range(int(seconds * rate))))
    return path


def _frame_pixel(clip_path: Path, t: float, tmp: Path) -> tuple[int, int, int]:
    from PIL import Image

    png = tmp / "frame.png"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip_path),
         "-ss", str(t), "-frames:v", "1", str(png)],
        check=True, capture_output=True, text=True)
    with Image.open(png) as img:
        return img.convert("RGB").getpixel((80, 45))


def _near(pixel: tuple[int, int, int], colour: tuple[int, int, int],
          tol: int = 6) -> bool:
    """Per-channel closeness: H.264 shifts a solid colour by a
    step or two, so panel frames are compared with a tolerance
    (the flash's white saturates and compares exactly)."""
    return all(abs(a - b) <= tol for a, b in zip(pixel, colour))


def _audio_peaks(clip_path: Path, tmp: Path) -> tuple[int, int]:
    """(peak inside the cue window 1.05–1.25s, peak in the silent
    window 0.1–0.4s) of the film's audio track."""
    wav_path = tmp / "audio.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip_path),
         "-map", "0:a", "-f", "wav", str(wav_path)],
        check=True, capture_output=True, text=True)
    with wave.open(str(wav_path)) as w:
        rate, chans = w.getframerate(), w.getnchannels()
        frames = struct.unpack(f"<{w.getnframes() * chans}h", w.readframes(w.getnframes()))
    mono = frames[::chans]

    def peak(a: float, b: float) -> int:
        return max(abs(s) for s in mono[int(a * rate):int(b * rate)])

    return peak(1.05, 1.25), peak(0.1, 0.4)


@unittest.skipUnless(HAVE_FFMPEG and HAVE_PIL, "ffmpeg/ffprobe or Pillow missing")
class TestAnimaticCommand(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        from PIL import Image

        for i, colour in enumerate(COLOURS, start=1):
            Image.new("RGB", (320, 240), colour).save(self.root / f"p{i}.png")
        self.dwells = self._json("dwells.json", {"1": 1.0, "2": 0.5, "3": 1.0})
        self.pages = self._json("pages.json", {"1": 1, "2": 1, "3": 2})
        self.cue = _sine_wav(self.root / "cue.wav")

    def tearDown(self):
        self._td.cleanup()

    def _json(self, name: str, data) -> Path:
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def animatic(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "animatic", *argv], self.logs)

    def build(self, manifest, *extra: str) -> tuple[int, str, Path]:
        out = self.root / "film.mp4"
        code, text = self.animatic(
            str(manifest), str(self.dwells), "--size", "160x90", "--fps", "10",
            "--flash", "0.2", "--out", str(out), *extra)
        return code, text, out

    def test_build_dict_manifest(self):
        manifest = self._json("panels.json",
                              {"1": "p1.png", "2": "p2.png", "3": "p3.png"})
        cues = self._json("cues.json", [{"file": "cue.wav", "panel": "2"}])
        code, text, out = self.build(manifest, "--pages", str(self.pages),
                                     "--cues", str(cues))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        # 1.0 + 0.5 + 1.0 of dwells + one 0.2 flash = 2.7s, frame-exact.
        self.assertAlmostEqual(clip.info(out)["sec"], 2.7, delta=0.15)
        doc = json.loads((self.root / "film.timeline.json").read_text())
        self.assertEqual(doc["total_seconds"], 2.7)
        self.assertEqual([(p["start"], p["end"]) for p in doc["panels"]],
                         [(0.0, 1.0), (1.0, 1.5), (1.7, 2.7)])
        self.assertEqual(doc["flashes"],
                         [{"before_panel": "3", "start": 1.5, "end": 1.7}])
        self.assertEqual(doc["cues"][0]["placed"], True)
        self.assertEqual(doc["cues"][0]["start"], 1.0)
        # The flash is white at the page boundary; mid-page frames
        # are the panels themselves, never white.
        self.assertEqual(_frame_pixel(out, 1.6, self.root), (255, 255, 255))
        self.assertTrue(_near(_frame_pixel(out, 0.5, self.root), COLOURS[0]))
        self.assertTrue(_near(_frame_pixel(out, 1.25, self.root), COLOURS[1]))
        self.assertTrue(_near(_frame_pixel(out, 2.2, self.root), COLOURS[2]))
        # The cue sounds at its anchor; around it, silence.
        cue_peak, silent_peak = _audio_peaks(out, self.root)
        self.assertGreater(cue_peak, 1000)
        self.assertLess(silent_peak, 100)

    def test_build_list_manifest_no_pages_no_cues(self):
        manifest = self._json("panels.json", ["p1.png", "p2.png", "p3.png"])
        code, text, out = self.build(manifest)
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(out)["sec"], 2.5, delta=0.15)
        doc = json.loads((self.root / "film.timeline.json").read_text())
        self.assertEqual(doc["flashes"], [])
        self.assertEqual(doc["cues"], [])
        self.assertEqual([p["page"] for p in doc["panels"]], [None, None, None])

    def test_unplaced_cue_is_named_and_the_film_still_built(self):
        manifest = self._json("panels.json",
                              {"1": "p1.png", "2": "p2.png", "3": "p3.png"})
        cues = self._json("cues.json", [{"file": "missing.wav", "at": 0.2,
                                         "name": "ghost"}])
        code, text, out = self.build(manifest, "--cues", str(cues))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("cue ghost: not placed", text)
        self.assertTrue(out.is_file())
        doc = json.loads((self.root / "film.timeline.json").read_text())
        self.assertEqual(doc["cues"][0]["placed"], False)
        self.assertIn("not found", doc["cues"][0]["reason"])

    def _refusal(self, manifest, dwells, *extra: str) -> str:
        out = self.root / "film.mp4"
        code, text = self.animatic(str(manifest), str(dwells), "--out", str(out), *extra)
        self.assertEqual(code, 1)
        self.assertIn("Nothing was written", text)
        self.assertFalse(out.exists())
        return text

    def test_refuses_panel_without_file(self):
        manifest = self._json("panels.json", {"1": "nope.png"})
        self.assertIn("panel 1", self._refusal(manifest, self.dwells))

    def test_refuses_panel_without_dwell(self):
        manifest = self._json("panels.json",
                              {"1": "p1.png", "2": "p2.png", "3": "p3.png"})
        dwells = self._json("dwells2.json", {"1": 1.0, "2": 0.5})
        self.assertIn("panel 3 has no dwell", self._refusal(manifest, dwells))

    def test_refuses_empty_panel_list(self):
        manifest = self._json("panels.json", [])
        self.assertIn("no panels", self._refusal(manifest, self.dwells))

    def test_refuses_pages_naming_unknown_panel(self):
        manifest = self._json("panels.json", {"1": "p1.png"})
        pages = self._json("pages2.json", {"1": 1, "9": 1})
        self.assertIn("panel 9", self._refusal(manifest, self.dwells,
                                               "--pages", str(pages)))

    def test_refuses_cue_anchored_to_unknown_panel(self):
        manifest = self._json("panels.json", {"1": "p1.png"})
        cues = self._json("cues.json", [{"file": "cue.wav", "panel": "7"}])
        self.assertIn("panel 7", self._refusal(manifest, self.dwells,
                                               "--cues", str(cues)))

    def test_refuses_cue_beyond_the_films_end(self):
        manifest = self._json("panels.json", {"1": "p1.png"})
        cues = self._json("cues.json", [{"file": "cue.wav", "at": 99}])
        self.assertIn("beyond", self._refusal(manifest, self.dwells,
                                              "--cues", str(cues)))


if __name__ == "__main__":
    unittest.main()
