"""Checks only the platform sweep runs (design/platform_cases.yaml).

Each class asks whether one platform-shaped behaviour works on the
machine running it. Suite discovery does not load this module.
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def _cli(*argv: str) -> tuple[int, str]:
    from gameright.core import cli

    stream = io.StringIO()
    with tempfile.TemporaryDirectory() as logs:
        code = cli.main(list(argv), stream=stream, log_root=Path(logs))
    return code, stream.getvalue()


class _Scratch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()

    def clip(self) -> Path:
        out = self.tmp / "in.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "testsrc=size=160x120:rate=10:duration=1",
                        "-pix_fmt", "yuv420p", str(out)], check=True, stdin=subprocess.DEVNULL)
        return out


class Starter(_Scratch):
    def test_starter_lays_down_a_tree_on_this_platform(self):
        tree = self.tmp / "tree"
        tree.mkdir()
        subprocess.run(["git", "init", "-q", str(tree)], check=True)
        code, out = _cli("setup", "starter", "--root", str(tree))
        self.assertEqual(code, 0, out[-1500:])


class AffectedCi(_Scratch):
    def test_emit_ci_answers_for_this_platform(self):
        from gameright.core import platformfact

        (self.tmp / "tests").mkdir()
        platformfact.write_block(self.tmp / "SETUP_NOTES.md", platformfact.detect_platform(), "platform")
        code, out = _cli("prove", "affected-tests", "--root", str(self.tmp), "--emit-ci", "ci.yml")
        self.assertIn("RESULT", out)
        self.assertNotIn("Traceback", out)
        self.assertIn(code, (0, 1), out[-1500:])


class Fonts(unittest.TestCase):
    def test_default_fonts_resolve(self):
        from gameright.media.clip.text import _font
        from gameright.media.panelbook_draw import resolve_fonts

        self.assertTrue(resolve_fonts().bold.is_file())
        self.assertTrue(Path(_font("")).is_file())


class Caption(_Scratch):
    def test_caption_draws_with_this_ffmpeg(self):
        from gameright.media.clip.text import caption

        out = self.tmp / "out.mp4"
        caption(self.clip(), "hello", out)
        self.assertGreater(out.stat().st_size, 0)


class Frames(_Scratch):
    def test_frames_extract_with_this_ffmpeg(self):
        from gameright.media import seqframes
        from gameright.media.frames import build_frames

        clip = self.clip()
        found = build_frames(self.tmp, clip, ["f2"], self.tmp / "frames")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(list(seqframes.decode_frames(clip, 16, 12))), 10)


class ProcessTable(unittest.TestCase):
    def test_retirement_reads_the_process_table(self):
        from gameright.core.retirewatch import read_process_table

        self.assertTrue(read_process_table())


class HeavyQueue(unittest.TestCase):
    def test_heavy_queue_reads_a_process_stamp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        from heavy_queue.liveness import _proc_stamp

        self.assertIsNotNone(_proc_stamp(os.getpid()))


class MacExport(_Scratch):
    def test_release_exports_a_macos_preset_in_a_macos_format(self):
        from gameright.godot.release import run

        (self.tmp / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        (self.tmp / "export_presets.cfg").write_text(
            '[preset.0]\nname="macOS"\nplatform="macOS"\nexport_path="build/game.zip"\n',
            encoding="utf-8")
        seen = []

        def fake(cmd, cwd, timeout):
            seen.append(cmd)
            return 0, "OK"

        cfg = {"preset": "macOS", "drive": None, "args": [], "marker": "OK", "timeout": 5}
        with mock.patch.object(run, "_run", fake):
            run.prove_release(self.tmp, Path("godot"), cfg)
        target = next(c[-1] for c in seen if "--export-release" in c)
        self.assertTrue(target.endswith((".zip", ".app", ".dmg")), target)



class _StubDist:
    """A distribution reduced to its direct_url.json text."""

    def __init__(self, text):
        self._text = text

    def read_text(self, name):
        return self._text


class JudgeDrive(unittest.TestCase):
    def test_a_windows_drive_file_url_names_the_drives_path(self):
        import json as _json
        from gameright.core import judge

        text = _json.dumps({"url": "file:///C:/Users/Vira/tree",
                            "dir_info": {"editable": True}})
        found = judge._editable_root(_StubDist(text))
        self.assertIsNotNone(found)
        self.assertEqual(found.parts[-3:], ("Users", "Vira", "tree"))
        if os.name == "nt":
            self.assertEqual(found.drive, "C:")
            self.assertTrue(judge._is_under(found / "packages" / "x.py", found))
