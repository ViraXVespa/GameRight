"""Doc code-map tests: the format core, the four builders, CLI dispatch."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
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
from gameright.core.registry import load_registry

MAP = """# Live code map

Status: index

| System | Live files |
|--------|------------|
| Alpha | `scripts/alpha.gd` + `alpha_hud.gd`, `scripts/alpha_util.gd`; folder `scripts/alpha/` |
| Beta | `scripts/beta.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`) |
| Gamma | No live files. |
"""

EMPTY_MAP = """# Live code map

| System | Live files |
|--------|------------|
"""

SCRIPTS = (
    "scripts/alpha.gd",
    "scripts/alpha_hud.gd",
    "scripts/alpha_util.gd",
    "scripts/alpha/deep.gd",
    "scripts/beta.gd",
    "scripts/beta/beta_run.gd",
)


def make_tree(root: Path, map_text: str = MAP, scripts=SCRIPTS) -> Path:
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design" / "code-map.md").write_text(map_text, encoding="utf-8")
    for rel in scripts:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("extends Node\n", encoding="utf-8")
    return root


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def map_text(self) -> str:
        return (self.root / "design" / "code-map.md").read_text(encoding="utf-8")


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


CM_MAP = """# Codemap

## Row format

| Column | Meaning |
|---|---|
| ID | Stable identifier, `CM-<area>-<name>`, lowercase with hyphens. |
| Area | The design area the row belongs to. |
| Design doc | The doc in `design/` that owns this piece of the design. |
| Code | Where the code lives. The only column that may name code locations. |
| Status | `planned`, `active`, or `retired`. |

## Seed rows

