"""Ship tests: mips, postexport, notes, export, ship targets."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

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

class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


TEXTURE_OFF = """[remap]
importer="texture"
type="CompressedTexture2D"

[params]
compress/mode=0
mipmaps/generate=false
"""

TEXTURE_NO_FLAG = """[remap]
importer="texture"

[params]
compress/mode=0

[deps]
source_file="res://assets/sprites/x.png"
"""

NON_TEXTURE = """[remap]
importer="scene"

[params]
mipmaps/generate=false
"""


class MipsTests(TreeCase):
    def _tree(self) -> Path:
        folder = self.root / "assets" / "sprites"
        folder.mkdir(parents=True)
        (folder / "off.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        (folder / "noflag.png.import").write_text(TEXTURE_NO_FLAG, encoding="utf-8")
        (folder / "scene.import").write_text(NON_TEXTURE, encoding="utf-8")
        ui = self.root / "assets" / "ui"
        ui.mkdir(parents=True)
        (ui / "ignored.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        return self.root

    def test_check_fails_then_write_passes(self):
        self._tree()
        found = build_mips(self.root, check_only=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["flipped"], 1)
        self.assertEqual(found.fields["inserted"], 1)
        # Check mode wrote nothing.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "sprites" / "off.png.import").read_text(),
        )
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.status, "PASS")
        off = (self.root / "assets" / "sprites" / "off.png.import").read_text()
        self.assertIn("mipmaps/generate=true", off)
        noflag = (self.root / "assets" / "sprites" / "noflag.png.import").read_text()
        # Inserted inside [params], before the [deps] section.
        self.assertLess(noflag.index("mipmaps/generate=true"), noflag.index("[deps]"))
        # UI imports are never touched.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "ui" / "ignored.png.import").read_text(),
        )
        found = build_mips(self.root, check_only=True)
        self.assertEqual(found.status, "PASS")

    def test_no_imports_is_info(self):
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.fields["found"], 0)

    def test_mips_dispatches_check_then_write(self):
        # Issue #310: the command itself, not only build_mips — the
        # guard's id list was the only test naming `ship mips`.
        self._tree()
        logs = Path(self._tmp.name) / "wdb-logs"
        code, out = fixtures.run_cli(
            ["ship", "mips", "--root", str(self.root), "--check"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT FAIL", out)
        code, out = fixtures.run_cli(["ship", "mips", "--root", str(self.root)], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn(
            "mipmaps/generate=true",
            (self.root / "assets" / "sprites" / "off.png.import").read_text(),
        )

    def test_undeclared_output_names_the_default_folders(self):
        self._tree()
        found = build_mips(self.root, check_only=True)
        self.assertTrue(
            any(
                "assets/sprites" in line and "the defaults" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_declared_mip_dirs_replace_the_defaults_wholesale(self):
        # A tree declaring its own folders: only those are flipped;
        # the default folders are not consulted at all.
        textures = self.root / "assets" / "textures"
        textures.mkdir(parents=True)
        (textures / "rock.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        sprites = self.root / "assets" / "sprites"
        sprites.mkdir(parents=True)
        (sprites / "hero.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        declare_ship(
            self.root, "ship:\n  mip_dirs: [assets/textures]\n"
        )
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["files"], 1)
        self.assertIn(
            "mipmaps/generate=true", (textures / "rock.png.import").read_text()
        )
        self.assertIn(
            "mipmaps/generate=false", (sprites / "hero.png.import").read_text()
        )
        self.assertTrue(
            any("declared as mip_dirs" in line for line in found.lines),
            found.lines,
        )

    def test_broken_ship_section_fails_mips_plainly(self):
        self._tree()
        declare_ship(self.root, "ship:\n  mip_dirs: assets/sprites\n")
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "ship-config")


EXPORT_HTML = (
    "<html><head>\n"
    '<script src="index.js"></script>\n'
    "</head><body></body></html>\n"
)
SERVICE_WORKER = 'const CACHE_NAME = "GODOT-abc";\nconsole.log("sw");\n'


def make_export_dir(root: Path) -> Path:
    out = root / "export"
    out.mkdir(parents=True)
    (out / "index.html").write_text(EXPORT_HTML, encoding="utf-8")
    (out / "index.pck").write_bytes(b"fake-pck")
    (out / "index.service.worker.js").write_text(SERVICE_WORKER, encoding="utf-8")
    return out


def make_music_tree(root: Path) -> Path:
    """A demo-shaped tree: the two music files, declared as the
    tree's ship music — the declaration is how the demo/WDB trees
    keep the behaviour they have always had."""
    for rel in ("assets/audio/music_dungeon.mp3", "assets/audio/music_hub.wav"):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"music-bytes")
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "routes.yaml").write_text(
        "ship:\n  target: pages\n  music:\n"
        "    - assets/audio/music_dungeon.mp3\n"
        "    - assets/audio/music_hub.wav\n",
        encoding="utf-8",
    )
    data = root / "scripts" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "version.json").write_text('{"label": "1.2.3"}', encoding="utf-8")
    return root


def declare_ship(root: Path, section: str) -> None:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "routes.yaml").write_text(section, encoding="utf-8")


class PostexportTests(TreeCase):
    def test_stamp(self):
        make_music_tree(self.root)
        out = make_export_dir(self.root)
        found = stamp_export(out, self.root)
        self.assertEqual(found.status, "PASS")
        expected = hashlib.sha256()
        expected.update(b"index.pck")
        expected.update(b"fake-pck")
        build_id = expected.hexdigest()[:16]
        self.assertEqual(found.fields["build_id"], build_id)
        self.assertEqual((out / "build_id.txt").read_text().strip(), build_id)
        html_text = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"index.js?v={build_id}", html_text)
        self.assertIn(f'window.__wdbBuildId="{build_id}"', html_text)
        self.assertIn("data/notes.js", html_text)
        sw = (out / "index.service.worker.js").read_text(encoding="utf-8")
        self.assertIn(f"WDB_{build_id}", sw)
        self.assertTrue(sw.startswith("self.addEventListener('fetch'"))
        self.assertTrue((out / "music" / "music_dungeon.mp3").is_file())

    def test_declared_but_missing_music_fails_without_stamping(self):
        # The tree declares music it does not carry: a defect, FAIL.
        declare_ship(
            self.root,
            "ship:\n  music: [assets/audio/music_dungeon.mp3]\n",
        )
        out = make_export_dir(self.root)  # no music files in this tree
        found = stamp_export(out, self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["missing_music"], 1)
        self.assertFalse((out / "build_id.txt").exists())

    def test_undeclared_tree_stamps_with_no_music(self):
        # No declaration, no music files: the stamp proceeds, copies
        # nothing, and says so — the tree owes no particular files.
        out = make_export_dir(self.root)
        found = stamp_export(out, self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["music_files"], 0)
        self.assertTrue((out / "build_id.txt").exists())
        self.assertFalse((out / "music").exists())
        self.assertTrue(
            any("declares no ship music" in line for line in found.lines),
            found.lines,
        )

    def test_declared_own_music_is_copied(self):
        theme = self.root / "assets" / "audio" / "theme.ogg"
        theme.parent.mkdir(parents=True)
        theme.write_bytes(b"theme-bytes")
        declare_ship(self.root, "ship:\n  music: [assets/audio/theme.ogg]\n")
        out = make_export_dir(self.root)
        found = stamp_export(out, self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["music_files"], 1)
        self.assertEqual((out / "music" / "theme.ogg").read_bytes(), b"theme-bytes")

    def test_explicit_music_overrides_the_declaration(self):
        # An explicit list (the --music shape) is honoured as named,
        # and a missing file in it FAILs the same way.
        out = make_export_dir(self.root)
        found = stamp_export(out, self.root, music=("assets/audio/none.mp3",))
        self.assertEqual(found.status, "FAIL")
        self.assertFalse((out / "build_id.txt").exists())

    def test_notes_only(self):
        out = make_export_dir(self.root)
        found = stamp_export(out, self.root, notes_only=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn("data/notes.js", (out / "index.html").read_text(encoding="utf-8"))
        self.assertFalse((out / "build_id.txt").exists())

    def test_missing_dir_is_info(self):
        found = stamp_export(self.root / "nope", self.root)
        self.assertEqual(found.status, "INFO")


class NotesTests(TreeCase):
    def test_publish(self):
        make_music_tree(self.root)
        data = self.root / "scripts" / "data"
        (data / "changelog.json").write_text(
            '{"entries": [{"v": 1}, {"v": 2}]}', encoding="utf-8"
        )
        site = self.root / "site"
        found = publish_notes(self.root, site)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["label"], "1.2.3")
        self.assertEqual(found.fields["entries"], 2)
        notes_js = (site / "data" / "notes.js").read_text(encoding="utf-8")
        self.assertTrue(notes_js.startswith("window.__wdbNotes = "))
        version = json.loads((site / "data" / "version.json").read_text(encoding="utf-8"))
        self.assertEqual(version["label"], "1.2.3")

    def test_publish_site_through_a_file_fails_plainly(self):
        # Round-12 audit F1: --site under an existing file died in
        # the data folder's mkdir as a raw FileExistsError
        # traceback with no RESULT line.
        blocker = self.root / "blocker"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        found = publish_notes(self.root, blocker / "site")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("could not be published", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))

    def test_missing_jsons_write_empty_objects(self):
        site = self.root / "site"
        found = publish_notes(self.root, site)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            json.loads((site / "data" / "version.json").read_text(encoding="utf-8")), {}
        )
        self.assertTrue(any("was missing in the game tree" in line for line in found.lines))

    def test_corrupt_json_is_called_unreadable_not_missing(self):
        data = self.root / "scripts" / "data"
        data.mkdir(parents=True)
        (data / "version.json").write_text("{bad", encoding="utf-8")
        (data / "changelog.json").write_text('{"entries": []}', encoding="utf-8")
        site = self.root / "site"
        found = publish_notes(self.root, site)
        self.assertEqual(found.status, "PASS")
        note = next(line for line in found.lines if "version.json" in line and line.startswith("note:"))
        self.assertIn("could not be read in the game tree", note)
        self.assertNotIn("missing", note)
        self.assertEqual(
            json.loads((site / "data" / "version.json").read_text(encoding="utf-8")), {}
        )

    def test_non_utf8_json_is_called_unreadable_not_a_traceback(self):
        data = self.root / "scripts" / "data"
        data.mkdir(parents=True)
        (data / "version.json").write_bytes(b"\xff\xfe{}")
        site = self.root / "site"
        found = publish_notes(self.root, site)
        self.assertEqual(found.status, "PASS")
        note = next(line for line in found.lines if "version.json" in line and line.startswith("note:"))
        self.assertIn("could not be read in the game tree", note)

    def test_empty_object_json_is_called_empty(self):
        data = self.root / "scripts" / "data"
        data.mkdir(parents=True)
        (data / "version.json").write_text("{}", encoding="utf-8")
        (data / "changelog.json").write_text('{"entries": []}', encoding="utf-8")
        site = self.root / "site"
        found = publish_notes(self.root, site)
        self.assertEqual(found.status, "PASS")
        note = next(line for line in found.lines if "version.json" in line and line.startswith("note:"))
        self.assertIn("was empty in the game tree", note)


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


FAKE_GODOT_BLOCKING = """#!/usr/bin/env python3
import sys, time
from pathlib import Path

