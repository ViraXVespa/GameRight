from foundkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.found import (
    DEFAULT_CODE_ROOTS,
    RootRefusal,
    _root,
    boot_budgets,
    boot_max,
    code_roots,
    conflicts_with,
    fetch_ban,
    parse_routes,
    read_routes,
    routes_jobs,
    ship_config,
    stray_ok,
    task_owners,
)


class StrayOkTests(unittest.TestCase):
    """Issue #283: the stray-ok folders a tree declares in
    design/routes.yaml (top-level stray_ok) are the fixture-script
    homes script-cap acquits of the stray rule — the demo's
    STRAY_OK as the tree's own data. Undeclared means an empty
    list; a broken declaration is a problem, never a silent
    default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_an_empty_list(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertEqual(folders, [])

    def test_routes_without_stray_ok_is_an_empty_list(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, "code_roots: [src]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(folders, [])

    def test_flow_list_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(
                self._tree(td, "stray_ok: [benchmarks, examples]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(folders, ["benchmarks", "examples"])

    def test_block_list_declaration_dedupes(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(
                td, "stray_ok:\n  - examples\n  - examples\n"))
            self.assertEqual(problem, "")
            self.assertEqual(folders, ["examples"])

    def test_scalar_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, "stray_ok: examples\n"))
            self.assertEqual(folders, [])
            self.assertIn("stray_ok", problem)

    def test_empty_list_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, "stray_ok: []\n"))
            self.assertEqual(folders, [])
            self.assertIn("stray_ok", problem)

    def test_nested_and_escaping_entries_are_problems(self):
        for text in ("stray_ok: [examples/deep]\n", "stray_ok: [../outside]\n",
                     "stray_ok: [/abs]\n"):
            with tempfile.TemporaryDirectory() as td:
                folders, problem = stray_ok(self._tree(td, text))
                self.assertEqual(folders, [], text)
                self.assertIn("stray_ok", problem, text)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            folders, problem = stray_ok(root)
            self.assertEqual(folders, [])
            self.assertNotEqual(problem, "")


class TaskOwnersTests(unittest.TestCase):
    """Issue #163: the task owners a tree declares in design/routes.yaml
    (the top-level `task_owners` key) are the only owners doc task enforces.
    Undeclared means None — any well-shaped name is the project's
    own business; a broken declaration is a problem, never a silent
    default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertIsNone(owners)

    def test_routes_without_task_owners_is_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(
                self._tree(td, "doors:\n  map:\n    file: design/code-map.md\n"))
            self.assertEqual(problem, "")
            self.assertIsNone(owners)

    def test_flow_list_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: [library, docs]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(owners, ["library", "docs"])

    def test_block_list_declaration_with_doors_beside_it(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(
                td,
                "doors:\n  map:\n    file: design/code-map.md\n"
                "task_owners:\n  - build\n  - library\n"))
            self.assertEqual(problem, "")
            self.assertEqual(owners, ["build", "library"])

    def test_duplicate_entries_dedupe(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: [docs, docs]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(owners, ["docs"])

    def test_scalar_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: library\n"))
            self.assertIsNone(owners)
            self.assertIn("task_owners", problem)

    def test_empty_list_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: []\n"))
            self.assertIsNone(owners)
            self.assertIn("task_owners", problem)

    def test_misshapen_entries_are_problems(self):
        for text in ("task_owners: [Web Team]\n", "task_owners: [two words]\n",
                     "task_owners: [-leading-dash]\n"):
            with tempfile.TemporaryDirectory() as td:
                owners, problem = task_owners(self._tree(td, text))
                self.assertIsNone(owners, text)
                self.assertIn("task_owners", problem, text)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            owners, problem = task_owners(root)
            self.assertIsNone(owners)
            self.assertNotEqual(problem, "")
