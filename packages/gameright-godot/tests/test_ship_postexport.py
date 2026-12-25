from shipkit import *  # noqa: F401,F403
import hashlib
from pathlib import Path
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
from shipkit import TreeCase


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
