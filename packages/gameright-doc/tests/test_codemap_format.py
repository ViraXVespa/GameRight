from codemapkit import *  # noqa: F401,F403
import unittest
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
from codemapkit import MAP, SCRIPTS, TreeCase


class ParseTests(unittest.TestCase):
    def test_rows_start_at_the_system_header(self):
        text = "| Name | Files |\n|---|---|\n| Early | `x.gd` |\n" + MAP
        rows = parse_rows(text)
        self.assertEqual([r.system for r in rows], ["Alpha", "Beta", "Gamma"])

    def test_row_index_is_the_splitlines_line_number(self):
        rows = parse_rows(MAP)
        lines = MAP.splitlines()
        for row in rows:
            self.assertTrue(lines[row.index].startswith(f"| {row.system} |"))

    def test_bare_tick_resolves_against_last_folder_and_stays_bare(self):
        rows = parse_rows(MAP)
        alpha = rows[0]
        self.assertIn("scripts/alpha_hud.gd", alpha.listed)
        self.assertIn("alpha_hud.gd", alpha.listed)
        self.assertIn("scripts/alpha/", alpha.listed)

    def test_row_paths_of_a_cell(self):
        self.assertEqual(
            row_paths("`a/b.gd`, `c.gd`"),
            ["a/b.gd", "a/c.gd", "c.gd"],
        )


class MatchTests(unittest.TestCase):
    LISTED = ["scripts/world/hub.gd", "scripts/world/hub/hub_bench.gd", "bare.gd"]

    def test_full_suffix_basename_and_stem_all_match(self):
        self.assertTrue(matches("scripts/world/hub.gd", self.LISTED))
        self.assertTrue(matches("world/hub.gd", self.LISTED))
        self.assertTrue(matches("hub_bench.gd", self.LISTED))
        self.assertTrue(matches("hub_bench", self.LISTED))
        self.assertTrue(matches("bare", self.LISTED))

    def test_unrelated_names_do_not_match(self):
        self.assertFalse(matches("scripts/world/dungeon.gd", self.LISTED))
        self.assertFalse(matches("bench", self.LISTED))


class FindSystemTests(unittest.TestCase):
    ROWS = parse_rows(
        "| System | Live files |\n|---|---|\n"
        "| Debug | `a.gd` |\n| Debug tools | `b.gd` |\n| Dungeon | `c.gd` |\n"
    )

    def test_exact_beats_prefix(self):
        self.assertEqual(find_system(self.ROWS, "debug").system, "Debug")

    def test_unique_prefix_and_substring(self):
        self.assertEqual(find_system(self.ROWS, "dung").system, "Dungeon")
        self.assertEqual(find_system(self.ROWS, "ungeon").system, "Dungeon")

    def test_ambiguous_and_empty_return_none(self):
        self.assertIsNone(find_system(self.ROWS, "deb"))
        self.assertIsNone(find_system(self.ROWS, ""))
        self.assertIsNone(find_system(self.ROWS, "nope"))


class AddPathTests(unittest.TestCase):
    def test_already_listed_skips(self):
        live = "`scripts/a.gd`, `scripts/b.gd`"
        self.assertEqual(add_path(live, "scripts/b.gd"), (live, "scripts/b.gd", "skip"))
        self.assertEqual(add_path(live, "b.gd")[2], "skip")

    def test_second_file_in_a_folder_joins_with_plus_as_bare(self):
        new_live, token, action = add_path("`scripts/a.gd`", "scripts/b.gd")
        self.assertEqual((new_live, token, action), ("`scripts/a.gd` + `b.gd`", "b.gd", "added"))

    def test_later_file_in_a_folder_joins_with_comma(self):
        new_live, token, action = add_path("`scripts/a.gd` + `b.gd`", "scripts/c.gd")
        self.assertEqual(new_live, "`scripts/a.gd` + `b.gd`, `c.gd`")
        self.assertEqual((token, action), ("c.gd", "added"))

    def test_new_folder_appends_full_path_after_semicolon(self):
        new_live, token, action = add_path("`scripts/a.gd`", "tools/data/x.gd")
        self.assertEqual(new_live, "`scripts/a.gd`; `tools/data/x.gd`")
        self.assertEqual((token, action), ("tools/data/x.gd", "added"))

    def test_empty_cell_takes_the_full_path_with_no_separator(self):
        self.assertEqual(add_path("", "scripts/a.gd"), ("`scripts/a.gd`", "scripts/a.gd", "added"))


