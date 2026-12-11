"""Tests for the animatic's span cue — the music window (issue #394).

A span cue lays one track under a named span of panels, computed
from the assembler's own timeline: at its set gain, faded at both
edges, silent outside the span, and named — with the span it
covered — in the timeline manifest. The fixtures are synthetic:
four solid-colour panels with equal dwells (so panel N's window is
readable straight off the clock) and a stdlib-written sine track
longer than the span it must be cut to. The audio assertions probe
the rendered film's samples: silence before and after the span,
the set level in the steady middle, and lower peaks inside the
fade windows at both edges. Skipped when ffmpeg/ffprobe or Pillow
are unavailable.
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


def _sine_wav(path: Path, seconds: float, hz: int = 440, amp: int = 12000) -> Path:
    rate = 44100
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(
            struct.pack("<h", int(amp * math.sin(2 * math.pi * hz * i / rate)))
            for i in range(int(seconds * rate))))
    return path


def _peaks(clip_path: Path, tmp: Path, windows: list) -> list:
    """The peak sample in each (start, end) window of the film's
    audio track, in the order the windows were given."""
    wav_path = tmp / "audio.wav"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip_path),
         "-map", "0:a", "-f", "wav", str(wav_path)],
        check=True, capture_output=True, text=True)
    with wave.open(str(wav_path)) as w:
        rate, chans = w.getframerate(), w.getnchannels()
        frames = struct.unpack(f"<{w.getnframes() * chans}h",
                               w.readframes(w.getnframes()))
    mono = frames[::chans]
    return [max(abs(s) for s in mono[int(a * rate):int(b * rate)])
            for a, b in windows]


@unittest.skipUnless(HAVE_FFMPEG and HAVE_PIL, "ffmpeg/ffprobe or Pillow missing")
class TestAnimaticSpanCue(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        from PIL import Image

        for i, colour in enumerate(
                ((200, 30, 30), (30, 180, 30), (30, 30, 200), (200, 200, 30)),
                start=1):
            Image.new("RGB", (320, 240), colour).save(self.root / f"p{i}.png")
        self.manifest = self._json("panels.json", {
            "1": "p1.png", "2": "p2.png", "3": "p3.png", "4": "p4.png"})
        self.dwells = self._json("dwells.json",
                                 {"1": 1.0, "2": 1.0, "3": 1.0, "4": 1.0})
        # The "score": four seconds of sine, to be cut to the span.
        self.music = _sine_wav(self.root / "music.wav", 4.0)

    def tearDown(self):
        self._td.cleanup()

    def _json(self, name: str, data) -> Path:
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def build(self, cues: Path) -> tuple[int, str, Path]:
        out = self.root / "film.mp4"
        stream = io.StringIO()
        code = cli.main(
            ["media", "animatic", str(self.manifest), str(self.dwells),
             "--size", "160x90", "--fps", "10", "--flash", "0",
             "--cues", str(cues), "--out", str(out)],
            stream=stream, log_root=self.logs)
        return code, stream.getvalue(), out

    def test_span_cue_window_level_fades_and_manifest(self):
        cues = self._json("cues.json", [{
            "file": "music.wav", "span": ["2", "3"],
            "gain": 0.5, "fade_in": 0.4, "fade_out": 0.4}])
        code, text, out = self.build(cues)
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertAlmostEqual(clip.info(out)["sec"], 4.0, delta=0.15)
        doc = json.loads((self.root / "film.timeline.json").read_text())
        cue = doc["cues"][0]
        self.assertEqual(cue["anchor"], {"span": ["2", "3"]})
        self.assertEqual(cue["placed"], True)
        self.assertEqual(cue["start"], 1.0)
        self.assertEqual(cue["end"], 3.0)
        self.assertEqual(cue["span"], {"panels": ["2", "3"], "end": 3.0})
        self.assertIn("window cuts the track", cue["note"])
        before, fade_in_peak, mid, fade_out_peak, after = _peaks(
            out, self.root,
            [(0.1, 0.8), (1.0, 1.15), (1.6, 2.4), (2.85, 3.0), (3.2, 3.9)])
        self.assertLess(before, 100)          # silence outside the span
        self.assertLess(after, 100)
        self.assertGreater(mid, 4000)         # the set level: half of 12000
        self.assertLess(mid, 8500)            # — not the track's full level
        self.assertLess(fade_in_peak, mid * 0.55)   # faded at the edges
        self.assertLess(fade_out_peak, mid * 0.55)

    def test_span_cue_beside_a_sound_design_cue(self):
        _sine_wav(self.root / "blip.wav", 0.3, hz=880)
        cues = self._json("cues.json", [
            {"file": "blip.wav", "panel": "1"},
            {"file": "music.wav", "span": ["3", "4"], "gain": 0.5}])
        code, text, out = self.build(cues)
        self.assertEqual(code, 0, text)
        doc = json.loads((self.root / "film.timeline.json").read_text())
        self.assertEqual([c["placed"] for c in doc["cues"]], [True, True])
        self.assertEqual(doc["cues"][0]["anchor"], {"panel": "1", "offset": 0})
        self.assertEqual(doc["cues"][1]["span"], {"panels": ["3", "4"], "end": 4.0})
        blip_peak, span_peak = _peaks(out, self.root, [(0.02, 0.28), (2.5, 3.5)])
        self.assertGreater(blip_peak, 6000)   # the anchored cue, unchanged
        self.assertGreater(span_peak, 4000)   # the window, at its level

    def test_unplaced_span_cue_is_named_and_the_film_still_built(self):
        cues = self._json("cues.json", [{
            "file": "missing.wav", "span": ["2", "3"], "name": "score"}])
        code, text, out = self.build(cues)
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("cue score: not placed", text)
        self.assertTrue(out.is_file())
        doc = json.loads((self.root / "film.timeline.json").read_text())
        self.assertEqual(doc["cues"][0]["placed"], False)
        self.assertIn("not found", doc["cues"][0]["reason"])

    def _refusal(self, cue) -> str:
        cues = self._json("cues.json", [cue])
        out = self.root / "film.mp4"
        stream = io.StringIO()
        code = cli.main(
            ["media", "animatic", str(self.manifest), str(self.dwells),
             "--cues", str(cues), "--out", str(out)],
            stream=stream, log_root=self.logs)
        self.assertEqual(code, 1)
        self.assertIn("Nothing was written", stream.getvalue())
        self.assertFalse(out.exists())
        return stream.getvalue()

    def test_refuses_span_naming_an_unknown_panel(self):
        text = self._refusal({"file": "music.wav", "span": ["2", "9"]})
        self.assertIn("span panel 9", text)

    def test_refuses_an_inverted_span(self):
        text = self._refusal({"file": "music.wav", "span": ["3", "1"]})
        self.assertIn("runs backwards", text)

    def test_refuses_a_span_that_is_not_two_panels(self):
        text = self._refusal({"file": "music.wav", "span": ["2"]})
        self.assertIn("exactly two panel ids", text)

    def test_refuses_a_span_with_an_offset(self):
        text = self._refusal({"file": "music.wav", "span": ["2", "3"],
                              "offset": 0.5})
        self.assertIn("span and an offset", text)

    def test_refuses_a_cue_anchored_two_ways(self):
        text = self._refusal({"file": "music.wav", "span": ["2", "3"],
                              "panel": "2"})
        self.assertIn("exactly one of", text)


if __name__ == "__main__":
    unittest.main()
