from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import base64
import io
import tempfile
import unittest
from pathlib import Path
from fakebin import executable_form
from gameright.core import cli
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from gameright.godot_shot import flows as shot_flows
from shot2kit import solid, write_png


class CaptureArgvTests(unittest.TestCase):
    def test_flow_header_scene_passes_through(self):
        # A flow header's scene reaches the protocol argument
        # unchanged, like a capture's: flow files are the tree's
        # own data, and the tree's driver resolves its own names.
        cfg = shot_flows._cfg_from_flow({"scene": "arena"})
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-scene=arena", argv)

    def test_flow_header_show_reaches_the_protocol(self):
        # A flow header's "show" rides _cfg_from_flow into the
        # protocol argument (#231), like hud does; no header
        # value keeps the hidden default.
        cfg = shot_flows._cfg_from_flow({"show": 1})
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-show=1", argv)
        cfg = shot_flows._cfg_from_flow({})
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-show=0", argv)

    def test_movie_texts_dpr_args(self):
        cfg = protocol.ShotConfig(movie="/tmp/raw/f.png", texts=True, dpr=1.5)
        argv = protocol.capture_argv(Path("/game"), "godot", Path("/tmp/o.png"), cfg)
        self.assertIn("--write-movie", argv)
        self.assertLess(argv.index("--write-movie"), argv.index("--path"))
        self.assertIn("--gameright-shot-texts=1", argv)
        self.assertIn("--gameright-shot-dpr=1.5", argv)

    def test_movie_run_carries_the_movie_flag(self):
        # #389: a movie run tells the driver it is a movie, so the
        # driver keeps the scenario scene as the tree's current
        # scene for the recording (the movie maker records the root
        # viewport; a scene reparented into a capture SubViewport
        # stops being current_scene and current_scene-keyed game
        # systems never engage). A stills run carries no flag and
        # keeps the capture mount.
        cfg = protocol.ShotConfig(movie="/tmp/raw/f.png")
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertIn("--gameright-shot-movie=1", argv)
        cfg = protocol.ShotConfig(scene="camp")
        argv = protocol.capture_argv("godot", Path("/game"), Path("/tmp/o.png"), cfg)
        self.assertNotIn("--gameright-shot-movie=1", argv)


class AbsentRefPreflightTests(unittest.TestCase):
    """#232: a project.godot entry (autoload, enabled editor plugin)
    whose file is not in the tree fails every shot verdict on its
    engine ERROR lines, with no hint at the cause — the fresh-clone
    shape, where an addon is fetched by the project's own setup and
    never committed. The preflight names each missing path before
    the run; the run still proceeds."""

    PROJECT = (
        "; Engine configuration file.\n"
        "\n"
        "[autoload]\n"
        "\n"
        'App="*res://scripts/app.gd"\n'
        '_mcp_game_helper="*res://addons/godot_ai/runtime/game_helper.gd"\n'
        "\n"
        "[editor_plugins]\n"
        "\n"
        'enabled=PackedStringArray("res://addons/godot_ai/plugin.cfg")\n'
    )

    def _tree(self, td, project_text, present=()):
        root = Path(td)
        (root / "project.godot").write_text(project_text, encoding="utf-8")
        for rel in present:
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("; present\n", encoding="utf-8")
        return root

    def test_present_autoload_and_plugin_stay_silent(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.PROJECT, present=(
                "scripts/app.gd",
                "addons/godot_ai/runtime/game_helper.gd",
                "addons/godot_ai/plugin.cfg",
            ))
            self.assertEqual(_absent_ref_notes(root), [])

    def test_absent_autoload_is_named_with_its_path(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.PROJECT, present=("scripts/app.gd",))
            notes = _absent_ref_notes(root)
            autoload_notes = [n for n in notes if "autoload" in n]
            self.assertEqual(len(autoload_notes), 1)
            self.assertIn("_mcp_game_helper", autoload_notes[0])
            self.assertIn("res://addons/godot_ai/runtime/game_helper.gd",
                          autoload_notes[0])
            self.assertIn("not in this tree", autoload_notes[0])
            plugin_notes = [n for n in notes if "editor plugin" in n]
            self.assertEqual(len(plugin_notes), 1)
            self.assertIn("res://addons/godot_ai/plugin.cfg", plugin_notes[0])

    def test_no_autoload_section_is_silent(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, "; fake project\n\n[application]\n")
            self.assertEqual(_absent_ref_notes(root), [])
            (root / "project.godot").unlink()
            self.assertEqual(_absent_ref_notes(root), [])

    def test_commented_out_entry_is_not_a_declaration(self):
        from gameright.godot_shot.driver import _absent_ref_notes

        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td, '[autoload]\n\n;_mcp_game_helper="*res://gone.gd"\n')
            self.assertEqual(_absent_ref_notes(root), [])

    def test_capture_prints_the_note_before_the_run_and_proceeds(self):
        stream = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, self.PROJECT, present=(
                "scripts/app.gd", "addons/godot_ai/plugin.cfg"))
            png = write_png(root / "seed.png", solid(32, 32))
            blob = base64.b64encode(png.read_bytes()).decode("ascii")
            fake = root / "fake-godot.py"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import base64, sys\n"
                "from pathlib import Path\n"
                f"BLOB = {blob!r}\n"
                "out = None\n"
                "for arg in sys.argv[1:]:\n"
                "    if arg.startswith('--gameright-shot-out='):\n"
                "        out = arg.split('=', 1)[1]\n"
                "if out:\n"
                "    Path(out).parent.mkdir(parents=True, exist_ok=True)\n"
                "    Path(out).write_bytes(base64.b64decode(BLOB))\n"
                "    print('SHOT: fake capture')\n",
                encoding="utf-8")
            fake.chmod(0o755)
            code = cli.main(
                ["shot", "capture", "--root", str(root),
                 "--godot", str(executable_form(fake)), "--no-pixels"], stream=stream)
            out = stream.getvalue()
            # The run proceeded and its verdict stands on its own
            # output (the fake prints no error, so it passes) — the
            # note is information, not a refusal.
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("preflight: project.godot declares autoload "
                          "_mcp_game_helper", out)
            self.assertLess(out.index("preflight:"), out.index("png:"))
