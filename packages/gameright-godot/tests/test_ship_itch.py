from shipkit import *  # noqa: F401,F403
import json
import os
import sys
import zipfile
from pathlib import Path
from unittest import mock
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
from gameright.godot.shipengine import export_templates_dir
from test_ship_export import PRESETS
from shipkit import TreeCase


ITCH_FAKE_GODOT = """#!/usr/bin/env python3
import sys
from pathlib import Path

args = sys.argv[1:]
if "--version" in args:
    print("4.7.2.stable.official.test")
    sys.exit(0)
if "--import" in args:
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    target = Path(args[-1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"exe-bytes")
    (target.with_suffix(".pck")).write_bytes(b"pck-bytes")
    sys.exit(0)
sys.exit(3)
"""


ITCH_FAKE_GODOT_NO_PCK = ITCH_FAKE_GODOT.replace(
    '    (target.with_suffix(".pck")).write_bytes(b"pck-bytes")\n', ""
)


ITCH_FAKE_GODOT_SILENT = ITCH_FAKE_GODOT.replace(
    '    target.write_bytes(b"exe-bytes")\n'
    '    (target.with_suffix(".pck")).write_bytes(b"pck-bytes")\n',
    "    pass\n",
)


ITCH_PRESETS = """[preset.0]

name="Windows Desktop"
platform="Windows Desktop"
export_path="build/game-windows/Game.exe"

[preset.0.options]

binary_format/embed_pck=false
"""


ITCH_PRESETS_EMBED = ITCH_PRESETS.replace("embed_pck=false", "embed_pck=true")


ITCH_PRESETS_NO_PATH = ITCH_PRESETS.replace(
    'export_path="build/game-windows/Game.exe"\n', ""
)


ITCH_ROUTES = (
    'ship:\n  target: itch\n  preset: "Windows Desktop"\n  channel: windows\n'
)


def make_itch_tree(
    root: Path,
    *,
    routes: str = ITCH_ROUTES,
    presets: str = ITCH_PRESETS,
    godot_text: str = ITCH_FAKE_GODOT,
    version: str = "stamped",
) -> Path:
    (root / "project.godot").write_text(
        '[application]\n\nconfig/name="Test Game"\n', encoding="utf-8"
    )
    (root / "export_presets.cfg").write_text(presets, encoding="utf-8")
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "routes.yaml").write_text(routes, encoding="utf-8")
    if version == "stamped":
        (root / "version.json").write_text(
            '{"version": "0.2.0"}\n', encoding="utf-8"
        )
    elif version == "derived":
        (root / "version.json").write_text(
            '{"version": "0.0.0"}\n', encoding="utf-8"
        )
        (root / "CHANGELOG.md").write_text(
            "# Changelog\n\n## 0.1.0 — 2026-12-01\n\n- The first release.\n",
            encoding="utf-8",
        )
        unreleased = root / "changelog" / "unreleased"
        unreleased.mkdir(parents=True)
        (unreleased / "0.1.1-feat.md").write_text(
            "bump: patch\nship: yes\n\nA change.\n", encoding="utf-8"
        )
    exe = root / "fake_godot.py"
    exe.write_text(godot_text, encoding="utf-8")
    exe.chmod(0o755)
    return executable_form(exe)


class TemplatesCase(TreeCase):
    """The export-templates install lives where the platform's
    Godot keeps it (issues #946, #2371): point the platform's
    variables at the fixture tree and lay the marker down there
    (or deliberately not)."""

    def templates_folder(self, version: str):
        base = self.root / "templates-home"
        env = {"APPDATA": str(base), "XDG_DATA_HOME": str(base)}
        if sys.platform == "darwin":
            env["HOME"] = str(base)
        with mock.patch.dict(os.environ, env):
            folder = export_templates_dir(version)
        folder.mkdir(parents=True, exist_ok=True)
        return folder, mock.patch.dict(os.environ, env)

    def templates_env(self, install: bool = True):
        folder, patch = self.templates_folder("4.7.2.stable")
        if install:
            (folder / "version.txt").write_text("4.7.2.stable\n", encoding="utf-8")
        return patch


class PresetDetailsTests(TreeCase):
    def test_details_from_the_game_shape(self):
        details = parse_preset_details(ITCH_PRESETS)
        self.assertEqual(len(details), 1)
        self.assertEqual(details[0]["name"], "Windows Desktop")
        self.assertEqual(details[0]["platform"], "Windows Desktop")
        self.assertEqual(details[0]["export_path"], "build/game-windows/Game.exe")
        self.assertIs(details[0]["embed_pck"], False)

    def test_web_preset_has_no_export_path_or_embed(self):
        details = parse_preset_details(PRESETS)
        self.assertEqual(details[0]["name"], "Web")
        self.assertEqual(details[0]["export_path"], "")
        self.assertIsNone(details[0]["embed_pck"])


class ItchExportTests(TemplatesCase):
    def test_stamped_run_with_zip(self):
        exe = make_itch_tree(self.root)
        with self.templates_env():
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
                zip_it=True,
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["version"], "0.2.0")
        out_dir = self.root / "build" / "game-windows"
        self.assertTrue((out_dir / "Game.exe").is_file())
        self.assertTrue((out_dir / "Game.pck").is_file())
        stamp = json.loads((out_dir / "version.json").read_text(encoding="utf-8"))
        self.assertEqual(stamp["version"], "0.2.0")
        self.assertEqual(stamp["channel"], "windows")
        zip_path = self.root / "build" / "TestGame-0.2.0-windows.zip"
        self.assertTrue(zip_path.is_file())
        with zipfile.ZipFile(zip_path) as zf:
            self.assertEqual(
                sorted(zf.namelist()), ["Game.exe", "Game.pck", "version.json"]
            )
        joined = "\n".join(found.lines)
        self.assertIn("release time", joined)
        self.assertIn("Windows Desktop", joined)

    def test_derived_version_when_version_json_is_a_placeholder(self):
        exe = make_itch_tree(self.root, version="derived")
        with self.templates_env():
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
                zip_it=True,
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["version"], "0.1.1")
        self.assertTrue(
            (self.root / "build" / "TestGame-0.1.1-windows.zip").is_file()
        )

    def test_missing_templates_refuse_before_exporting(self):
        exe = make_itch_tree(self.root)
        with self.templates_env(install=False):
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "export-templates")
        self.assertIn("export templates", "\n".join(found.lines))
        self.assertFalse((self.root / "build" / "game-windows" / "Game.exe").exists())

    def test_unknown_preset_is_info(self):
        exe = make_itch_tree(self.root)
        with self.templates_env():
            found = run_export_itch(
                self.root, godot=str(exe), preset="Nope", channel="windows"
            )
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)

    def test_preset_without_export_path_fails(self):
        exe = make_itch_tree(self.root, presets=ITCH_PRESETS_NO_PATH)
        with self.templates_env():
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "preset-export-path")

    def test_embedded_pck_needs_no_sidecar(self):
        exe = make_itch_tree(
            self.root, presets=ITCH_PRESETS_EMBED, godot_text=ITCH_FAKE_GODOT_NO_PCK
        )
        with self.templates_env():
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse((self.root / "build" / "game-windows" / "Game.pck").exists())

    def test_silent_export_fails_verification(self):
        exe = make_itch_tree(self.root, godot_text=ITCH_FAKE_GODOT_SILENT)
        with self.templates_env():
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "verify-artifacts")