class RemovePathTests(unittest.TestCase):
    def test_remove_middle_drops_its_separator(self):
        live = "`scripts/a.gd`, `scripts/b.gd`, `scripts/c.gd`"
        self.assertEqual(
            remove_path(live, "scripts/b.gd"),
            ("`scripts/a.gd`, `scripts/c.gd`", "scripts/b.gd", "removed"),
        )

    def test_remove_helper_from_a_plus_pair_keeps_the_facade_clean(self):
        live = "`scripts/a.gd` + `a_hud.gd`, `scripts/b.gd`"
        new_live, resolved, action = remove_path(live, "a_hud.gd")
        self.assertEqual(new_live, "`scripts/a.gd`, `scripts/b.gd`")
        self.assertEqual((resolved, action), ("scripts/a_hud.gd", "removed"))

    def test_remove_first_of_a_plus_pair(self):
        live = "`scripts/a.gd` + `a_hud.gd`, `scripts/b.gd`"
        new_live, _resolved, action = remove_path(live, "scripts/a.gd")
        self.assertEqual(action, "removed")
        self.assertNotIn("a.gd", new_live.replace("a_hud.gd", ""))

    def test_not_listed_skips(self):
        live = "`scripts/a.gd`"
        self.assertEqual(remove_path(live, "scripts/z.gd"), (live, "scripts/z.gd", "skip"))


class RenamePathTests(unittest.TestCase):
    def test_bare_stays_bare(self):
        live = "`scripts/a.gd` + `a_hud.gd`"
        self.assertEqual(
            rename_path(live, "a_hud.gd", "a_hud2.gd"),
            ("`scripts/a.gd` + `a_hud2.gd`", "scripts/a_hud.gd", "a_hud2.gd", "renamed"),
        )

    def test_full_path_same_folder(self):
        live = "`scripts/a.gd`, `scripts/b.gd`"
        new_live, resolved, token, action = rename_path(live, "scripts/b.gd", "scripts/c.gd")
        self.assertEqual(new_live, "`scripts/a.gd`, `scripts/c.gd`")
        self.assertEqual((resolved, token, action), ("scripts/b.gd", "scripts/c.gd", "renamed"))

    def test_move_to_a_new_folder_uses_the_full_new_path(self):
        live = "`scripts/a.gd` + `a_hud.gd`"
        new_live, _r, token, _a = rename_path(live, "a_hud.gd", "scripts/other/a_hud.gd")
        self.assertEqual(new_live, "`scripts/a.gd` + `scripts/other/a_hud.gd`")
        self.assertEqual(token, "scripts/other/a_hud.gd")

    def test_not_listed_skips(self):
        live = "`scripts/a.gd`"
        self.assertEqual(rename_path(live, "z.gd", "y.gd"), (live, "z.gd", "y.gd", "skip"))


class CoverageTests(unittest.TestCase):
    ROWS = parse_rows(MAP)

    def test_folder_tick_covers_children(self):
        self.assertTrue(file_is_mapped("scripts/alpha/anything.gd", self.ROWS))
        self.assertTrue(file_is_mapped("scripts/beta/beta_run.gd", self.ROWS))
        self.assertFalse(file_is_mapped("scripts/elsewhere.gd", self.ROWS))

    def test_coverage_is_the_exact_listed_path_not_the_basename(self):
        # Issue #147: matches()' basename tolerance is for lookups.
        # A file whose basename a row lists *elsewhere* is not
        # covered — only its own exact path (or a folder tick) maps it.
        self.assertTrue(file_is_mapped("scripts/alpha_hud.gd", self.ROWS))
        self.assertFalse(file_is_mapped("scripts/other/alpha_hud.gd", self.ROWS))
        self.assertFalse(file_is_mapped("scripts/alpha_util.py", self.ROWS))

    def test_listed_file_paths_resolves_and_filters(self):
        paths = listed_file_paths(self.ROWS)
        self.assertIn("scripts/alpha_hud.gd", paths)
        self.assertIn("scripts/beta/beta_run.gd", paths)
        self.assertNotIn("scripts/alpha/", paths)
        self.assertEqual(len(paths), len(set(paths)))

    def test_duplicate_rows_names_both_owners(self):
        rows = parse_rows(
            "| System | Live files |\n|---|---|\n"
            "| One | `scripts/a.gd` |\n| Two | `scripts/a.gd`, `scripts/b.gd` |\n"
        )
        dupes = duplicate_rows(["scripts/a.gd", "scripts/b.gd"], rows)
        self.assertEqual(dupes, {"scripts/a.gd": ["One", "Two"]})


class LiveCodeTests(TreeCase):
    def test_live_set_is_scripts_and_tools_data(self):
        extra = self.root / "tools" / "data" / "smoke.gd"
        extra.parent.mkdir(parents=True)
        extra.write_text("extends Node\n", encoding="utf-8")
        stray = self.root / "design" / "not_live.gd"
        stray.write_text("extends Node\n", encoding="utf-8")
        found = live_code(self.root)
        self.assertEqual(found, sorted(list(SCRIPTS) + ["tools/data/smoke.gd"]))

    def test_live_set_counts_python_files_under_the_roots(self):
        mod = self.root / "scripts" / "tool.py"
        mod.write_text("def main():\n    pass\n", encoding="utf-8")
        outside = self.root / "design" / "not_live.py"
        outside.write_text("def main():\n    pass\n", encoding="utf-8")
        self.assertEqual(
            live_code(self.root), sorted(list(SCRIPTS) + ["scripts/tool.py"]))
