from shipkit import *  # noqa: F401,F403
import os
import unittest
from pathlib import Path
import fixtures  # noqa: E402
from fakebin import executable_form  # noqa: E402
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
from test_ship_mips import TEXTURE_OFF
from shipkit import TreeCase
from test_ship_postexport import make_music_tree


FAKE_GODOT = """#!/usr/bin/env python3
import sys
from pathlib import Path

args = sys.argv[1:]
if "--import" in args:
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    target = Path(args[-1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("<html><head></head><body></body></html>", encoding="utf-8")
    (target.parent / "index.pck").write_bytes(b"pck")
    sys.exit(0)
sys.exit(3)
"""


FAKE_GODOT_FAIL_EXPORT = FAKE_GODOT.replace(
    '    (target.parent / "index.pck").write_bytes(b"pck")\n    sys.exit(0)',
    '    sys.exit(9)',
)


PRESETS = """[preset.0]

name="Web"
platform="Web"

[preset.0.options]
"""


IMPORT_OFF = TEXTURE_OFF


def make_project(root: Path, godot_text: str) -> Path:
    (root / "project.godot").write_text(
        '[autoload]\n\n_mcp_game_helper="*res://addons/x.gd"\nApp="*res://scripts/app.gd"\n',
        encoding="utf-8",
    )
    (root / "export_presets.cfg").write_text(PRESETS, encoding="utf-8")
    scripts = root / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "app.gd").write_text("extends Node\n", encoding="utf-8")
    sprites = root / "assets" / "sprites"
    sprites.mkdir(parents=True, exist_ok=True)
    (sprites / "x.png.import").write_text(IMPORT_OFF, encoding="utf-8")
    make_music_tree(root)
    exe = root / "fake_godot.py"
    exe.write_text(godot_text, encoding="utf-8")
    exe.chmod(0o755)
    return executable_form(exe)


class ExportTests(TreeCase):
    def test_parse_presets(self):
        self.assertEqual(parse_presets(PRESETS), ["Web"])

    def test_no_project_is_info(self):
        found = run_export(self.root, self.root / "out")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)

    def test_no_godot_is_info(self):
        make_project(self.root, FAKE_GODOT)
        found = run_export(self.root, self.root / "out", godot="/nonexistent/godot")
        self.assertEqual(found.status, "INFO")

    def test_full_run_restores_side_effects(self):
        exe = make_project(self.root, FAKE_GODOT)
        out = self.root / "webout"
        found = run_export(self.root, out, godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((out / "index.html").is_file())
        self.assertTrue((out / ".nojekyll").is_file())
        self.assertTrue((out / "build_id.txt").is_file())
        # The postexport step copied the tree's declared music in.
        self.assertTrue((out / "music" / "music_dungeon.mp3").is_file())
        # The mips flip and the autoload strip never landed here:
        # they happened in the export's scratch copy of the tree.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "sprites" / "x.png.import").read_text(),
        )
        self.assertIn(
            "_mcp_game_helper", (self.root / "project.godot").read_text()
        )

    def test_failed_export_is_fail_with_step(self):
        exe = make_project(self.root, FAKE_GODOT_FAIL_EXPORT)
        found = run_export(self.root, self.root / "webout", godot=str(exe))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "godot-export")
        # The tree is untouched on failure too.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "sprites" / "x.png.import").read_text(),
        )


class VersionLabelTests(TreeCase):
    def _write_version(self, payload: bytes):
        data = self.root / "scripts" / "data"
        data.mkdir(parents=True)
        (data / "version.json").write_bytes(payload)

    def test_label_read(self):
        self._write_version(b'{"label": "1.2.3"}')
        self.assertEqual(_version_label(self.root), "1.2.3")

    def test_missing_and_malformed_fall_back_to_dev(self):
        self.assertEqual(_version_label(self.root), "dev")
        self._write_version(b"{bad")
        self.assertEqual(_version_label(self.root), "dev")

    def test_non_utf8_falls_back_to_dev(self):
        self._write_version(b'\xff\xfe{"label": "x"}')
        self.assertEqual(_version_label(self.root), "dev")


class CliTests(TreeCase):
    def test_ship_about_lists_commands(self):
        code, out = fixtures.run_cli(["ship", "about"], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0)
        for name in ("mips", "export", "postexport", "notes"):
            self.assertIn(f"ship {name}", out)

    def test_notes_relative_root_writes_into_the_project_site(self):
        # The default site was computed as root / "site" and then, a
        # relative root making it non-absolute, joined to the root a
        # second time: driven from the parent folder, the notes
        # landed in proj1/proj1/site and the RESULT named that wrong
        # path. A relative --root must land them in proj1/site,
        # exactly as the absolute root does.
        parent = self.root / "parent"
        project = parent / "proj1"
        (project / "scripts" / "data").mkdir(parents=True)
        cwd = os.getcwd()
        os.chdir(parent)
        try:
            code, out = fixtures.run_cli(["ship", "notes", "--root", "proj1"], Path(self._tmp.name) / "wdb-logs")
        finally:
            os.chdir(cwd)
        self.assertEqual(code, 0, out)
        self.assertTrue((project / "site" / "data" / "notes.js").is_file())
        self.assertFalse((project / "proj1").exists())
        self.assertNotIn("proj1/proj1", out)

    def test_notes_absolute_root_default_site(self):
        project = self.root / "proj1"
        (project / "scripts" / "data").mkdir(parents=True)
        code, out = fixtures.run_cli(["ship", "notes", "--root", str(project)], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, out)
        self.assertTrue((project / "site" / "data" / "notes.js").is_file())

    def test_notes_explicit_relative_site_stays_root_relative(self):
        project = self.root / "proj1"
        (project / "scripts" / "data").mkdir(parents=True)
        code, out = fixtures.run_cli(
            ["ship", "notes", "--root", str(project), "--site", "elsewhere"],
            Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, out)
        self.assertTrue((project / "elsewhere" / "data" / "notes.js").is_file())
        self.assertFalse((project / "site").exists())


if __name__ == "__main__":
    unittest.main()
