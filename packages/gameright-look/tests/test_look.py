"""Look find-command tests, generic half: builders, degradation, CLI.

The Godot third's tests (scripts, scenes, facade) stay in the root
distribution's tests/test_look.py until step 5, mirroring the split.
"""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.found import parse_routes
from gameright.look.look import (
    changed_list,
    decl_span,
    func_lookup,
    route_card,
    stat_paths,
    xref_search,
)


GD_FILE = (
    "extends Node\n"
    "\n"
    "const MAX_HP := 10\n"
    "\n"
    "func strike(target):\n"
    "\tvar dmg := 3\n"
    "\t# inner note\n"
    "\treturn dmg\n"
    "\n"
    "## The next one's doc comment.\n"
    "func other():\n"
    "\tpass\n"
)


PY_FILE = (
    "def helper(x,\n"
    "           y=1):\n"
    '    """Doc\n'
    "dedented doc line\n"
    '    """\n'
    "    return x + y\n"
    "\n"
    "VALUE = helper(1)\n"
)


def make_tree(root: Path) -> Path:
    (root / "scripts" / "app").mkdir(parents=True)
    (root / "scripts" / "combat.gd").write_text(GD_FILE, encoding="utf-8")
    (root / "scripts" / "app.gd").write_text("extends Node\nfunc run():\n\tpass\n", encoding="utf-8")
    (root / "scripts" / "app" / "build.gd").write_text("extends RefCounted\n", encoding="utf-8")
    (root / "scripts" / "app" / "dress.gd").write_text("extends RefCounted\n# x\n", encoding="utf-8")
    (root / "scripts" / "app_extra.gd").write_text("extends Node\n", encoding="utf-8")
    (root / "tools").mkdir()
    (root / "tools" / "util.py").write_text(PY_FILE, encoding="utf-8")
    (root / "scenes").mkdir()
    (root / "scenes" / "main.tscn").write_text(
        '[ext_resource type="Script" path="res://scripts/combat.gd" id="1"]\n'
        '[node name="Main" type="Node2D"]\n'
        'script = ExtResource("1")\n'
        '[node name="Hero" type="Sprite2D" parent="."]\n',
        encoding="utf-8",
    )
    design = root / "design"
    design.mkdir()
    (design / "routes.yaml").write_text(
        "version: 1\n"
        "gates:\n"
        "  tunables:\n"
        "    file: design/tunables.md\n"
        "    when: numbers_change\n"
        "doors:\n"
        "  combat:\n"
        "    file: design/combat.md\n"
        '    read_when: "strikes, hit registration"\n'
        "    jobs:\n"
        "      melee: design/combat-melee.md\n"
        "  ui:\n"
        "    file: design/ui.md\n"
        '    read_when: "menus"\n'
        "    jobs:\n"
        "      pause: design/ui-pause.md\n"
        "      hud: design/ui-hud.md\n"
        "smokes:\n"
        '  combat: "2,4"\n',
        encoding="utf-8",
    )
    (design / "combat.md").write_text(
        "# Combat\n\nStatus: draft\n\n## Strikes\n\nBody.\n", encoding="utf-8"
    )
    (design / "combat-melee.md").write_text(
        "# Melee\n\nRead when: swinging\n\n## Rolls\n", encoding="utf-8"
    )
    return root


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name) / "tree")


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


