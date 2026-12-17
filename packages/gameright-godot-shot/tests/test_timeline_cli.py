"""Timeline mode, CLI dispatch over a fake Godot (issue #354):
the verdict shapes — a clean capture and its manifest, a count
mismatch refused with its frames kept, --verify catching a
nondeterministic stage, the catalog refusals. The pure builders
are in test_shot3.py; the real-Godot end-to-end is in
test_timeline_stage.py."""
from __future__ import annotations

import base64
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from fakebin import executable_form
from gameright.core import cli
from gameright.godot_shot import pngimg


def solid(w: int, h: int, rgba=(200, 30, 30, 255)) -> pngimg.Image:
    return pngimg.Image(w, h, bytes(rgba) * (w * h))


def write_png(path: Path, image: pngimg.Image) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(path, image)
    return path


def run_cli(argv):
    stream = io.StringIO()
    return cli.main(argv, stream=stream), stream.getvalue()


class TimelineCliTests(unittest.TestCase):
    DATA = {"timelines": {"seg": {"about": "fake stage", "args": ["a"], "fps": 30,
                                  "width": 16, "height": 16, "frames": 5}}}

    def _tree(self, td_, data=None):
        root = Path(td_) / "tree"
        (root / "tools" / "data").mkdir(parents=True)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        (root / "tools" / "data" / "timelines.json").write_text(
            json.dumps(self.DATA if data is None else data), encoding="utf-8")
        return root

    def _fake_godot(self, folder, *, frames=5, vary=False):
        blobs = []
        for rgba in ((200, 30, 30, 255), (30, 30, 200, 255)):
            png = write_png(folder / f"seed{len(blobs)}.png", solid(16, 16, rgba))
            blobs.append(base64.b64encode(png.read_bytes()).decode("ascii"))
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOBS = {blobs!r}\nFRAMES = {frames}\nVARY = {vary!r}\n"
            "argv = sys.argv[1:]\n"
            "if '--write-movie' not in argv:\n"
            "    sys.exit(0)  # the import pass: nothing to record\n"
            "stem = Path(argv[argv.index('--write-movie') + 1])\n"
            "n = 0\n"
            "if VARY:\n"
            "    counter = Path(__file__).with_name('count.txt')\n"
            "    n = int(counter.read_text()) if counter.is_file() else 0\n"
            "    counter.write_text(str(n + 1))\n"
            "stem.parent.mkdir(parents=True, exist_ok=True)\n"
            "for i in range(FRAMES):\n"
            "    (stem.parent / ('f%08d.png' % i)).write_bytes(base64.b64decode(BLOBS[n % 2]))\n",
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _run(self, root, fake, *extra):
        return run_cli(["shot", "timeline", "--name", "seg", "--root", str(root),
                        "--godot", str(fake), *extra])

    def test_frames_only_capture_passes_and_writes_manifest(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_)
            code, out = self._run(root, self._fake_godot(root), "--frames-only")
            self.assertEqual(code, 0, out)
            self.assertIn("frames are the product (--frames-only)", out)
            work = root / "_logs" / "timeline" / "seg"
            man = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
            self.assertEqual(man["frames"], 5)
            self.assertEqual(len(man["sha256"]), 5)
            self.assertTrue((work / "frames" / "f00000004.png").is_file())
            self.assertFalse((work / "seg.mp4").exists())

    def test_count_mismatch_refuses_and_keeps_frames(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_)
            code, out = self._run(root, self._fake_godot(root, frames=6), "--frames-only")
            self.assertEqual(code, 1, out)
            self.assertIn("the stage wrote 6 frame(s); the timeline declares 5", out)
            self.assertIn("frames kept: 6 frame(s)", out)

    def test_verify_catches_a_nondeterministic_stage(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_)
            code, out = self._run(root, self._fake_godot(root, vary=True),
                                  "--frames-only", "--verify")
            self.assertEqual(code, 1, out)
            self.assertIn("verify failed: frame 0 differs between the two runs", out)
            self.assertIn("not deterministic", out)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_encode_run_makes_the_mp4(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_)
            code, out = self._run(root, self._fake_godot(root))
            self.assertEqual(code, 0, out)
            self.assertIn("clip:", out)
            self.assertTrue((root / "_logs" / "timeline" / "seg" / "seg.mp4").is_file())

    def test_refusals(self):
        with tempfile.TemporaryDirectory() as td_:
            root = self._tree(td_)
            fake = self._fake_godot(root)
            code, out = run_cli(["shot", "timeline", "--name", "nope",
                                 "--root", str(root), "--godot", str(fake)])
            self.assertEqual(code, 1, out)
            self.assertIn("no timeline 'nope' (have: seg)", out)
            code, out = run_cli(["shot", "timeline", "--root", str(root), "--list"])
            self.assertEqual(code, 0, out)
            self.assertIn("timeline seg | 5 frames @ 30 fps", out)
            code, out = run_cli(["shot", "timeline", "--name", "seg",
                                 "--root", str(root), "--dry-run"])
            self.assertEqual(code, 0, out)
            self.assertIn("resolved entry (dry run)", out)
            self.assertIn("--write-movie", out)
            self.assertFalse((root / "_logs").exists())

    def test_absent_and_bad_catalogs(self):
        with tempfile.TemporaryDirectory() as td_:
            root = Path(td_) / "tree"
            root.mkdir()
            (root / "project.godot").write_text("; fake\n", encoding="utf-8")
            code, out = run_cli(["shot", "timeline", "--name", "seg", "--root", str(root)])
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT INFO", out)
            self.assertIn("this tree has none", out)
            root = self._tree(td_, {"timelines": {"seg": {"args": []}}})
            code, out = run_cli(["shot", "timeline", "--name", "seg", "--root", str(root)])
            self.assertEqual(code, 1, out)
            self.assertIn('no "frames"', out)


if __name__ == "__main__":
    unittest.main()
