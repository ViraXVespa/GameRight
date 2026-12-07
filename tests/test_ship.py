"""Ship tests: graphs model + pages, hash, mips, postexport, notes, export."""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wdbtools import cli
from wdbtools.ship import (
    assign_group,
    build_graphs,
    build_hash,
    build_mips,
    game_hash,
    import_graph,
    parse_gdhealth,
    parse_presets,
    parse_tools_routes,
    publish_notes,
    run_export,
    script_edges,
    stamp_export,
)

GDHEALTH_TOML = """
# fixture config
[discovery]
include = ["**/*.gd"]
exclude = ["addons/**"]

[groups]
combat = ["scripts/combat/**", "!scripts/combat/enemy/**"]
enemies = ["scripts/combat/enemy/**"]
ui = ["scripts/ui/**"]
"""

PROJECT_GODOT = """; fixture project
config_version=5

[autoload]

App="*res://scripts/app.gd"

[application]
config/name="Fixture"
"""

APP_GD = """extends Node

const Axe = preload("res://scripts/combat/axe.gd")

func go():
\tApp.ping()
"""

AXE_GD = """class_name Axe
extends Node

func swing():
\tpass
"""

ENEMY_GD = """extends "res://scripts/combat/axe.gd"

func hunt():
\tvar axe = Axe.new()
"""

UI_GD = """extends Control

func show_axe():
\tvar data = load("res://scripts/combat/axe.gd")
"""

CODE_MAP = """# Tools code map

| System | Live files |
|---|---|
| tools_build | `tools/release.py`, `tools/lib/build.py` |
| tools_lookup | `tools/find.py` |
"""


def make_game_tree(root: Path) -> Path:
    (root / "gdhealth.toml").write_text(GDHEALTH_TOML, encoding="utf-8")
    (root / "project.godot").write_text(PROJECT_GODOT, encoding="utf-8")
    files = {
        "scripts/app.gd": APP_GD,
        "scripts/combat/axe.gd": AXE_GD,
        "scripts/combat/enemy/enemy.gd": ENEMY_GD,
        "scripts/ui/panel.gd": UI_GD,
        "addons/skip.gd": "extends Node\n",
    }
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    tools = {
        "tools/release.py": "import lib.build\n",
        "tools/find.py": "import os\n",
        "tools/lib/build.py": "import find\n",
    }
    for rel, text in tools.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "tools-code-map.md").write_text(CODE_MAP, encoding="utf-8")
    return root


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class GdhealthTests(unittest.TestCase):
    def test_parse_and_assign(self):
        include, exclude, groups = parse_gdhealth(GDHEALTH_TOML)
        self.assertEqual(include, ["**/*.gd"])
        self.assertEqual(exclude, ["addons/**"])
        self.assertEqual(assign_group("scripts/combat/axe.gd", groups), "combat")
        # The ! carve-out sends the enemy subtree to enemies, which is
        # also the first alphabetical claimant once combat declines.
        self.assertEqual(assign_group("scripts/combat/enemy/enemy.gd", groups), "enemies")
        self.assertEqual(assign_group("scripts/ui/panel.gd", groups), "ui")
        self.assertEqual(assign_group("scripts/other.gd", groups), "ungrouped")


class EdgeTests(unittest.TestCase):
    def test_kinds_and_dedup(self):
        texts = {
            "scripts/app.gd": APP_GD,
            "scripts/combat/axe.gd": AXE_GD,
            "scripts/combat/enemy/enemy.gd": ENEMY_GD,
            "scripts/ui/panel.gd": UI_GD,
        }
        edges = script_edges(texts, {"App": "scripts/app.gd"})
        kinds = {(e["from"], e["to"], e["kind"]) for e in edges}
        self.assertIn(("scripts/app.gd", "scripts/combat/axe.gd", "preload"), kinds)
        self.assertIn(
            ("scripts/combat/enemy/enemy.gd", "scripts/combat/axe.gd", "extends"), kinds
        )
        self.assertIn(
            ("scripts/combat/enemy/enemy.gd", "scripts/combat/axe.gd", "class"), kinds
        )
        self.assertIn(("scripts/ui/panel.gd", "scripts/combat/axe.gd", "load"), kinds)
        # app.gd uses its own autoload name — no self edge.
        self.assertNotIn(("scripts/app.gd", "scripts/app.gd", "autoload"), kinds)
        # Each (from, to, kind) appears once even if referenced twice.
        self.assertEqual(len(edges), len(kinds))


