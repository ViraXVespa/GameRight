from shipkit import *  # noqa: F401,F403
from pathlib import Path
import fixtures  # noqa: E402
from gameright.godot.ship import (
    _version_label,
    build_mips,
    build_ship_check,
    parse_preset_details,
    parse_presets,
    publish_notes,
    run_export,
    run_export_content,
    run_export_itch,
    stamp_export,
)
from test_ship_itch import ITCH_FAKE_GODOT, TemplatesCase, make_itch_tree
from test_ship_postexport import make_export_dir
from test_ship_export import make_project


class ShipCheckTests(TemplatesCase):
    def test_itch_tree_ready(self):
        exe = make_itch_tree(self.root)
        with self.templates_env():
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["target"], "itch")
        self.assertEqual(found.fields["version"], "0.2.0")

    def test_itch_tree_missing_templates_fails_and_says_so(self):
        exe = make_itch_tree(self.root)
        with self.templates_env(install=False):
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn("export templates", "\n".join(found.lines))

    def test_itch_tree_missing_channel_fails_and_says_so(self):
        exe = make_itch_tree(
            self.root,
            routes='ship:\n  target: itch\n  preset: "Windows Desktop"\n',
        )
        with self.templates_env():
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "FAIL")
        self.assertIn("channel", "\n".join(found.lines))

    def test_unknown_configured_preset_fails_and_says_so(self):
        exe = make_itch_tree(
            self.root,
            routes="ship:\n  target: itch\n  preset: Nope\n  channel: windows\n",
        )
        with self.templates_env():
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "FAIL")
        self.assertIn("Nope", "\n".join(found.lines))

    def test_every_problem_is_listed_not_just_the_first(self):
        exe = make_itch_tree(
            self.root,
            routes="ship:\n  target: itch\n  preset: Nope\n  channel: windows\n",
        )
        with self.templates_env(install=False):
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 2)

    def test_pages_default_tree_ready(self):
        exe = make_project(self.root, ITCH_FAKE_GODOT)
        with self.templates_env():
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["target"], "pages")
        self.assertEqual(found.fields["version"], "1.2.3")

    def test_pages_tree_with_declared_music_missing_fails(self):
        exe = make_project(self.root, ITCH_FAKE_GODOT)
        # The declaration (written by make_music_tree) names a file
        # the tree no longer carries.
        (self.root / "assets" / "audio" / "music_hub.wav").unlink()
        with self.templates_env():
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("music_hub.wav" in line for line in found.lines), found.lines
        )

    def test_not_a_project_is_info(self):
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)


class TargetRefusalTests(TemplatesCase):
    def test_postexport_refuses_on_an_itch_tree(self):
        make_itch_tree(self.root)
        out = make_export_dir(self.root)
        code, text = fixtures.run_cli(
            ["ship", "postexport", str(out), "--root", str(self.root)],
            Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 1)
        self.assertIn("itch", text)
        self.assertFalse((out / "build_id.txt").exists())

    def test_notes_refuses_on_an_itch_tree(self):
        make_itch_tree(self.root)
        code, text = fixtures.run_cli(["ship", "notes", "--root", str(self.root)], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 1)
        self.assertIn("itch", text)
        self.assertFalse((self.root / "site").exists())

    def test_export_dispatches_to_the_itch_path(self):
        exe = make_itch_tree(self.root)
        with self.templates_env():
            code, text = fixtures.run_cli(
                [
                    "ship", "export",
                    "--root", str(self.root),
                    "--godot", str(exe),
                    "--zip",
                ],
                Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertTrue(
            (self.root / "build" / "TestGame-0.2.0-windows.zip").is_file()
        )

    def test_check_command_passes_a_ready_itch_tree(self):
        exe = make_itch_tree(self.root)
        with self.templates_env():
            code, text = fixtures.run_cli(
                ["ship", "check", "--root", str(self.root), "--godot", str(exe)],
                Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("ship target: itch", text)
