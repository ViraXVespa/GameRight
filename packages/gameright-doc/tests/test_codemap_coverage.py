from codemapkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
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
from codemapkit import EMPTY_MAP, PKG_FILES, PKG_MAP, PKG_MAP_DROPPED, PKG_MAP_DROPPED_B, TreeCase, make_package_tree, make_tree


class ExactCoverageTests(unittest.TestCase):
    """Issue #147: UNMAPPED coverage is exact-path. On a package
    tree every package repeats the same basenames, so the old
    basename/stem coverage reported a map with listings dropped
    as fully mapped (DD's 189-file proof: 189/189 with two gone)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_complete_package_map_passes(self):
        make_package_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], len(PKG_FILES))
        self.assertEqual(found.fields["mapped"], len(PKG_FILES))

    def test_dropped_same_basename_listings_are_unmapped(self):
        make_package_tree(self.root, map_text=PKG_MAP_DROPPED)
        found = build_check(self.root)
        self.assertEqual(found.fields["unmapped"], 2)
        self.assertEqual(found.fields["mapped"], len(PKG_FILES) - 2)
        unmapped_lines = [line for line in found.lines if line.startswith("UNMAPPED")]
        self.assertEqual(
            unmapped_lines,
            ["UNMAPPED src/pkg_b/cli.py", "UNMAPPED src/pkg_c/__init__.py"],
        )

    def test_dropped_listing_in_a_claimed_folder_is_a_note(self):
        # Issue #1007: PkgB's row still lists files in src/pkg_b,
        # so the dropped cli.py is the landing sync's derivable
        # input — a regeneration note, and the check passes.
        make_package_tree(self.root, map_text=PKG_MAP_DROPPED_B)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertEqual(found.fields["unplaceable"], 0)
        self.assertTrue(any(line.startswith("note:") for line in found.lines))

    def test_dropped_listing_emptying_a_folder_fails(self):
        # Issue #1007, re-judging the #147 fixture's other half:
        # PkgC's dropped __init__.py was its row's only file in
        # src/pkg_c, so the folder stands claimed by no row while
        # the row reads "No live files" over live code. No landing
        # sync can derive that file's place — its row is authored
        # or the check fails, like a duplicate.
        make_package_tree(self.root, map_text=PKG_MAP_DROPPED)
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["unplaceable"], 1)
        self.assertTrue(
            any(line.startswith("next: UNMAPPED") for line in found.lines),
            found.lines,
        )

    def test_a_system_with_no_row_fails(self):
        # Issue #1007: a whole package the map does not name —
        # the gameright-signal case at fixture scale. Its files
        # are unmapped and unplaceable, and the check fails.
        map_text = PKG_MAP.replace(
            "| PkgC | `src/pkg_c/__init__.py` |\n", "")
        make_package_tree(self.root, map_text=map_text)
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["rows"], 2)
        self.assertEqual(found.fields["unplaceable"], 1)
        self.assertIn("UNMAPPED src/pkg_c/__init__.py", found.lines)

    def test_empty_map_fails_over_live_scripts(self):
        # A map with no rows claims no folder: the scripts in
        # subfolders are unplaceable (the ones sitting in the
        # scripts/ root itself stay upkeep), and a PASS would be
        # vacuous in the other direction — the first row is
        # hand-authored.
        make_tree(self.root, map_text=EMPTY_MAP)
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["unplaceable"], 2)

    def test_a_same_basename_listing_elsewhere_does_not_cover(self):
        rows = parse_rows(PKG_MAP_DROPPED)
        self.assertTrue(file_is_mapped("src/pkg_a/cli.py", rows))
        self.assertTrue(file_is_mapped("src/pkg_a/__init__.py", rows))
        self.assertFalse(file_is_mapped("src/pkg_b/cli.py", rows))
        self.assertFalse(file_is_mapped("src/pkg_c/__init__.py", rows))

    def test_listed_python_does_not_cover_a_same_stem_gdscript(self):
        # The stem half of matches() crossed languages: a listed
        # store.py stem-matched a live store.gd. Exact coverage
        # keeps the two apart.
        make_package_tree(
            self.root,
            map_text=(
                "# Live code map\n\n| System | Live files |\n"
                "|--------|------------|\n| Store | `src/store.py` |\n"
            ),
            files=(),
        )
        (self.root / "src").mkdir(parents=True, exist_ok=True)
        (self.root / "src" / "store.py").write_text(
            "def main():\n    pass\n", encoding="utf-8")
        (self.root / "src" / "store.gd").write_text(
            "extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], 2)
        self.assertEqual(found.fields["mapped"], 1)
        self.assertIn("UNMAPPED src/store.gd", found.lines)


class RowTests(TreeCase):
    def test_row_by_full_path(self):
        found = build_row(self.root, "scripts/beta/beta_run.gd")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["matches"], 1)
        self.assertIn("system: Beta", found.lines)

    def test_row_by_system_name_and_by_stem(self):
        self.assertEqual(build_row(self.root, "Alpha").fields["matches"], 1)
        by_stem = build_row(self.root, "alpha_hud")
        self.assertEqual(by_stem.status, "PASS")
        self.assertIn("system: Alpha", by_stem.lines)

    def test_unknown_needle_fails_no_row(self):
        found = build_row(self.root, "scripts/nope.gd")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("NO_ROW", found.lines)

    def test_ambiguous_system_name_fails_with_candidates(self):
        make_tree(
            self.root,
            map_text=(
                "| System | Live files |\n|---|---|\n"
                "| Debug | `scripts/a.gd` |\n| Debug tools | `scripts/b.gd` |\n"
            ),
            scripts=("scripts/a.gd", "scripts/b.gd"),
        )
        found = build_row(self.root, "Deb")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("Debug tools" in line for line in found.lines))

    def test_empty_needle_is_info(self):
        found = build_row(self.root, "")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)
