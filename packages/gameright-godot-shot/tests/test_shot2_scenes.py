from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import base64
import json
import tempfile
import unittest
from pathlib import Path
from fakebin import executable_form
from gameright.godot_shot import flows as shot_flows
from shot2kit import _RunCliMixin, solid, write_png


class SceneDeclarationTests(_RunCliMixin, unittest.TestCase):
    """`shot capture`'s scenes are the tree's declaration in
    tools/data/scenes.json (#207): a declaring tree's vocabulary is
    enforced before any launch, an undeclaring tree accepts any
    name, passed through verbatim (#239)."""

    def _tree(self, td, scenes=None):
        root = Path(td)
        (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
        if scenes is not None:
            path = root / "tools" / "data" / "scenes.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"scenes": scenes}), encoding="utf-8")
        return root

    def _fake_godot(self, folder):
        png = write_png(folder / "seed.png", solid(32, 32))
        blob = base64.b64encode(png.read_bytes()).decode("ascii")
        script = folder / "fake-godot.py"
        script.write_text(
            "#!/usr/bin/env python3\n"
            "import base64, sys\n"
            "from pathlib import Path\n"
            f"BLOB = {blob!r}\n"
            "out = scene = None\n"
            "for arg in sys.argv[1:]:\n"
            "    if arg.startswith('--gameright-shot-out='):\n"
            "        out = arg.split('=', 1)[1]\n"
            "    elif arg.startswith('--gameright-shot-scene='):\n"
            "        scene = arg.split('=', 1)[1]\n"
            "if out:\n"
            "    Path(out).parent.mkdir(parents=True, exist_ok=True)\n"
            "    Path(out).write_bytes(base64.b64decode(BLOB))\n"
            "    Path(out + '.scene').write_text(scene or '', encoding='utf-8')\n"
            "    print('SHOT: fake capture')\n",
            encoding="utf-8")
        script.chmod(0o755)
        return executable_form(script)

    def _capture(self, root, fake, *extra):
        return self.run_cli(
            ["shot", "capture", "--root", str(root),
             "--godot", str(fake), "--no-pixels", *extra])

    def test_load_scenes_shapes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            scenes, err = shot_flows.load_scenes(root)
            self.assertIsNone(scenes)
            self.assertEqual(err, "")
            path = root / "tools" / "data" / "scenes.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"scenes": [
                {"name": "arena"}, {"name": "lobby", "flag": "menu"}]}),
                encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertEqual(err, "")
            self.assertEqual(scenes, [("arena", ""), ("lobby", "menu")])
            path.write_text(json.dumps({"scenes": [
                {"name": "arena"}, {"name": "arena"}]}), encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertIsNone(scenes)
            self.assertIn("declared twice", err)
            path.write_text(json.dumps({"scenes": [{"flag": "menu"}]}),
                            encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertIsNone(scenes)
            self.assertIn('"name" is None', err)
            path.write_text(json.dumps({"scenes": []}), encoding="utf-8")
            scenes, err = shot_flows.load_scenes(root)
            self.assertEqual((scenes, err), ([], ""))

    def test_undeclared_scene_refuses_before_launch(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, [{"name": "arena"},
                                    {"name": "lobby", "flag": "menu"}])
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "dungeon")
            self.assertEqual(code, 1)
            self.assertIn("is not declared in tools/data/scenes.json", out)
            self.assertIn("arena, lobby", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertNotIn("Traceback", out)
            self.assertFalse((root / "_logs").exists())

    def test_declared_scene_captures_with_its_flag(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, [{"name": "arena"},
                                    {"name": "lobby", "flag": "menu"}])
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "lobby")
            self.assertEqual(code, 0, out)
            self.assertIn("# shot capture: scene=lobby", out)
            self.assertIn("RESULT PASS", out)
            sidecar = root / "_logs" / "shots" / "lobby-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "menu")

    def test_no_scene_asked_shoots_the_first_declared(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, [{"name": "arena"},
                                    {"name": "lobby", "flag": "menu"}])
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake)
            self.assertEqual(code, 0, out)
            self.assertIn("# shot capture: scene=arena", out)
            sidecar = root / "_logs" / "shots" / "arena-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "arena")

    def test_broken_scenes_file_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            path = root / "tools" / "data" / "scenes.json"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"\xff\xfe\x00\x01")
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "arena")
            self.assertEqual(code, 1)
            self.assertIn("tools/data/scenes.json is not readable JSON", out)
            self.assertIn("RESULT FAIL found=0", out)
            self.assertFalse((root / "_logs").exists())

    def test_undeclaring_tree_accepts_any_name(self):
        # No scenes.json: any name is accepted and passed to the
        # driver verbatim — GameRight maps no name to another.
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td)
            fake = self._fake_godot(root)
            code, out = self._capture(root, fake, "--scene", "hub")
            self.assertEqual(code, 0, out)
            sidecar = root / "_logs" / "shots" / "hub-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "hub")
            code, out = self._capture(root, fake, "--scene", "arena")
            self.assertEqual(code, 0, out)
            sidecar = root / "_logs" / "shots" / "arena-s42-f1.png.scene"
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "arena")
