from shipkit import *  # noqa: F401,F403
import json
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
from test_ship_postexport import make_music_tree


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
