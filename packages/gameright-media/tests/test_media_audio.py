from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import random
import re
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from mediakit import HAVE_FFMPEG, run_cli


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestAudiocheckCommand(unittest.TestCase):
    """``gameright media audiocheck`` (issue #384) against delivered
    files whose audio alignment is known by construction.

    The source is built sample by sample in Python at 12000 Hz
    (a rate chosen so every named time is a whole sample): a
    quiet noise pad, a louder distinctive stretch between 3.20 s
    and 4.10 s — the template window — and a single 0.99 impulse
    at exactly 3.4500 s, inside frame 103 at 30 fps. Each
    delivered file muxes a Python-built variant of that audio
    (shifted by an exact sample count, holed, faded, replaced)
    with a testsrc2 picture; ffmpeg only muxes, so the offsets
    the command must measure are the offsets that were built.
    """

    RATE = 12000
    N = 6 * RATE
    W0, W1 = int(3.20 * RATE), int(4.10 * RATE)

    @classmethod
    def _wav(cls, path: Path, samples: list[float]) -> None:
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(cls.RATE)
            w.writeframes(b"".join(
                int(max(-1.0, min(1.0, v)) * 32767).to_bytes(
                    2, "little", signed=True)
                for v in samples))

    @classmethod
    def setUpClass(cls):
        # The fixtures are immutable and every test only reads
        # them, so they are built once for the class: the muxes
        # and the searches are the suite's slow part.
        cls._td = tempfile.TemporaryDirectory()
        cls.root = Path(cls._td.name)
        cls.logs = cls.root / "_cli-logs"
        rng = random.Random(384)
        src = [rng.uniform(-0.5, 0.5) if cls.W0 <= i < cls.W1
               else rng.uniform(-0.12, 0.12) for i in range(cls.N)]
        src[int(3.45 * cls.RATE)] = 0.99
        cls.source = cls.root / "source.wav"
        cls._wav(cls.source, src)
        variants = {
            "aligned": src,
            "plus250": [0.0] * 3000 + src[: cls.N - 3000],
            "minus180": src[2160:] + [0.0] * 2160,
            "dropout": [0.0 if int(4.55 * cls.RATE) <= i
                        < int(5.55 * cls.RATE) else v
                        for i, v in enumerate(src)],
            "fadeout": [v * (1.0 if i < 5 * cls.RATE else
                             1.0 - (i - 5 * cls.RATE) / cls.RATE)
                        for i, v in enumerate(src)],
            "crescendo": [v * (0.2 if i < 5 * cls.RATE else
                               0.2 + 0.8 * (i - 5 * cls.RATE) / cls.RATE)
                          for i, v in enumerate(src)],
        }
        other = random.Random(999)
        variants["nomatch"] = [other.uniform(-0.3, 0.3)
                               for _ in range(cls.N)]
        cls.files = {}
        for name, samples in variants.items():
            wav = cls.root / f"{name}.wav"
            cls._wav(wav, samples)
            out = cls.root / f"{name}.mkv"
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-f", "lavfi", "-i",
                 "testsrc2=size=160x120:rate=30:duration=6",
                 "-i", str(wav), "-map", "0:v", "-map", "1:a",
                 "-c:v", "libx264", "-preset", "ultrafast",
                 "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le",
                 "-t", "6", str(out)],
                check=True, capture_output=True, text=True)
            cls.files[name] = out

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def check(self, name: str, *extra: str) -> tuple[int, str]:
        return run_cli(
            ["media", "audiocheck", str(self.files[name]),
             str(self.source), "--window", "3.20,4.10",
             "--root", str(self.root), *extra],
            self.logs)

    @staticmethod
    def offset_ms(text: str) -> float:
        m = re.search(r"([+-]\d+\.\d+) ms", text)
        assert m, text
        return float(m.group(1))

    def test_aligned_measures_zero_and_peak_in_frame(self):
        code, text = self.check("aligned", "--peak", "3.40,3.52",
                                "--frame", "103")
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertAlmostEqual(self.offset_ms(text), 0.0, delta=1.0)
        self.assertIn("NCC 1.0000", text)
        self.assertIn("peak: PASS", text)
        self.assertIn("frame 103", text)
        self.assertIn("continuity: PASS", text)

    def test_known_offsets_are_measured_as_built(self):
        for name, built in (("plus250", 250.0), ("minus180", -180.0)):
            with self.subTest(name=name):
                code, text = self.check(name, "--tolerance", "300")
                self.assertEqual(code, 0, text)
                self.assertIn("RESULT PASS", text)
                self.assertAlmostEqual(self.offset_ms(text), built,
                                       delta=1.0)
                # At the default tolerance the same measurement is
                # a FAIL — the verdict follows the numbers.
                code, text = self.check(name)
                self.assertNotEqual(code, 0, text)
                self.assertIn("offset: FAIL", text)
                self.assertAlmostEqual(self.offset_ms(text), built,
                                        delta=1.0)

    def test_shifted_peak_lands_in_the_shifted_frame(self):
        code, text = self.check("plus250", "--tolerance", "300",
                                "--peak", "3.65,3.75", "--frame", "111")
        self.assertEqual(code, 0, text)
        self.assertIn("peak: PASS", text)
        self.assertIn("frame 111", text)
        code, text = self.check("plus250", "--tolerance", "300",
                                "--peak", "3.65,3.75", "--frame", "103")
        self.assertNotEqual(code, 0, text)
        self.assertIn("peak: FAIL", text)
        self.assertIn("frame 111", text)

    def test_no_match_refuses_to_measure(self):
        code, text = self.check("nomatch")
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("no convincing match", text)

    def test_dropout_fails_continuity_only(self):
        code, text = self.check("dropout")
        self.assertNotEqual(code, 0, text)
        self.assertIn("offset: PASS", text)
        self.assertIn("continuity: FAIL", text)
        self.assertIn("a dropout", text)
        self.assertIn("problems=1", text)

    def test_fade_verdicts(self):
        code, text = self.check("fadeout", "--fade", "5.0")
        self.assertEqual(code, 0, text)
        self.assertIn("fade: PASS", text)
        code, text = self.check("crescendo", "--fade", "5.0")
        self.assertNotEqual(code, 0, text)
        self.assertIn("fade: FAIL", text)
        self.assertIn("not falling", text)

    def test_refusals(self):
        def raw(*argv: str) -> tuple[int, str]:
            return run_cli(["media", "audiocheck", *argv], self.logs)

        aligned = str(self.files["aligned"])
        source = str(self.source)
        for argv, needle in (
            ((str(self.root / "nope.mkv"), source,
              "--window", "3.20,4.10"), "Delivered file not found"),
            ((aligned, source), "--window must be START,END"),
            ((aligned, source, "--window", "5.50,6.50"),
             "runs past the source's end"),
            ((aligned, source, "--window", "3.20,4.10",
              "--frame", "103"), "--frame needs --peak"),
            ((aligned, source, "--window", "3.20,4.10",
              "--peak", "5.50,6.50"), "runs past the end of the delivered"),
        ):
            with self.subTest(needle=needle):
                code, text = raw(*argv)
                self.assertNotEqual(code, 0, text)
                self.assertIn("RESULT FAIL", text)
                self.assertIn(needle, text)

    def test_video_only_delivered_refused(self):
        silent = self.root / "silent.mkv"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=30:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", str(silent)],
            check=True, capture_output=True, text=True)
        code, text = run_cli(
            ["media", "audiocheck", str(silent), str(self.source),
             "--window", "3.20,4.10"], self.logs)
        self.assertNotEqual(code, 0, text)
        self.assertIn("no audio stream", text)
