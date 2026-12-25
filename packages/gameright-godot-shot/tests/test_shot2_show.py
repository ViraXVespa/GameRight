from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import base64
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from fakebin import executable_form
from gameright.core import platformfact
from unittest import mock
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from shot2kit import _RunCliMixin, solid, write_png


FAKE_REVIEWER = """#!/usr/bin/env python3
from pathlib import Path
Path("report.md").write_text("Looks right.\\n\\nVERDICT: PASS\\n")
"""


FAKE_REVIEWER_DIR = """#!/usr/bin/env python3
import sys
from pathlib import Path
(Path(sys.argv[1]) / "report.md").write_text("Looks right.\\n\\nVERDICT: PASS\\n")
"""
class ShowTests(unittest.TestCase):
    def test_split_item(self):
        self.assertEqual(images.show_split_item("a/b.png"), ("a/b.png", ""))
        self.assertEqual(images.show_split_item("a/b.png=The gate"), ("a/b.png", "The gate"))
        self.assertEqual(images.show_split_item("weird=name"), ("weird=name", ""))

    def test_sanitize(self):
        self.assertEqual(images.show_sanitize("My Ask!"), "My-Ask")
        self.assertEqual(images.show_sanitize("..."), "sheet")

    def test_parse_groups_flow_grouping(self):
        groups = images.show_parse_groups(
            ["_logs/shot-flow/gate/01-a.png", "_logs/shot-flow/gate/02-b.png",
             "other/c.png"], [])
        names = [n for n, _m in groups]
        self.assertEqual(names, ["gate", "other"])
        self.assertEqual(len(groups[0][1]), 2)

    def test_build_show_stages_sheets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            a = write_png(root / "pics" / "a.png", solid(10, 10))
            b = write_png(root / "pics" / "b.png", solid(10, 10, (0, 200, 0, 255)))
            groups = images.show_parse_groups([str(a), str(b)], [])
            found = images.build_show(root, groups, "ask", open_first=False)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["sheets"], 1)
            folder = root / "_logs" / "prove-view" / "ask"
            self.assertEqual(len(list(folder.glob("*.png"))), 1)

    def test_build_show_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            groups = images.show_parse_groups([str(Path(td) / "nope.png")], [])
            found = images.build_show(Path(td), groups, "ask", open_first=False)
            self.assertEqual(found.status, "FAIL")


class ShowFlagTests(_RunCliMixin, unittest.TestCase):
    """`--show` reaches the game as `--gameright-shot-show=`
    (#231): capture and movie both carry it, the default stays
    hidden (0), and a movie catalog entry can declare it — the
    supported way to record through a shot host that hides the
    game in an uncontained viewport, whose root viewport the
    movie maker would otherwise record black."""

    def _tree(self, td, movies=None):
        root = Path(td)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        if movies is not None:
            path = root / "tools" / "data" / "movies.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(movies), encoding="utf-8")
        return root

    def _fake_godot(self, folder):
        # Records the show value it was launched with in
        # <root>/show-seen.txt; serves a still for --gameright-shot-out=
        # and, for a --write-movie stem, three frames plus the marks.
        png = write_png(folder / "seed.png", solid(64, 64))
        blob = base64.b64encode(png.read_bytes()).decode("ascii")
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOB = {blob!r}\n"
            "root = out = stem = None\n"
            "show = None\n"
            "args = sys.argv[1:]\n"
            "for i, arg in enumerate(args):\n"
            "    if arg == '--path':\n"
            "        root = Path(args[i + 1])\n"
            "    elif arg.startswith('--gameright-shot-out='):\n"
            "        out = arg.split('=', 1)[1]\n"
            "    elif arg.startswith('--gameright-shot-show='):\n"
            "        show = arg.split('=', 1)[1]\n"
            "    elif arg == '--write-movie':\n"
            "        stem = Path(args[i + 1])\n"
            "if show is not None and root is not None:\n"
            "    (root / 'show-seen.txt').write_text(show, encoding='utf-8')\n"
            "if out:\n"
            "    Path(out).parent.mkdir(parents=True, exist_ok=True)\n"
            "    Path(out).write_bytes(base64.b64decode(BLOB))\n"
            "    print('SHOT: fake capture')\n"
            "if stem is not None:\n"
            "    stem.parent.mkdir(parents=True, exist_ok=True)\n"
            "    for n in range(3):\n"
            "        p = stem.parent / ('f%08d.png' % n)\n"
            "        p.write_bytes(base64.b64decode(BLOB))\n"
            "    print('SHOT: mark name=start frame=0')\n"
            "    print('SHOT: mark name=end frame=2')\n",
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _seen(self, root):
        return (root / "show-seen.txt").read_text(encoding="utf-8")

    def test_capture_show_reaches_the_game(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root)
            code, out = self.run_cli(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(fake), "--no-pixels"])
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "0")
            code, out = self.run_cli(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(fake), "--no-pixels", "--show", "1"])
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "1")

    def test_capture_bad_show_refuses_before_launch(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root)
            code, out = self.run_cli(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(fake), "--no-pixels", "--show", "2"])
            self.assertEqual(code, 1)
            self.assertIn("Bad --show: 2 is not 0 or 1", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertFalse((root / "show-seen.txt").exists())

    CATALOG = {
        "scenarios": {"walk": {"scene": "dungeon", "steps": []}},
        "movies": {"clip": {"scenario": "walk", "width": 64, "height": 64,
                            "fps": 30, "timeline": []}},
    }

    def _movie(self, root, fake, *extra):
        return self.run_cli(
            ["shot", "movie", "--name", "clip", "--root", str(root),
             "--godot", str(fake), "--keep-raw", *extra])

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_movie_show_default_catalog_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.CATALOG)
            fake = self._fake_godot(root)
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertEqual(self._seen(root), "0")
            code, out = self._movie(root, fake, "--show", "1")
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "1")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_movie_catalog_show_and_cli_override(self):
        catalog = json.loads(json.dumps(self.CATALOG))
        catalog["movies"]["clip"]["show"] = 1
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, catalog)
            fake = self._fake_godot(root)
            code, out = self._movie(root, fake)
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "1")
            code, out = self._movie(root, fake, "--show", "0")
            self.assertEqual(code, 0, out)
            self.assertEqual(self._seen(root), "0")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_movie_bad_show_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.CATALOG)
            fake = self._fake_godot(root)
            code, out = self._movie(root, fake, "--show", "7")
            self.assertEqual(code, 1)
            self.assertIn("Bad --show: 7 is not 0 or 1", out)
            self.assertFalse((root / "show-seen.txt").exists())
