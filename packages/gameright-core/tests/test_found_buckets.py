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


class RouteBucketTests(unittest.TestCase):
    """Issue #187: the routes buckets (conflicts_with / boot_max /
    fetch_ban / boot_budgets) read through found, on the
    task_owners discipline: undeclared — no routes file, no key,
    an empty {} — is None and judges nothing; a broken declaration
    is a problem in plain words, never a silent default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            for accessor in (conflicts_with, boot_max, fetch_ban, boot_budgets):
                entries, problem = accessor(root)
                self.assertEqual(problem, "", accessor)
                self.assertIsNone(entries, accessor)

    def test_empty_buckets_are_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td, "conflicts_with: {}\nboot_max: {}\nfetch_ban: {}\nboot_budgets: {}\n"
            )
            for accessor in (conflicts_with, boot_max, fetch_ban, boot_budgets):
                entries, problem = accessor(root)
                self.assertEqual(problem, "", accessor)
                self.assertIsNone(entries, accessor)

    def test_declared_buckets_parse(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td,
                "conflicts_with:\n  combat:\n    - ui\n"
                "boot_max:\n  default:\n    - AGENTS.md\n"
                "fetch_ban:\n  design/combat.md:\n    - reopen the agents file\n",
            )
            entries, problem = conflicts_with(root)
            self.assertEqual(problem, "")
            self.assertEqual(entries, {"combat": ["ui"]})
            entries, problem = boot_max(root)
            self.assertEqual(problem, "")
            self.assertEqual(entries, {"default": ["AGENTS.md"]})
            entries, problem = fetch_ban(root)
            self.assertEqual(problem, "")
            self.assertEqual(entries, {"design/combat.md": ["reopen the agents file"]})

    def test_scalar_bucket_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            entries, problem = conflicts_with(self._tree(td, "conflicts_with: combat\n"))
            self.assertIsNone(entries)
            self.assertIn("conflicts_with", problem)

    def test_bucket_entry_that_is_not_a_list_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            entries, problem = boot_max(self._tree(td, "boot_max:\n  default: AGENTS.md\n"))
            self.assertIsNone(entries)
            self.assertIn("boot_max", problem)
            self.assertIn("default", problem)

    def test_boot_budgets_parse(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td,
                "boot_budgets:\n"
                "  files:\n"
                "    AGENTS.md: 4000\n"
                "  sets:\n"
                "    default_boot:\n"
                "      bytes: 20000\n"
                "      files: [AGENTS.md, protocol/work-cycle.md]\n"
                "  unbudgeted:\n"
                "    - design/big.md\n",
            )
            budgets, problem = boot_budgets(root)
            self.assertEqual(problem, "")
            self.assertEqual(budgets.files, {"AGENTS.md": 4000})
            self.assertEqual(
                budgets.sets,
                {"default_boot": (20000, ("AGENTS.md", "protocol/work-cycle.md"))},
            )
            self.assertEqual(budgets.unbudgeted, ("design/big.md",))

    def test_boot_budgets_non_numeric_cap_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            budgets, problem = boot_budgets(
                self._tree(td, "boot_budgets:\n  files:\n    AGENTS.md: plenty\n")
            )
            self.assertIsNone(budgets)
            self.assertIn("whole number of bytes", problem)

    def test_boot_budgets_unknown_section_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            budgets, problem = boot_budgets(
                self._tree(td, "boot_budgets:\n  ceilings:\n    AGENTS.md: 4000\n")
            )
            self.assertIsNone(budgets)
            self.assertIn("ceilings", problem)

    def test_boot_budgets_set_without_bytes_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            budgets, problem = boot_budgets(
                self._tree(
                    td,
                    "boot_budgets:\n  sets:\n    default_boot:\n"
                    "      files: [AGENTS.md]\n",
                )
            )
            self.assertIsNone(budgets)
            self.assertIn("default_boot", problem)


class TaskOwnersTests(unittest.TestCase):
    """Issue #163: the task owners a tree declares in design/routes.yaml
    (top-level task_owners) are the only owners doc task enforces.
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