| ID | Area | Design doc | Code | Status |
|---|---|---|---|---|
| CM-systems | systems | design/systems/ (per-system docs) | — | planned |
| CM-systems-progression | systems | design/systems/progression.md | game/services/progression.gd (the progression service); game/progression/xp_curve.gd (the pure curve math) | active |
| CM-overview | overview | design/overview.md | — | planned |
"""


def make_cm_tree(root: Path, cm_text: str = CM_MAP) -> Path:
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design" / "codemap.md").write_text(cm_text, encoding="utf-8")
    return root


class CmCheckTests(unittest.TestCase):
    """The CM- grammar (issue #1473): a tree carrying
    design/codemap.md is checked in that grammar's own
    terms — never `error=missing-code-map`."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_cm_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_clean_cm_tree_passes_in_its_own_grammar(self):
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["grammar"], "cm")
        self.assertEqual(found.fields["rows"], 3)
        body = "\n".join(found.lines)
        self.assertIn("design/codemap.md (the CM- grammar)", body)
        self.assertIn("rows: 3 — planned 2, active 1, retired 0", body)

    def test_the_format_explanation_table_is_not_rows(self):
        # The grammar's own file carries a Column/Meaning
        # table before the seed table; its ID/Area/Code/
        # Status lines are prose about the columns, not
        # rows — the parse reads only the seed table.
        rows, problems = parse_cm_rows(CM_MAP)
        self.assertEqual(problems, [])
        self.assertEqual(
            [r.id for r in rows],
            ["CM-systems", "CM-systems-progression", "CM-overview"],
        )

    def test_malformed_id_is_a_named_refusal(self):
        make_cm_tree(self.root, CM_MAP.replace("CM-overview", "overview"))
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "malformed-cm-codemap")
        self.assertIn("'overview'", "\n".join(found.lines))

    def test_unknown_status_is_a_named_refusal(self):
        make_cm_tree(self.root, CM_MAP.replace("| planned |", "| pending |", 1))
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("'pending'", "\n".join(found.lines))

    def test_duplicate_id_is_a_named_refusal(self):
        make_cm_tree(
            self.root,
            CM_MAP + "| CM-overview | overview | design/overview.md | — | retired |\n",
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("stands twice", "\n".join(found.lines))

    def test_short_row_is_a_named_refusal(self):
        make_cm_tree(
            self.root,
            CM_MAP.replace(
                "| CM-overview | overview | design/overview.md | — | planned |",
                "| CM-overview | overview |",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("carries five cells", "\n".join(found.lines))

    def test_no_cm_table_is_a_named_refusal(self):
        make_cm_tree(self.root, "# Codemap\n\nNo table stands here.\n")
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no CM table", "\n".join(found.lines))

    def test_carried_grammar_wins_when_both_maps_stand(self):
        make_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("grammar", found.fields)


class CheckTests(TreeCase):
    def test_clean_tree_passes_with_counts(self):
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["scripts"], len(SCRIPTS))
        self.assertEqual(found.fields["mapped"], len(SCRIPTS))
        self.assertEqual(found.fields["rows"], 3)

    def test_unmapped_script_is_a_regeneration_note_not_a_failure(self):
        # Issue #734: an unmapped script is derived staleness —
        # the landing sync's input, named as a note. The check
        # fails only what regeneration cannot take (a duplicate,
        # an unreadable input).
        stray = self.root / "scripts" / "stray.gd"
        stray.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertIn("UNMAPPED scripts/stray.gd", found.lines)
        self.assertTrue(any(line.startswith("note:") for line in found.lines))

    def test_missing_listed_file_is_a_regeneration_note(self):
        (self.root / "scripts" / "beta.gd").unlink()
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("MISSING scripts/beta.gd", found.lines)
        self.assertTrue(any(line.startswith("note:") for line in found.lines))

    def test_duplicate_fails_with_both_rows(self):
        make_tree(
            self.root,
            map_text=MAP.replace(
                "| Gamma | No live files. |",
                "| Gamma | also `scripts/alpha.gd` |",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["duplicate"], 1)
        self.assertTrue(any("DUPLICATE scripts/alpha.gd" in line for line in found.lines))

    def test_missing_map_fails_with_error_field(self):
        (self.root / "design" / "code-map.md").unlink()
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "missing-code-map")

    def test_missing_root_degrades_to_info(self):
        found = build_check(self.root / "nope")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)


SRC_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Core | `src/main.gd`, `src/player.gd` |
| Data | `tools/data/defs.gd` |
"""

SRC_SCRIPTS = ("src/main.gd", "src/player.gd", "tools/data/defs.gd")


def make_src_tree(root: Path, routes_text: str | None = "code_roots: [src, tools/data]\n") -> Path:
    make_tree(root, map_text=SRC_MAP, scripts=SRC_SCRIPTS)
    if routes_text is not None:
        (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
    return root


class CodeRootsCheckTests(unittest.TestCase):
    """Issue #64: check diffs against the tree's declared code roots,
    and a check whose live set is empty reports that plainly instead
    of passing vacuously."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_declared_src_roots_pass_with_real_counts(self):
        make_src_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], len(SRC_SCRIPTS))
        self.assertEqual(found.fields["mapped"], len(SRC_SCRIPTS))
        self.assertEqual(found.fields["roots"], "src,tools/data")

    def test_unmapped_src_script_is_caught(self):
        make_src_tree(self.root)
        extra = self.root / "src" / "secret.gd"
        extra.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertIn("UNMAPPED src/secret.gd", found.lines)

    def test_without_a_declaration_the_default_roots_stand(self):
        # Undeclared means the demo's live set, exactly as before
        # #64: only tools/data/defs.gd is live here. The declaration
        # is what moves the universe; its absence changes nothing.
        make_src_tree(self.root, routes_text=None)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], 1)
        self.assertEqual(found.fields["roots"], "scripts,tools/data")

    def test_zero_live_scripts_is_info_not_a_vacuous_pass(self):
        make_tree(
            self.root,
            map_text="# Live code map\n\n| System | Live files |\n"
            "|--------|------------|\n| Data | `tools/data/defs.json` |\n",
            scripts=(),
        )
        payload = self.root / "tools" / "data" / "defs.json"
        payload.parent.mkdir(parents=True)
        payload.write_text("{}\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["scripts"], 0)
        self.assertTrue(
            any("examined nothing" in line for line in found.lines), found.lines)

    def test_broken_declaration_fails_plainly(self):
        make_src_tree(self.root, routes_text="code_roots: src\n")
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "code-roots-unreadable")
        self.assertTrue(any("code_roots" in line for line in found.lines))

    def test_live_code_takes_explicit_roots(self):
        make_src_tree(self.root)
        self.assertEqual(
            live_code(self.root, ["src"]), ["src/main.gd", "src/player.gd"])
        self.assertEqual(live_code(self.root), ["tools/data/defs.gd"])


