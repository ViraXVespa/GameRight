from codemapkit import *  # noqa: F401,F403
from gameright.doc.codemap import (
    CLUSTER_SHAPES,
    add_path,
    build_check,
    build_patch,
    build_row,
    build_sweep,
    duplicate_rows,
    file_is_mapped,
    find_system,
    listed_file_paths,
    live_code,
    matches,
    parse_cm_rows,
    parse_rows,
    remove_path,
    rename_path,
    row_paths,
)
from codemapkit import EMPTY_MAP, MAP, TreeCase


class PatchTests(TreeCase):
    def test_add_joins_the_folder_run_and_writes(self):
        found = build_patch(self.root, "Alpha", ["scripts/alpha_new.gd"], [], [])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(found.fields["added"], 1)
        self.assertIn("`scripts/alpha_util.gd`, `alpha_new.gd`", self.map_text())

    def test_add_by_unique_prefix_system(self):
        found = build_patch(self.root, "Alp", ["scripts/alpha_new.gd"], [], [])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["system"], "Alpha")

    def test_dry_run_changes_nothing_on_disk(self):
        before = (self.root / "design" / "code-map.md").read_bytes()
        found = build_patch(self.root, "Alpha", ["scripts/alpha_new.gd"], [], [], dry_run=True)
        self.assertEqual(found.fields["changed"], 1)
        self.assertTrue(found.fields["dry_run"])
        self.assertEqual((self.root / "design" / "code-map.md").read_bytes(), before)
        self.assertTrue(any("dry run" in line for line in found.lines))

    def test_add_already_listed_skips_without_change(self):
        found = build_patch(self.root, "Alpha", ["scripts/alpha.gd"], [], [])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["skipped"], 1)
        self.assertEqual(found.fields["changed"], 0)

    def test_remove_unlisted_fails(self):
        found = build_patch(self.root, "Alpha", [], ["scripts/ghost.gd"], [])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_remove_and_rename_together(self):
        found = build_patch(
            self.root,
            "Beta",
            [],
            ["scripts/beta/beta_run.gd"],
            ["scripts/beta.gd=scripts/beta_main.gd"],
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["removed"], 1)
        self.assertEqual(found.fields["renamed"], 1)
        text = self.map_text()
        self.assertIn("`scripts/beta_main.gd`", text)
        self.assertNotIn("beta_run", text)

    def test_bad_rename_spec_fails(self):
        found = build_patch(self.root, "Beta", [], [], ["no-equals-here"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_no_ops_fails(self):
        found = build_patch(self.root, "Beta", [], [], [])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-ops")

    def test_add_escaping_path_refused_and_map_untouched(self):
        # Round-13 audit F10: --add accepted tree-escaping and
        # absolute paths into the map. They refuse at write time
        # and nothing is written.
        before = (self.root / "design" / "code-map.md").read_bytes()
        for bad in ("../../etc/evil.gd", "/etc/passwd", "scripts/../../evil.gd",
                    "C:/evil.gd", "scripts/.git/evil.gd"):
            found = build_patch(self.root, "Alpha", [bad], [], [])
            self.assertEqual(found.status, "FAIL", bad)
            self.assertEqual(found.fields["error"], "unlistable-path", bad)
        self.assertEqual((self.root / "design" / "code-map.md").read_bytes(), before)

    def test_rename_to_escaping_path_refused(self):
        before = (self.root / "design" / "code-map.md").read_bytes()
        found = build_patch(
            self.root, "Beta", [], [], ["scripts/beta.gd=../../evil.gd"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unlistable-path")
        self.assertEqual((self.root / "design" / "code-map.md").read_bytes(), before)

    def test_add_dotdot_that_stays_inside_is_fine(self):
        # Control: a ".." that never climbs out of the tree is a
        # normal relative path and still lists.
        found = build_patch(self.root, "Alpha", ["scripts/sub/../alpha_new.gd"], [], [])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["added"], 1)

    def test_unknown_system_fails_with_choices(self):
        found = build_patch(self.root, "Zeta", ["scripts/z.gd"], [], [])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-system")
        self.assertTrue(any("Alpha" in line for line in found.lines))
        # The non-empty refusal keeps its shape: the systems list is
        # meaningful there and still renders (issue #585).
        self.assertTrue(any(
            line.startswith("systems:") and "Beta" in line
            for line in found.lines))

    def test_unknown_system_on_empty_map_names_the_empty_map(self):
        # Issue #585 (trace G): on an empty map the refusal rendered
        # a bare `systems: ` — an empty list as evidence. It now
        # names the empty map and the remedy; the error is unchanged.
        (self.root / "design" / "code-map.md").write_text(
            EMPTY_MAP, encoding="utf-8")
        found = build_patch(self.root, "Player", ["scripts/player.gd"], [], [])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-system")
        body = "\n".join(found.lines)
        self.assertIn("the code map has no rows", body)
        self.assertIn("Author the first row by hand", body)
        self.assertFalse(any(
            line.strip() == "systems:" for line in found.lines))

    def test_patch_preserves_bom_and_crlf(self):
        path = self.root / "design" / "code-map.md"
        raw = MAP.replace("\n", "\r\n").encode("utf-8")
        path.write_bytes(b"\xef\xbb\xbf" + raw)
        found = build_patch(self.root, "Beta", ["scripts/beta_new.gd"], [], [])
        self.assertEqual(found.status, "PASS")
        out = path.read_bytes()
        self.assertTrue(out.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(out.count(b"\n"), out.count(b"\r\n"))
        self.assertIn(b"beta_new.gd", out)