args = sys.argv[1:]
if "--import" in args:
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    Path(MARKER).write_text("started", encoding="utf-8")
    time.sleep(60)
    sys.exit(0)
sys.exit(3)
"""

FAKE_GODOT_DELETE_SIDECAR = """#!/usr/bin/env python3
import sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[args.index("--path") + 1])
if "--import" in args:
    (root / "assets" / "sprites" / "x.png.import").unlink()
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    target = Path(args[-1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("<html><head></head><body></body></html>", encoding="utf-8")
    (target.parent / "index.pck").write_bytes(b"pck")
    sys.exit(0)
sys.exit(3)
"""

FAKE_GODOT_DELETE_PROJECT = """#!/usr/bin/env python3
import sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[args.index("--path") + 1])
if "--import" in args:
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    (root / "project.godot").unlink()
    target = Path(args[-1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("<html><head></head><body></body></html>", encoding="utf-8")
    (target.parent / "index.pck").write_bytes(b"pck")
    sys.exit(0)
sys.exit(3)
"""

_EXPORT_DRIVER = """
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[4])
sys.path.insert(0, sys.argv[5])
from gameright.godot.ship import run_export

found = run_export(Path(sys.argv[1]), Path(sys.argv[2]), godot=sys.argv[3])
print(found.status)
"""


class ExportAtomicityTests(TreeCase):
    """Issue #302: the export is failure-atomic. Its steps write in
    a scratch copy of the tree, so a failed or killed export leaves
    the user's tree byte-unchanged — the guarantee the old
    snapshot-and-restore discipline could not keep (a hard kill
    outran the restore, a sidecar deleted mid-flight was never
    restored, and the restore itself could raise)."""

    def _harness(self) -> Path:
        harness = Path(tempfile.mkdtemp(prefix="export-atomicity-"))
        self.addCleanup(shutil.rmtree, harness, ignore_errors=True)
        return harness

    def _tree_bytes(self) -> dict[str, bytes]:
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted(self.root.rglob("*"))
            if path.is_file()
        }

    def test_sidecar_deleted_mid_flight_leaves_tree_unchanged(self):
        exe = make_project(self.root, FAKE_GODOT_DELETE_SIDECAR)
        before = self._tree_bytes()
        found = run_export(self.root, self._harness() / "out", godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self._tree_bytes(), before)

    def test_project_deleted_mid_flight_leaves_tree_unchanged(self):
        exe = make_project(self.root, FAKE_GODOT_DELETE_PROJECT)
        before = self._tree_bytes()
        found = run_export(self.root, self._harness() / "out", godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self._tree_bytes(), before)

    def test_killed_export_leaves_tree_byte_unchanged(self):
        harness = self._harness()
        marker = harness / "export-started"
        exe = make_project(
            self.root, FAKE_GODOT_BLOCKING.replace("MARKER", repr(str(marker)))
        )
        driver = harness / "driver.py"
        driver.write_text(_EXPORT_DRIVER, encoding="utf-8")
        godot_src = str(Path(__file__).resolve().parents[1] / "src")
        core_src = str(Path(__file__).resolve().parents[2] / "gameright-core" / "src")
        before = self._tree_bytes()
        proc = subprocess.Popen(
            [
                sys.executable,
                str(driver),
                str(self.root),
                str(harness / "out"),
                str(exe),
                godot_src,
                core_src,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.time() + 60
            while not marker.is_file():
                if proc.poll() is not None:
                    out = proc.stdout.read() if proc.stdout else ""
                    self.fail(f"export ended before its export step:\n{out}")
                if time.time() > deadline:
                    self.fail("the export step never started (no marker in 60s)")
                time.sleep(0.05)
            # The export step is running: the mips flip and the
            # autoload strip have already happened — in the scratch
            # copy, not in this tree. Kill hard; nothing may change.
            proc.kill()
            proc.wait()
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        self.assertEqual(self._tree_bytes(), before)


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
    Godot keeps it — %APPDATA%\\Godot on Windows, XDG_DATA_HOME/godot
    elsewhere (issue #946); point the platform's own variable at
    the fixture tree and lay the marker down (or deliberately not)."""

    def templates_env(self, install: bool = True):
        if os.name == "nt":
            base = self.root / "appdata"
            folder = base / "Godot" / "export_templates" / "4.7.2.stable"
            env = {"APPDATA": str(base)}
        else:
            base = self.root / "xdg"
            folder = base / "godot" / "export_templates" / "4.7.2.stable"
            env = {"XDG_DATA_HOME": str(base)}
        folder.mkdir(parents=True, exist_ok=True)
        if install:
            (folder / "version.txt").write_text("4.7.2.stable\n", encoding="utf-8")
        return mock.patch.dict(os.environ, env)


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


CONTENT_ROUTES = "ship:\n  target: pages\n  source: site\n"

CONTENT_FILES = {
    "index.html": "<html><body>the showroom</body></html>\n",
    "style.css": "body { margin: 0; }\n",
    "departments/doc.html": "<html><body>doc</body></html>\n",
}


def make_content_tree(
    root: Path,
    *,
    routes: str | None = CONTENT_ROUTES,
    files: dict | None = None,
) -> Path:
    """A content tree: a routes.yaml declaring the site folder, and
    the folder itself. No project.godot anywhere — that is the
    point of the shape."""
    if routes is not None:
        design = root / "design"
        design.mkdir(parents=True, exist_ok=True)
        (design / "routes.yaml").write_text(routes, encoding="utf-8")
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    for rel, text in (CONTENT_FILES if files is None else files).items():
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return site


class ContentExportTests(TreeCase):
    def test_assembles_and_stamps(self):
        make_content_tree(self.root)
        out = self.root / "_out" / "web"
        found = run_export_content(self.root, out, source="site")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["files"], 3)
        for rel in CONTENT_FILES:
            self.assertEqual(
                (out / rel).read_text(encoding="utf-8"), CONTENT_FILES[rel]
            )
        build_id = (out / "build_id.txt").read_text(encoding="utf-8").strip()
        self.assertEqual(build_id, found.fields["build_id"])
        self.assertEqual(len(build_id), 16)
        self.assertTrue((out / ".nojekyll").is_file())
        # The source is an input, never a stamp target.
        self.assertFalse((self.root / "site" / "build_id.txt").exists())
        self.assertFalse((self.root / "site" / ".nojekyll").exists())

    def test_build_id_follows_the_content(self):
        make_content_tree(self.root)
        first = run_export_content(self.root, self.root / "a", source="site")
        second = run_export_content(self.root, self.root / "b", source="site")
        self.assertEqual(first.fields["build_id"], second.fields["build_id"])
        (self.root / "site" / "style.css").write_text(
            "body { margin: 1em; }\n", encoding="utf-8"
        )
        third = run_export_content(self.root, self.root / "c", source="site")
        self.assertNotEqual(first.fields["build_id"], third.fields["build_id"])

    def test_missing_source_fails_and_writes_nothing(self):
        make_content_tree(self.root)
        out = self.root / "_out" / "web"
        found = run_export_content(self.root, out, source="guide")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "content-source")
        self.assertIn("guide", "\n".join(found.lines))
        self.assertFalse(out.exists())

    def test_empty_source_fails(self):
        make_content_tree(self.root, files={})
        found = run_export_content(
            self.root, self.root / "_out" / "web", source="site"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no files", "\n".join(found.lines))

    def test_no_index_page_fails(self):
        make_content_tree(self.root, files={"style.css": "body {}\n"})
        found = run_export_content(
            self.root, self.root / "_out" / "web", source="site"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("index.html", "\n".join(found.lines))

    def test_publish_folder_overlapping_the_source_fails(self):
        site = make_content_tree(self.root)
        found = run_export_content(self.root, site, source="site")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "content-out")
        self.assertFalse((site / "build_id.txt").exists())


class ContentCheckTests(TreeCase):
    def test_declared_site_is_ready_without_any_godot_input(self):
        make_content_tree(self.root)
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["target"], "pages")
        self.assertEqual(found.fields["source"], "site")
        self.assertIn("content site", "\n".join(found.lines))

    def test_missing_source_fails_and_says_so(self):
        design = self.root / "design"
        design.mkdir(parents=True)
        (design / "routes.yaml").write_text(CONTENT_ROUTES, encoding="utf-8")
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)
        self.assertIn("site", "\n".join(found.lines))

    def test_broken_declaration_fails_and_says_so(self):
        make_content_tree(
            self.root,
            routes="ship:\n  target: pages\n  preset: Web\n  source: site\n",
        )
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("preset", "\n".join(found.lines))

    def test_site_folder_without_a_declaration_is_still_info(self):
        # The no-silent-defaults rule: a site-shaped folder in an
        # undeclared tree changes nothing — the tree is not a Godot
        # project and has no content declaration, so both commands
        # keep their pre-#154 verdicts.
        make_content_tree(self.root, routes=None)
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)
        exported = run_export(self.root, self.root / "_out" / "web")
        self.assertEqual(exported.status, "INFO")
        self.assertEqual(exported.fields["found"], 0)


class ContentCliTests(TreeCase):
    def test_export_dispatches_to_the_content_assembly(self):
        make_content_tree(self.root)
        code, text = fixtures.run_cli(["ship", "export", "--root", str(self.root)], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("content site", text)
        out = self.root / "_out" / "web"
        self.assertTrue((out / "index.html").is_file())
        self.assertTrue((out / "build_id.txt").is_file())

    def test_check_command_passes_a_content_tree(self):
        make_content_tree(self.root)
        code, text = fixtures.run_cli(["ship", "check", "--root", str(self.root)], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("content site", text)

    def test_debug_on_a_content_tree_is_info_and_exports_nothing(self):
        make_content_tree(self.root)
        code, text = fixtures.run_cli(
            ["ship", "export", "--root", str(self.root), "--debug",
             "--out", str(self.root / "scratch")],
            Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("content site", text)
        self.assertFalse((self.root / "scratch").exists())
        self.assertFalse((self.root / "_out").exists())


if __name__ == "__main__":
    unittest.main()
