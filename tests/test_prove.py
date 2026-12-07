"""Prove static-check tests: builders, failure cases, degradation, dispatch."""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "gameright-core" / "src"))

from gameright.core import cli, generate
from wdbtools.prove import (
    catalogs_check,
    contracts_check,
    discover_selftests,
    docs_size,
    load_graph,
    prove_diff,
    script_cap,
    selftests_run,
)
from gameright.core.registry import Arg, Command, Registry, load_registry

REPO_ROOT = Path(__file__).resolve().parents[1]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


def make_git_repo(root: Path) -> Path:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, ".gitignore", "__pycache__/\n")
    return root


class ScriptCapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_clean_tree_passes(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "scripts/deep/b.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 2)

    def test_duplicate_basename_any_casing_fails(self):
        write(self.root, "scripts/x/foo.gd", "extends Node\n")
        write(self.root, "scripts/y/FOO.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any(line.startswith("DUPE") for line in found.lines))

    def test_stray_outside_scripts_fails_but_tools_is_fine(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "tools/util.gd", "extends Node\n")
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_oversize_fails_and_a_bigger_limit_passes(self):
        write(self.root, "scripts/big.gd", "#" * 10_000)
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(script_cap(self.root, limit=20_000).status, "PASS")

    def test_vendored_addons_are_not_capped_or_duped(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "addons/plugin/big.gd", "#" * 20_000)
        write(self.root, "addons/plugin/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["vendored"], 2)
        self.assertEqual(found.fields["checked"], 1)

    def test_no_scripts_degrades_to_info(self):
        write(self.root, "README.md", "hi\n")
        self.assertEqual(script_cap(self.root).status, "INFO")

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(script_cap(self.root / "gone").status, "INFO")


class DocsSizeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_over_limit_docs_are_listed(self):
        write(self.root, "design/big.md", "x" * 9_000)
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["files"], 2)
        self.assertTrue(any("OVER design/big.md" in line for line in found.lines))
        self.assertFalse(any("small.md" in line for line in found.lines))

    def test_changelog_docs_are_skipped(self):
        write(self.root, "design/changelog/2026.md", "x" * 9_000)
        found = docs_size(self.root)
        self.assertEqual(found.fields["files"], 0)

    def test_all_lists_small_docs_too(self):
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root, list_all=True)
        self.assertTrue(any("design/small.md" in line for line in found.lines))

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(docs_size(self.root / "gone").status, "INFO")


ROUTES = (
    "version: 1\n"
    "gates:\n"
    "  tunables:\n"
    "    file: design/tunables.md\n"
    "    when: numbers_change\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes"\n'
    "    jobs:\n"
    "      melee: design/combat-melee.md\n"
    "  ui:\n"
    "    file: design/ui.md\n"
    '    read_when: "menus"\n'
    "    jobs:\n"
    "      pause: design/ui-pause.md\n"
)

ROUTED_DOCS = (
    "design/tunables.md",
    "design/combat.md",
    "design/combat-melee.md",
    "design/ui.md",
    "design/ui-pause.md",
)


class LoadGraphTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", ROUTES)
        for rel in ROUTED_DOCS:
            write(self.root, rel, "# Doc\n")

    def test_consistent_routes_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["doors"], 2)
        self.assertEqual(found.fields["jobs"], 2)

    def test_missing_routed_doc_fails(self):
        (self.root / "design/combat-melee.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("combat-melee" in line for line in found.lines))

    def test_unrouted_doc_fails(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("orphan" in line for line in found.lines))

    def test_duplicate_door_file_fails(self):
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace("file: design/ui.md", "file: design/combat.md"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("duplicate door file" in line for line in found.lines))

    def test_no_routes_degrades_to_info(self):
        bare = self.root / "bare"
        bare.mkdir()
        self.assertEqual(load_graph(bare).status, "INFO")


class ContractsTests(unittest.TestCase):
    def test_the_real_registry_passes(self):
        found = contracts_check(load_registry())
        self.assertEqual(found.status, "PASS", found.lines)

    def test_unresolvable_handler_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="A command whose handler does not exist.",
                handler="wdbtools.nope:nope",
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("does not import" in line for line in found.lines))

    def test_non_callable_handler_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="A command whose handler is data, not a function.",
                handler="gameright.core.contract:STATUSES",
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("not callable" in line for line in found.lines))

    def test_missing_help_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="",
                handler="gameright.core.definitions:about",
                args=(Arg("verbose", kind="flag"),),
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("missing help" in line for line in found.lines))


class CatalogsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = load_registry()
        generate.write_all(self.root, self.registry)

    def test_current_surfaces_and_good_refs_pass(self):
        write(self.root, "README.md", "Run `gameright look route` for a card.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["refs"], 1)

    def test_stale_generated_surface_fails(self):
        catalog = self.root / "generated" / "catalog.md"
        catalog.write_text(catalog.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)

    def test_dead_command_reference_fails(self):
        write(self.root, "guide.md", "Then run `gameright look nosuch` to see it.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("nosuch" in line for line in found.lines))

    def test_tree_without_generated_dir_passes_with_a_note(self):
        bare = self.root / "bare"
        bare.mkdir()
        write(bare, "README.md", "No commands mentioned here.\n")
        found = catalogs_check(bare, self.registry)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(any("does not apply" in line for line in found.lines))

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(catalogs_check(self.root / "gone", self.registry).status, "INFO")


SELFTEST_OK = (
    "import sys\n"
    "\n"
    "if '--selftest' in sys.argv:\n"
    "    print('RESULT PASS')\n"
    "    raise SystemExit(0)\n"
    "\n"
    "if __name__ == '__main__':\n"
    "    pass\n"
)

SELFTEST_BAD = SELFTEST_OK.replace("RESULT PASS", "RESULT FAIL").replace(
    "SystemExit(0)", "SystemExit(1)"
)

SELFTEST_MISSING_MODULE = (
    "import argparse\n"
    "import no_such_module_wdb\n"
    "\n"
    "if __name__ == '__main__':\n"
    "    parser = argparse.ArgumentParser()\n"
    "    parser.add_argument('--selftest', action='store_true')\n"
    "    parser.parse_args()\n"
)


class SelftestsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))

    def test_passing_unittest_suite_and_script(self):
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        write(self.root, "tools/selfy.py", SELFTEST_OK)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["run"], 2)
        self.assertEqual(found.fields["passed"], 2)

    def test_failing_unittest_suite_fails(self):
        write(self.root, "tests/test_bad.py",
              "import unittest\n\n\nclass Bad(unittest.TestCase):\n"
              "    def test_bad(self):\n        self.assertTrue(False)\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_failing_script_fails(self):
        write(self.root, "tools/selfy.py", SELFTEST_BAD)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")

    def test_missing_module_is_a_skip_not_a_fail(self):
        write(self.root, "tools/selfy.py", SELFTEST_MISSING_MODULE)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)

    def test_a_script_that_dirties_the_tree_fails(self):
        write(self.root, "tools/selfy.py", SELFTEST_OK.replace(
            "print('RESULT PASS')",
            "open('sweep-leftover.txt', 'w').write('x')\n    print('RESULT PASS')",
        ))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("changed the working tree" in line for line in found.lines))

    def test_no_selftests_degrades_to_info(self):
        write(self.root, "README.md", "hi\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["run"], 0)

    def test_prose_mentions_are_not_discovered(self):
        # A module that merely talks about --selftest and __main__ in its
        # docs (the way prove.py itself does) is not a selftest script.
        write(self.root, "tools/mention.py",
              '"""Talks about the --selftest flag and __main__ blocks."""\n'
              "VALUE = 1\n")
        self.assertEqual(discover_selftests(self.root), [])

    def test_dispatchers_are_not_discovered(self):
        # An entry dispatcher names its subcommands' --selftest in its
        # COMMANDS table; the flag lives in the modules it dispatches to.
        write(self.root, "tools/entry.py",
              'COMMANDS = [("sub", "mod", "does things; --selftest")]\n'
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        self.assertEqual(discover_selftests(self.root), [])


class ProveDiffTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "design/routes.yaml", ROUTES)
        for rel in ROUTED_DOCS:
            write(self.root, rel, "# Doc\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")

    def test_gd_change_selects_script_cap_and_catches_the_dupe(self):
        write(self.root, "scripts/deep/A.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check script-cap: FAIL" in line for line in found.lines))

    def test_doc_change_selects_load_graph_and_passes(self):
        write(self.root, "design/combat.md", "# Combat\n\nMore design.\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("check load-graph: PASS" in line for line in found.lines))

    def test_range_form_proves_committed_changes(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "orphan")
        found = prove_diff(self.root, range_spec="HEAD~1...HEAD", timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check load-graph: FAIL" in line for line in found.lines))

    def test_no_changes_is_info(self):
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checks"], 0)

    def test_bad_range_is_info(self):
        found = prove_diff(self.root, range_spec="nope...nah", timeout=60)
        self.assertEqual(found.status, "INFO")

    def test_non_git_tree_is_info(self):
        plain = self.root / "plain"
        plain.mkdir()
        self.assertEqual(prove_diff(plain).status, "INFO")


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name
        self.tree = Path(self._tmp.name) / "tree"
        self.tree.mkdir()
        write(self.tree, "scripts/a.gd", "extends Node\n")

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self.log_root))
        return code, stream.getvalue().splitlines()

    def test_prove_group_lists_the_new_commands(self):
        code, lines = self.run_cli(["prove"])
        self.assertEqual(code, 0)
        for name in ("contracts", "catalogs", "script-cap", "load-graph",
                     "docs-size", "selftests", "prove"):
            self.assertTrue(any(f"gameright prove {name}" in line for line in lines), name)

    def test_script_cap_dispatches_and_passes(self):
        code, lines = self.run_cli(["prove", "script-cap", "--root", str(self.tree)])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_contracts_dispatches(self):
        code, lines = self.run_cli(["prove", "contracts"])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_failing_check_exits_1(self):
        write(self.tree, "scripts/A.gd", "extends Node\n")
        code, lines = self.run_cli(["prove", "script-cap", "--root", str(self.tree)])
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))


if __name__ == "__main__":
    unittest.main()