class GraphsTests(TreeCase):
    def test_bundle_written(self):
        make_game_tree(self.root)
        out = self.root / "bundle"
        found = build_graphs(self.root, out)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["game_files"], 4)  # addons/ excluded
        self.assertEqual(found.fields["groups"], 4)  # combat, enemies, ui, ungrouped(app)
        payload = json.loads((out / "game" / "graph.json").read_text(encoding="utf-8"))
        by_id = {f["id"]: f["group"] for f in payload["files"]}
        self.assertEqual(by_id["scripts/combat/axe.gd"], "combat")
        self.assertEqual(by_id["scripts/combat/enemy/enemy.gd"], "enemies")
        game_html = (out / "game.html").read_text(encoding="utf-8")
        self.assertIn("4 files · 4 groups ·", game_html)
        self.assertIn("cross-group dependencies", game_html)
        tools_html = (out / "tools.html").read_text(encoding="utf-8")
        self.assertIn("Tools route map", tools_html)
        tools_json = json.loads((out / "tools.json").read_text(encoding="utf-8"))
        self.assertEqual(tools_json["release.py"], ["lib.build"])
        self.assertTrue((out / "index.html").is_file())

    def test_no_sources_is_info(self):
        found = build_graphs(self.root, self.root / "bundle")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)

    def test_missing_root_is_info(self):
        found = build_graphs(self.root / "nope", self.root / "bundle")
        self.assertEqual(found.status, "INFO")


class RouteTests(TreeCase):
    def test_problems_reported(self):
        make_game_tree(self.root)
        # An unrouted live file and a dupe claim.
        (self.root / "tools" / "stray.py").write_text("import os\n", encoding="utf-8")
        parsed = parse_tools_routes(self.root)
        self.assertIsNotNone(parsed)
        _routes, _route_of, problems = parsed
        self.assertTrue(any("stray.py" in p for p in problems))

    def test_import_graph_unique_resolution(self):
        make_game_tree(self.root)
        graph = import_graph(self.root / "tools")
        self.assertEqual(graph["release.py"], ["lib/build.py"])
        self.assertEqual(graph["lib/build.py"], ["find.py"])
        self.assertEqual(graph["find.py"], [])  # os is stdlib, not in the tree


class HashTests(TreeCase):
    def _tree(self) -> Path:
        (self.root / "scripts" / "data").mkdir(parents=True)
        (self.root / "scripts" / "a.gd").write_text("extends Node\n", encoding="utf-8")
        (self.root / "project.godot").write_text(PROJECT_GODOT, encoding="utf-8")
        (self.root / "scripts" / "data" / "version.json").write_text(
            '{"label": "0.1.0"}', encoding="utf-8"
        )
        return self.root

    def test_stable_and_sensitive(self):
        self._tree()
        digest1, count1 = game_hash(self.root)
        digest2, _ = game_hash(self.root)
        self.assertEqual(digest1, digest2)
        self.assertEqual(count1, 2)
        # The baked notes file never moves the hash.
        (self.root / "scripts" / "data" / "version.json").write_text(
            '{"label": "9.9.9"}', encoding="utf-8"
        )
        self.assertEqual(game_hash(self.root)[0], digest1)
        # A game file does.
        (self.root / "scripts" / "a.gd").write_text("extends Node2\n", encoding="utf-8")
        self.assertNotEqual(game_hash(self.root)[0], digest1)

    def test_empty_tree(self):
        found = build_hash(self.root, None)
        self.assertEqual(found.fields["files"], 0)
        self.assertEqual(found.fields["found"], 0)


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
    for rel in ("assets/audio/music_dungeon.mp3", "assets/audio/music_hub.wav"):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"music-bytes")
    data = root / "scripts" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "version.json").write_text('{"label": "1.2.3"}', encoding="utf-8")
    return root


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

    def test_missing_music_fails_without_stamping(self):
        out = make_export_dir(self.root)  # no music in this tree
        found = stamp_export(out, self.root)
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

    def test_missing_jsons_write_empty_objects(self):
        site = self.root / "site"
        found = publish_notes(self.root, site)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            json.loads((site / "data" / "version.json").read_text(encoding="utf-8")), {}
        )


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
    return exe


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
        # The mips flip and the autoload strip were both undone.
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
        # Side effects still restored on failure.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "sprites" / "x.png.import").read_text(),
        )


class CliTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "wdb-logs")
        return code, stream.getvalue()

    def test_ship_about_lists_commands(self):
        code, out = self.run_cli(["ship", "about"])
        self.assertEqual(code, 0)
        for name in ("graphs", "hash", "mips", "export", "postexport", "notes"):
            self.assertIn(f"ship {name}", out)

    def test_graphs_dispatch(self):
        make_game_tree(self.root)
        code, out = self.run_cli(
            ["ship", "graphs", "--root", str(self.root), "--out", "bundle"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertTrue((self.root / "bundle" / "game.html").is_file())

    def test_hash_dispatch(self):
        make_game_tree(self.root)
        code, out = self.run_cli(["ship", "hash", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("game_hash=", out.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
