from __future__ import annotations
import base64
import json
import unittest
from fakebin import executable_form
import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from gameright.core import cli
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record








def solid(w: int, h: int, rgba=(200, 30, 30, 255)) -> pngimg.Image:
    return pngimg.Image(w, h, bytes(rgba) * (w * h))


def write_png(path: Path, image: pngimg.Image) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(path, image)
    return path


class _RunCliMixin:
    """The one shared copy of the in-process CLI runner (F-007); the
    four classes below used to redefine this identical method each."""

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream)
        return code, stream.getvalue()


class MovieCutGateCase(_RunCliMixin, unittest.TestCase):
    """The movie cut gate (#230, #233): a refused cut reports the
    verdict's real reasons and the marks' true state — never a
    missed end mark that was reached — and names the raw frames it
    kept; --lenient cuts over a failed verdict when the end mark
    was reached, labelled, and still refuses when it was not."""

    DATA = {
        "movies": {"intro": {"scenario": "at-camp", "about": "walk in",
                             "width": 16, "height": 16, "fps": 30}},
        "scenarios": {"at-camp": {"scene": "camp", "steps": []}},
        "views": {}, "sets": {},
    }
    ERROR_LINE = ("ERROR: Failed to instantiate an autoload, "
                  "can't load from path: res://addons/godot_ai/helper.gd")
    MARKS = ["SHOT: mark name=start frame=0", "SHOT: mark name=end frame=4"]

    def _tree(self, td):
        root = Path(td) / "tree"
        (root / "tools" / "data").mkdir(parents=True)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        (root / "tools" / "data" / "movies.json").write_text(
            json.dumps(self.DATA), encoding="utf-8")
        return root

    def _fake_godot(self, folder, *, marks, errors=(), plain=()):
        png = write_png(folder / "seed.png", solid(64, 64))
        blob = base64.b64encode(png.read_bytes()).decode("ascii")
        prints = "".join(f"    print({ln!r})\n" for ln in [*plain, *marks, *errors])
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOB = {blob!r}\n"
            "argv = sys.argv[1:]\n"
            "if '--write-movie' not in argv:\n"
            "    sys.exit(0)  # the import pass: nothing to record\n"
            "stem = Path(argv[argv.index('--write-movie') + 1])\n"
            "out = None\n"
            "for arg in argv:\n"
            "    if arg.startswith('--gameright-shot-out='):\n"
            "        out = Path(arg.split('=', 1)[1])\n"
            "stem.parent.mkdir(parents=True, exist_ok=True)\n"
            "for i in range(5):\n"
            "    (stem.parent / ('f%08d.png' % i)).write_bytes(base64.b64decode(BLOB))\n"
            "if out:\n"
            "    out.parent.mkdir(parents=True, exist_ok=True)\n"
            "    out.write_bytes(base64.b64decode(BLOB))\n"
            + prints,
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _movie(self, root, fake, *extra):
        return self.run_cli(
            ["shot", "movie", "--name", "intro", "--root", str(root),
             "--godot", str(fake), "--out", str(root / "clip.mp4"), *extra])


class CliDispatch2Case(_RunCliMixin, unittest.TestCase):

    def _textsize_project(self, td: str, cfg=None, *, cover: dict = None,
                          texts_name="01-main.texts.json",
                          rows=None) -> tuple[Path, Path]:
        import test_shot2_textsize as _test_shot2_textsize
        # One builder for the textsize project trees (#426): pass a
        # full cfg (a dict, a raw string, or None) to write it
        # verbatim, or pass cover= to compose the standard CFG with
        # that cover map — the two shapes the tests need, one
        # implementation, one run-dir construction.
        if cover is not None:
            if cfg is not None:
                raise ValueError("pass either a full cfg or cover=, not both")
            cfg = dict(_test_shot2_textsize.TextsizeTests.CFG, flows=["flow1"], cover=cover)
        root = Path(td) / "proj"
        data = root / "tools" / "data"
        (data / "shot-flows").mkdir(parents=True)
        (data / "text-size.json").write_text(
            cfg if isinstance(cfg, str) else json.dumps(cfg), encoding="utf-8")
        (data / "shot-flows" / "flow1.json").write_text(json.dumps(
            {"name": "flow1", "scene": "main",
             "steps": [{"op": "shot", "name": "main"}]}), encoding="utf-8")
        run_dir = Path(td) / "run" / "css" / "flow1"
        run_dir.mkdir(parents=True)
        if rows is None:
            rows = [{"text": "Play", "px": 16, "path": "/root/Play"},
                    {"text": "Tiny", "px": 8, "path": "/root/Tiny"}]
        (run_dir / texts_name).write_text(json.dumps(rows), encoding="utf-8")
        (run_dir / "01-main.cover.json").write_text(json.dumps(
            {"vp": [400, 800], "rects": [[0, 0, 200, 112]]}), encoding="utf-8")
        return root, Path(td) / "run"

    def _assert_textsize_refused(self, td: str, cfg, *needles: str):
        # Round-17 audit F1: this helper used to pin exit 0 /
        # RESULT INFO for config and cover refusals (the rounds-13/15
        # deliberate leave); a named config that fails validation is
        # a refusal, so the verdict is FAIL + exit 1 now, like this
        # command's unreadable-config refusal.
        root, run = self._textsize_project(td, cfg)
        code, out = self.run_cli(
            ["shot", "textsize", "--root", str(root), "--from-dir", str(run)])
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out)
        for needle in needles:
            self.assertIn(needle, out)
        self.assertIn("RESULT FAIL found=0", out)