def make_package_tree(root: Path) -> Path:
    """A Python-package tree that declares its code roots — the attrs
    shape from issue #183: src/ holds the code, design/ the docs, and
    a legacy-named scripts/ folder sits undeclared."""
    (root / "src" / "pkg").mkdir(parents=True)
    (root / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (root / "src" / "pkg" / "core.py").write_text(
        "def resolve_types(node):\n    return node\n", encoding="utf-8"
    )
    (root / "scripts").mkdir()
    (root / "scripts" / "leftover.py").write_text(
        "leftover_marker = 1\n", encoding="utf-8"
    )
    design = root / "design"
    design.mkdir()
    (design / "routes.yaml").write_text("code_roots: [src]\n", encoding="utf-8")
    (design / "overview.md").write_text(
        "# Overview\n\nThe design record mentions resolve_types in prose.\n",
        encoding="utf-8",
    )
    return root


class XrefCodeRootsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_package_tree(Path(self._tmp.name) / "tree")

    def _declare(self, text: str):
        (self.root / "design" / "routes.yaml").write_text(text, encoding="utf-8")

    def test_declared_roots_are_searched_by_default(self):
        found = xref_search(self.root, "resolve_types")
        self.assertEqual(found.status, "PASS")
        self.assertIn("src/pkg/core.py:1", "\n".join(found.lines))

    def test_declaring_tree_keeps_the_design_record_searchable(self):
        # design/ is not a code home and the declaration does not
        # govern it: the prose mention there stays findable.
        found = xref_search(self.root, "resolve_types")
        self.assertIn("design/overview.md:3", "\n".join(found.lines))

    def test_declared_roots_replace_the_presumed_code_folders(self):
        found = xref_search(self.root, "leftover_marker")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["hits"], 0)
        searched = [line for line in found.lines if line.startswith("Searched:")][0]
        self.assertIn("src", searched)
        self.assertNotIn("scripts", searched)

    def test_explicit_path_beats_the_declaration(self):
        found = xref_search(self.root, "leftover_marker", search_path="scripts")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["hits"], 1)

    def test_missing_declared_roots_degrade_to_the_rest(self):
        self._declare("code_roots: [gone, src]\n")
        found = xref_search(self.root, "resolve_types")
        self.assertEqual(found.status, "PASS")
        self.assertIn("src/pkg/core.py:1", "\n".join(found.lines))

    def test_all_declared_roots_missing_searches_what_remains(self):
        self._declare("code_roots: [gone]\n")
        found = xref_search(self.root, "resolve_types")
        joined = "\n".join(found.lines)
        self.assertEqual(found.status, "PASS")
        self.assertIn("design/overview.md:3", joined)
        self.assertNotIn("src/pkg/core.py", joined)

    def test_broken_declaration_reports_instead_of_searching(self):
        self._declare("code_roots: src\n")
        found = xref_search(self.root, "resolve_types")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["hits"], 0)
        self.assertIn("could not be read", "\n".join(found.lines))
        # An explicit --path never consults the declaration at all.
        explicit = xref_search(self.root, "resolve_types", search_path="src")
        self.assertEqual(explicit.status, "PASS")

    def test_declaring_tree_dispatches_through_the_cli(self):
        stream = io.StringIO()
        code = cli.main(
            ["look", "xref", "resolve_types", "--root", str(self.root)],
            stream=stream,
            log_root=Path(self._tmp.name) / "_logs",
        )
        out = stream.getvalue()
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertIn("src/pkg/core.py:1", out)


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


class FuncTests(TreeCase):
    def test_gd_span_excludes_the_next_funcs_doc_comment(self):
        lines = GD_FILE.splitlines()
        self.assertEqual(decl_span(lines, "strike", python=False), (4, 8))

    def test_python_span_survives_a_dedented_docstring(self):
        lines = PY_FILE.splitlines()
        self.assertEqual(decl_span(lines, "helper", python=True), (0, 6))

    def test_lookup_by_name_searches_the_tree(self):
        found = func_lookup(self.root, "strike")
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("var dmg := 3", joined)
        self.assertNotIn("func other", joined)

    def test_lookup_in_a_named_file_and_missing_name(self):
        found = func_lookup(self.root, "helper", path="tools/util.py")
        self.assertEqual(found.status, "PASS")
        self.assertIn("return x + y", "\n".join(found.lines))
        missing = func_lookup(self.root, "nope")
        self.assertEqual(missing.status, "INFO")
        self.assertIn('No declaration named "nope"', "\n".join(missing.lines))
        no_file = func_lookup(self.root, "strike", path="scripts/gone.gd")
        self.assertEqual(no_file.status, "INFO")


