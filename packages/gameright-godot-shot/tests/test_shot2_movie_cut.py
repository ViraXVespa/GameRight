from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import base64
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from fakebin import executable_form
from unittest import mock
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from gameright.media import clip as media_clip
from shot2kit import _RunCliMixin, solid, write_png
from shot2kit import MovieCutGateCase  # noqa: E402


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class MovieCutGateTests(MovieCutGateCase):
    def test_failed_verdict_refusal_names_the_real_reason(self):
        # The GR-F1 case: the end mark was reached and the movie
        # recorded completely; one autoload ERROR failed the verdict.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS, errors=[self.ERROR_LINE])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 1, out)
            self.assertIn("no clip was cut: the run's verdict is FAIL", out)
            self.assertIn("1 error line(s) in the run output", out)
            self.assertIn("Failed to instantiate an autoload", out)
            self.assertIn("end mark at frame 4", out)
            self.assertIn("the recording ran to its end mark", out)
            self.assertNotIn("did not reach its end mark", out)
            self.assertIn("raw frames kept: 5 frame(s) in raw", out)
            self.assertIn("re-run with --lenient", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("raw_frames=5", out)
            self.assertFalse((root / "clip.mp4").exists())
            self.assertTrue((root / "raw" / "f00000004.png").is_file())

    PLAIN_LINE = "the engine narrates its own boot, in plain words"

    def _engine_logs(self, root):
        return sorted((root / "_logs" / "movie").glob("*-shots-engine.log"))

    def test_engine_log_kept_beside_the_run_log_on_pass(self):
        # #389: the run log's lines are an extract (the SHOT lines);
        # the engine's plain lines — the game's own narration of
        # its state, the lines a gate probe is read from in the
        # field — used to be discarded with the rest of the output.
        # The full output is now kept beside the run log, named in
        # it, on the same stamp.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS, plain=[self.PLAIN_LINE])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            engines = self._engine_logs(root)
            self.assertEqual(len(engines), 1)
            kept = engines[0].read_text(encoding="utf-8")
            self.assertIn(self.PLAIN_LINE, kept)
            self.assertIn(self.MARKS[0], kept)
            run_logs = sorted((root / "_logs" / "movie").glob("*-shots.txt"))
            self.assertEqual(len(run_logs), 1)
            self.assertEqual(run_logs[0].stem.replace("-shots", ""),
                             engines[0].name.replace("-shots-engine.log", ""))
            self.assertIn(f"engine log: {engines[0].name}",
                          run_logs[0].read_text(encoding="utf-8"))

    def test_engine_log_kept_on_a_refused_run_too(self):
        # The refused run is the one whose engine output is needed
        # most: the failure's own story lives in the lines the
        # extract drops.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root, marks=self.MARKS,
                                    errors=[self.ERROR_LINE], plain=[self.PLAIN_LINE])
            code, out = self._movie(root, fake)
            self.assertEqual(code, 1, out)
            engines = self._engine_logs(root)
            self.assertEqual(len(engines), 1)
            kept = engines[0].read_text(encoding="utf-8")
            self.assertIn(self.PLAIN_LINE, kept)
            self.assertIn(self.ERROR_LINE, kept)