PY_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Catalog | `src/catalog/bricks.py`, `src/catalog/scenarios.py` |
| Comfy | `src/comfy/client.py` |
"""

PY_FILES = (
    "src/catalog/bricks.py",
    "src/catalog/scenarios.py",
    "src/comfy/client.py",
)


def make_python_tree(root: Path, map_text: str = PY_MAP, files=PY_FILES) -> Path:
    make_tree(root, map_text=map_text, scripts=())
    (root / "design" / "routes.yaml").write_text(
        "code_roots: [src]\n", encoding="utf-8")
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("def main():\n    pass\n", encoding="utf-8")
    return root


class PythonTreeCheckTests(unittest.TestCase):
    """Issue #93: a Python codebase's modules are live code — check
    diffs them for UNMAPPED / DUPLICATE exactly as it diffs .gd."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_python_tree_passes_with_real_counts(self):
        make_python_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], len(PY_FILES))
        self.assertEqual(found.fields["mapped"], len(PY_FILES))
        self.assertEqual(found.fields["roots"], "src")

    def test_unmapped_python_module_is_named_as_a_note(self):
        make_python_tree(self.root)
        extra = self.root / "src" / "comfy" / "workflows.py"
        extra.write_text("def main():\n    pass\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertIn("UNMAPPED src/comfy/workflows.py", found.lines)

    def test_python_module_in_two_rows_is_a_duplicate(self):
        make_python_tree(
            self.root,
            map_text=PY_MAP.replace(
                "| Comfy | `src/comfy/client.py` |",
                "| Comfy | `src/comfy/client.py`, `src/catalog/bricks.py` |",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["duplicate"], 1)
        self.assertTrue(
            any("DUPLICATE src/catalog/bricks.py" in line for line in found.lines),
            found.lines,
        )

    def test_missing_python_listing_is_named_as_a_note(self):
        make_python_tree(
            self.root,
            map_text=PY_MAP.replace(
                "`src/comfy/client.py`",
                "`src/comfy/client.py`, `src/comfy/gone.py`",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("MISSING src/comfy/gone.py", found.lines)

    def test_mixed_tree_counts_gd_and_py_together(self):
        make_python_tree(self.root)
        gd = self.root / "src" / "main.gd"
        gd.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        # The .gd file is live code too, and no row covers it.
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["scripts"], len(PY_FILES) + 1)
        self.assertIn("UNMAPPED src/main.gd", found.lines)


PKG_MAP = """# Live code map

| System | Live files |
|--------|------------|
| PkgA | `src/pkg_a/__init__.py`, `src/pkg_a/cli.py`, `src/pkg_a/core.py` |
| PkgB | `src/pkg_b/__init__.py`, `src/pkg_b/cli.py`, `src/pkg_b/core.py` |
| PkgC | `src/pkg_c/__init__.py` |
"""

PKG_FILES = (
    "src/pkg_a/__init__.py",
    "src/pkg_a/cli.py",
    "src/pkg_a/core.py",
    "src/pkg_b/__init__.py",
    "src/pkg_b/cli.py",
    "src/pkg_b/core.py",
    "src/pkg_c/__init__.py",
)

# The issue #147 proof, rebuilt small: the same tree with exactly
# two listings dropped — one package's cli.py, one package's
# __init__.py — each sharing its basename with listings that stay.
PKG_MAP_DROPPED_B = PKG_MAP.replace(
    "| PkgB | `src/pkg_b/__init__.py`, `src/pkg_b/cli.py`, `src/pkg_b/core.py` |",
    "| PkgB | `src/pkg_b/__init__.py`, `src/pkg_b/core.py` |",
)
PKG_MAP_DROPPED = PKG_MAP_DROPPED_B.replace(
    "| PkgC | `src/pkg_c/__init__.py` |",
    "| PkgC | No live files. |",
)


def make_package_tree(root: Path, map_text: str = PKG_MAP, files=PKG_FILES) -> Path:
    make_tree(root, map_text=map_text, scripts=())
    (root / "design" / "routes.yaml").write_text(
        "code_roots: [src]\n", encoding="utf-8")
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("def main():\n    pass\n", encoding="utf-8")
    return root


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


class SweepTests(TreeCase):
    def test_one_system_lists_paths_and_cluster(self):
        found = build_sweep(self.root, "Beta")
        self.assertEqual(found.fields["systems"], 1)
        body = "\n".join(found.lines)
        self.assertIn("path: scripts/beta/beta_run.gd exists: yes", body)
        self.assertIn("cluster: scripts/beta/beta_run.gd", body)

    def test_folder_tick_for_an_existing_folder_reports_exists(self):
        # Issue #299: a folder tick is tested as a folder. The demo
        # checked every tick with is_file(), so `scripts/beta/`
        # reported exists: NO and failed the sweep; the fix is the
        # deliberate change the port's record always named, and
        # Beta's whole tree exists, so its sweep now passes.
        found = build_sweep(self.root, "Beta")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 0)
        self.assertIn("  path: scripts/beta/ exists: yes", found.lines)

    def test_folder_tick_for_a_missing_folder_still_fails(self):
        # Folder ticks stay failable: one naming a directory that
        # is not there reports NO and counts as missing.
        (self.root / "design" / "code-map.md").write_text(
            MAP + "| Delta | `scripts/delta/` |\n", encoding="utf-8")
        found = build_sweep(self.root, "Delta")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("  path: scripts/delta/ exists: NO", found.lines)

    def test_system_without_ticks_passes(self):
        found = build_sweep(self.root, "Gamma")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 0)

    def test_design_doc_line_when_present(self):
        (self.root / "design" / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
        found = build_sweep(self.root, "Alpha")
        self.assertIn("  design: design/alpha.md", found.lines)

    def test_missing_listed_path_fails(self):
        (self.root / "scripts" / "alpha_util.gd").unlink()
        found = build_sweep(self.root, "Alpha")
        self.assertEqual(found.status, "FAIL")
        # 1 = the deleted file alone; Alpha's folder tick names
        # scripts/alpha/, which exists, so since #299 it passes.
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("  path: scripts/alpha_util.gd exists: NO", found.lines)

    def test_all_systems_and_unknown_system(self):
        found = build_sweep(self.root)
        self.assertEqual(found.fields["systems"], 3)
        bad = build_sweep(self.root, "Zeta")
        self.assertEqual(bad.status, "FAIL")
        self.assertEqual(bad.fields["error"], "unknown-system")

    def test_unknown_system_on_empty_map_names_the_empty_map(self):
        # Issue #585: the sweep refusal shared patch's bare
        # `systems: ` shape on an empty map; same fix as patch's.
        (self.root / "design" / "code-map.md").write_text(
            EMPTY_MAP, encoding="utf-8")
        found = build_sweep(self.root, "Player")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-system")
        body = "\n".join(found.lines)
        self.assertIn("the code map has no rows", body)
        self.assertIn("Author the first row by hand", body)
        self.assertFalse(any(
            line.strip() == "systems:" for line in found.lines))

    def test_gdscript_sweep_output_is_byte_identical(self):
        # Issue #106 extracted the GDScript cluster block into a
        # registered shape function; the extraction is a move, not a
        # behaviour change, so Beta's whole sweep output is pinned.
        # One line has since moved: the folder tick reads exists:
        # yes since #299 (the demo reports NO there — deliberate,
        # named in codemap's module docstring).
        found = build_sweep(self.root, "Beta")
        self.assertEqual(
            found.lines,
            [
                "# code-map sweep: Beta",
                f"root: {self.root}",
                "system: Beta",
                "  path: scripts/beta.gd exists: yes",
                "  path: scripts/beta/ exists: yes",
                "  path: scripts/beta/beta_run.gd exists: yes",
                "  cluster: scripts/beta/beta_run.gd",
                "",
            ],
        )


SWEEP_PY_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Pkg | `src/pkg/__init__.py` |
| Facade | `src/facade.py` |
| Plain | `src/plain.py` |
| Mixed | `scripts/hub.gd`, `src/toolkit/__init__.py` |
"""

SWEEP_PY_FILES = (
    "src/pkg/__init__.py",
    "src/pkg/core.py",
    "src/pkg/util.py",
    "src/pkg/sub/__init__.py",
    "src/pkg/sub/inner.py",
    "src/pkg/notpkg/module.py",
    "src/facade.py",
    "src/facade/__init__.py",
    "src/facade/other.py",
    "src/facade/thing.py",
    "src/plain.py",
    "scripts/hub.gd",
    "scripts/hub/hub_helper.gd",
    "src/toolkit/__init__.py",
    "src/toolkit/engine.py",
)


def make_sweep_py_tree(root: Path) -> Path:
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design" / "code-map.md").write_text(SWEEP_PY_MAP, encoding="utf-8")
    for rel in SWEEP_PY_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# module\n", encoding="utf-8")
    return root


class SweepPythonClusterTests(unittest.TestCase):
    """Issue #106: the Python cluster shape — the package is the
    cluster unit — beside the GDScript shape in one registry."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_sweep_py_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    @staticmethod
    def clusters(found) -> list[str]:
        return [line.strip() for line in found.lines if line.startswith("  cluster:")]

    def test_package_anchor_clusters_modules_and_subpackage_anchors(self):
        found = build_sweep(self.root, "Pkg")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.clusters(found),
            [
                "cluster: src/pkg/core.py",
                "cluster: src/pkg/util.py",
                "cluster: src/pkg/sub/__init__.py",
            ],
        )

    def test_package_anchor_cluster_stays_direct(self):
        # Only direct members: a subpackage's own modules and a
        # directory without __init__.py are not cluster members.
        found = build_sweep(self.root, "Pkg")
        body = "\n".join(found.lines)
        self.assertNotIn("src/pkg/sub/inner.py", body)
        self.assertNotIn("src/pkg/notpkg/module.py", body)

    def test_anchor_is_not_its_own_cluster_member(self):
        found = build_sweep(self.root, "Pkg")
        self.assertNotIn("cluster: src/pkg/__init__.py", self.clusters(found))

    def test_same_stem_package_module_clusters_the_package(self):
        found = build_sweep(self.root, "Facade")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.clusters(found),
            [
                "cluster: src/facade/__init__.py",
                "cluster: src/facade/other.py",
                "cluster: src/facade/thing.py",
            ],
        )

    def test_plain_module_has_no_cluster(self):
        found = build_sweep(self.root, "Plain")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(self.clusters(found), [])

    def test_mixed_tree_sweeps_both_cluster_kinds_in_one_run(self):
        found = build_sweep(self.root, "Mixed")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.clusters(found),
            [
                "cluster: scripts/hub/hub_helper.gd",
                "cluster: src/toolkit/engine.py",
            ],
        )

    def test_registry_keys_shapes_by_suffix(self):
        self.assertIn(".gd", CLUSTER_SHAPES)
        self.assertIn(".py", CLUSTER_SHAPES)
        # A suffix with no registered shape gets no cluster lines;
        # nothing else about the sweep changes.
        self.assertNotIn(".tscn", CLUSTER_SHAPES)