class RouteTests(TreeCase):
    def test_parse_routes_reads_the_doors_subset(self):
        data = parse_routes((self.root / "design" / "routes.yaml").read_text())
        self.assertEqual(data["doors"]["combat"]["jobs"]["melee"], "design/combat-melee.md")
        self.assertEqual(data["smokes"]["combat"], "2,4")

    def test_door_list_and_cards(self):
        listing = route_card(self.root)
        self.assertIn("door\tcombat", "\n".join(listing.lines))
        card = route_card(self.root, door="combat")
        joined = "\n".join(card.lines)
        self.assertEqual(card.status, "PASS")
        self.assertIn("job\tcombat.melee\tdesign/combat-melee.md", joined)
        self.assertIn("smokes\t2,4", joined)
        self.assertIn("gates\t1 gate docs", joined)
        gated = route_card(self.root, door="combat", gates=True)
        self.assertIn("tunables=numbers_change", "\n".join(gated.lines))

    def test_job_card_and_digest(self):
        card = route_card(self.root, job="ui.pause")
        joined = "\n".join(card.lines)
        self.assertIn("job\tui.pause\tdesign/ui-pause.md", joined)
        self.assertIn("ui.hud", joined)  # siblings named on the card
        digest = route_card(self.root, job="combat.melee", digest=True)
        self.assertIn("## Rolls", "\n".join(digest.lines))

    def _routes_with_jobs(self, jobs_block: str) -> None:
        (self.root / "design" / "routes.yaml").write_text(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            + jobs_block,
            encoding="utf-8",
        )

    def test_list_jobs_refuse_plainly_on_door_and_job_cards(self):
        # A list-shaped jobs used to iterate per character in the
        # known-jobs list (ui.[, ui.p, ...) and vanish on the door
        # card; both cards now refuse the shape in plain words.
        self._routes_with_jobs("    jobs: [pause, settings]\n")
        for kwargs in ({"door": "ui"}, {"job": "ui.pause"}):
            found = route_card(self.root, **kwargs)
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertIn('"jobs" must be a mapping', "\n".join(found.lines))

    def test_block_list_jobs_refuse_plainly(self):
        self._routes_with_jobs("    jobs:\n      - pause\n")
        found = route_card(self.root, door="ui")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn('"jobs" must be a mapping', "\n".join(found.lines))

    def test_unknown_door_and_job_degrade_to_info(self):
        for kwargs in ({"door": "nope"}, {"job": "ui.nope"}):
            found = route_card(self.root, **kwargs)
            self.assertEqual(found.status, "INFO")
            self.assertIn("Known jobs:", "\n".join(found.lines)) if "job" in kwargs else None
        no_routes = route_card(Path(self._tmp.name) / "empty")
        self.assertEqual(no_routes.status, "INFO")

    def test_unreadable_routes_fail_not_info(self):
        # Round-13 audit F1 (look half): a routes.yaml that does not
        # parse is a broken file to fix, not an absent one — FAIL,
        # where an absent file (above) stays INFO.
        (self.root / "design" / "routes.yaml").write_text(
            "doors: [a, b\n", encoding="utf-8")
        found = route_card(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_routes_directory_fails_not_info(self):
        routes = self.root / "design" / "routes.yaml"
        routes.unlink()
        routes.mkdir()
        found = route_card(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)


class StatTests(TreeCase):
    def test_stat_reports_shape_without_a_body(self):
        found = stat_paths(self.root, "scripts/combat.gd")
        joined = "\n".join(found.lines)
        self.assertEqual(found.fields["files"], 1)
        self.assertIn("scripts/combat.gd\t", joined)
        folder = stat_paths(self.root, "scripts", glob="*.gd")
        self.assertGreaterEqual(folder.fields["files"], 3)
        plain_folder = stat_paths(self.root, "scripts")
        self.assertIn("--glob", "\n".join(plain_folder.lines))
        missing = stat_paths(self.root, "gone.txt")
        self.assertEqual(missing.status, "INFO")


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *argv],
        check=True, capture_output=True, text=True,
    )


class ChangedTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "repo"
        self.root.mkdir()
        git(self.root, "init", "-q")
        (self.root / "a.txt").write_text("one\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "first")
        (self.root / "a.txt").write_text("one two\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "second")
        (self.root / "b.txt").write_text("new\n", encoding="utf-8")

    def test_worktree_changes_with_sizes(self):
        found = changed_list(self.root)
        self.assertEqual(found.fields["count"], 1)
        self.assertIn("b.txt", "\n".join(found.lines))

    def test_since_a_commit(self):
        found = changed_list(self.root, since="HEAD~1")
        rels = "\n".join(found.lines)
        self.assertIn("a.txt", rels)
        self.assertNotIn("b.txt", rels)  # uncommitted: not in the range
        bad = changed_list(self.root, since="zzzqqq")
        self.assertEqual(bad.status, "INFO")

    def test_history_compares_paths(self):
        found = changed_list(self.root, history="a.txt")
        self.assertIn("second", "\n".join(found.lines))

    def test_scope_filters(self):
        found = changed_list(self.root, scope="scripts")
        self.assertEqual(found.fields["count"], 0)

    def test_non_repo_degrades_to_info(self):
        plain = Path(self._tmp.name) / "plain"
        plain.mkdir()
        found = changed_list(plain)
        self.assertEqual(found.status, "INFO")
        self.assertIn("not a git working tree", "\n".join(found.lines))


class CliTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "_logs")
        return code, stream.getvalue()

    def test_look_commands_dispatch_and_end_with_result(self):
        code, out = self.run_cli(["look", "xref", "strike", "--path", "scripts", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertIn("hits=1", out.splitlines()[-1])
        code, out = self.run_cli(["look", "route", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("door\tcombat", out)

    def test_missing_target_via_cli_is_info_exit_zero(self):
        code, out = self.run_cli(["look", "func", "nope", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT INFO"))


if __name__ == "__main__":
    unittest.main()
