from lookkit import *  # noqa: F401,F403
from pathlib import Path
from gameright.look.look import (
    changed_list,
    decl_span,
    func_lookup,
    route_card,
    stat_paths,
    xref_search,
)
from lookkit import TreeCase


class XrefTests(TreeCase):
    def test_few_hits_print_directly(self):
        found = xref_search(self.root, "strike", search_path="scripts")
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("scripts/combat.gd:5", joined)
        self.assertEqual(found.fields["hits"], 1)

    def test_many_hits_become_an_index_and_expand_drills_in(self):
        for i in range(6):
            (self.root / "scripts" / f"extra{i}.gd").write_text(
                "\n".join(f"var common_{j} := {j}" for j in range(8)) + "\n",
                encoding="utf-8",
            )
        found = xref_search(self.root, "common_")
        joined = "\n".join(found.lines)
        self.assertIn("Index (most hits first", joined)
        self.assertIn("hits=8", joined)
        expanded = xref_search(self.root, "common_", expand="extra0.gd")
        self.assertIn("extra0.gd:8", "\n".join(expanded.lines))

    def test_no_match_and_missing_root_degrade_to_info(self):
        found = xref_search(self.root, "zzzqqq")
        self.assertEqual(found.status, "INFO")
        self.assertIn('No matches for "zzzqqq"', "\n".join(found.lines))
        missing = xref_search(self.root / "nope", "strike")
        self.assertEqual(missing.status, "INFO")
        self.assertIn("Root not found:", "\n".join(missing.lines))

    def test_include_glob_and_regex(self):
        found = xref_search(self.root, "helper", include="*.py")
        self.assertEqual(found.fields["files"], 1)
        regexed = xref_search(self.root, r"str.ke", regex=True)
        self.assertGreaterEqual(regexed.fields["hits"], 1)
        bad = xref_search(self.root, "([", regex=True)
        self.assertEqual(bad.status, "INFO")


class XrefDefaultPathsTests(TreeCase):
    def test_undeclared_tree_searches_the_legacy_defaults_in_order(self):
        (self.root / "data").mkdir()
        (self.root / "project.godot").write_text(
            "; Engine configuration file.\n", encoding="utf-8"
        )
        found = xref_search(self.root, "zzzqqq")
        searched = [line for line in found.lines if line.startswith("Searched:")][0]
        self.assertEqual(
            searched,
            "Searched: scripts, scenes, tools, design, data, project.godot"
            " (names matching *).",
        )

    def test_tree_without_any_routes_file_uses_the_legacy_defaults(self):
        bare = Path(self._tmp.name) / "bare"
        (bare / "scripts").mkdir(parents=True)
        (bare / "scripts" / "a.gd").write_text(
            "func strike():\n\tpass\n", encoding="utf-8"
        )
        found = xref_search(bare, "strike")
        self.assertEqual(found.status, "PASS")
        self.assertIn("scripts/a.gd:1", "\n".join(found.lines))