class UnreadableMapTests(TreeCase):
    """A non-UTF-8 code map is a hand-authoring accident: every action
    refuses plainly (FAIL + the unreadable-code-map error field), never
    a UnicodeDecodeError traceback."""

    def setUp(self):
        super().setUp()
        (self.root / "design" / "code-map.md").write_bytes(b"\xff\xfe")

    def assert_unreadable(self, found):
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-code-map")
        self.assertIn("not readable UTF-8 text", "\n".join(found.lines))

    def test_check_refuses(self):
        self.assert_unreadable(build_check(self.root))

    def test_row_refuses(self):
        self.assert_unreadable(build_row(self.root, "scripts/alpha.gd"))

    def test_sweep_refuses(self):
        self.assert_unreadable(build_sweep(self.root))

    def test_patch_refuses_and_writes_nothing(self):
        found = build_patch(self.root, "Alpha", ["scripts/new.gd"], [], [])
        self.assert_unreadable(found)
        self.assertEqual(
            (self.root / "design" / "code-map.md").read_bytes(), b"\xff\xfe"
        )

    def test_valid_map_still_passes(self):
        (self.root / "design" / "code-map.md").write_text(MAP, encoding="utf-8")
        self.assertEqual(build_check(self.root).status, "PASS")


class CliTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "wdb-logs")
        return code, stream.getvalue().splitlines()

    def test_check_dispatch_passes(self):
        code, lines = self.run_cli(["doc", "code-map", "check", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))
        self.assertIn("action=check", lines[-1])

    def test_check_dispatch_passes_on_unmapped_with_the_note(self):
        (self.root / "scripts" / "stray.gd").write_text("extends Node\n", encoding="utf-8")
        code, lines = self.run_cli(["doc", "code-map", "check", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))
        self.assertIn("UNMAPPED scripts/stray.gd", lines)

    def test_patch_dispatch_with_comma_separated_adds(self):
        code, lines = self.run_cli(
            [
                "doc", "code-map", "patch", "--root", str(self.root),
                "--system", "Gamma",
                "--add", "scripts/gamma.gd,scripts/gamma_util.gd",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("added=2", lines[-1])
        self.assertIn("`scripts/gamma.gd`", self.map_text())

    def test_row_dispatch(self):
        code, lines = self.run_cli(
            ["doc", "code-map", "row", "--root", str(self.root), "--path", "Dungeon"]
        )
        self.assertEqual(code, 1)  # no Dungeon row in the fixture: FAIL, exit 1
        code, lines = self.run_cli(
            ["doc", "code-map", "row", "--root", str(self.root), "--path", "beta_run"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(any(line == "system: Beta" for line in lines))

    def test_registry_shape(self):
        registry = load_registry()
        command = registry.get("doc", "code-map")
        self.assertEqual(command.tool_name, "gameright_doc_code_map")
        actions = {arg.name: arg for arg in command.args}
        self.assertEqual(actions["action"].choices, ("check", "row", "patch", "sync", "sweep"))


if __name__ == "__main__":
    unittest.main()
