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


class RoutesJobsTests(unittest.TestCase):
    def test_mapping_is_fine(self):
        jobs, problem = routes_jobs({"jobs": {"pause": "design/ui-pause.md"}})
        self.assertEqual(jobs, {"pause": "design/ui-pause.md"})
        self.assertEqual(problem, "")

    def test_no_jobs_key_is_fine(self):
        self.assertEqual(routes_jobs({"file": "design/ui.md"}), ({}, ""))
        self.assertEqual(routes_jobs(None), ({}, ""))

    def test_empty_list_is_the_sanctioned_empty(self):
        self.assertEqual(routes_jobs({"jobs": []}), ({}, ""))

    def test_a_list_of_jobs_is_a_problem(self):
        jobs, problem = routes_jobs({"jobs": ["pause", "settings"]})
        self.assertEqual(jobs, {})
        self.assertIn('"jobs" must be a mapping', problem)

    def test_a_scalar_jobs_is_a_problem(self):
        jobs, problem = routes_jobs({"jobs": "pause"})
        self.assertEqual(jobs, {})
        self.assertIn('"jobs" must be a mapping', problem)


class ReadRoutesTests(unittest.TestCase):
    """Round-13 audit F1: read_routes is the honest reader — a file
    that cannot be read or does not parse comes back as a problem,
    never as an empty mapping a caller could mistake for "no
    routes". parse_routes alone returned {} for all of these."""

    def _write(self, td: str, data: bytes) -> Path:
        path = Path(td) / "routes.yaml"
        path.write_bytes(data)
        return path

    def test_valid_routes_read_back(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(
                self._write(td, b"doors:\n  ui:\n    file: design/ui.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(data["doors"]["ui"]["file"], "design/ui.md")

    def test_unterminated_flow_value_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"doors: [a, b\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_binary_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"\xff\xfe\x00\x01"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_empty_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"# only a comment\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_list_only_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"- a\n- b\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_missing_file_is_a_problem_not_a_crash(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(Path(td) / "gone.yaml")
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")


class CodeRootsTests(unittest.TestCase):
    """Issue #64: the code roots a tree declares in design/routes.yaml
    (top-level code_roots) are the live-code universe the verdict
    consumers share. Undeclared means the demo's live set; a broken
    declaration is a problem, never a silent default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_the_default_roots(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertEqual(roots, list(DEFAULT_CODE_ROOTS))

    def test_routes_without_code_roots_is_the_default_roots(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(
                self._tree(td, "doors:\n  map:\n    file: design/code-map.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(roots, list(DEFAULT_CODE_ROOTS))

    def test_flow_list_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, "code_roots: [src]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(roots, ["src"])

    def test_block_list_declaration_with_doors_beside_it(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(
                td,
                "doors:\n  map:\n    file: design/code-map.md\n"
                "code_roots:\n  - src\n  - tools/data\n"))
            self.assertEqual(problem, "")
            self.assertEqual(roots, ["src", "tools/data"])

    def test_scalar_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, "code_roots: src\n"))
            self.assertEqual(roots, [])
            self.assertIn("code_roots", problem)

    def test_empty_list_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, "code_roots: []\n"))
            self.assertEqual(roots, [])
            self.assertIn("code_roots", problem)

    def test_escaping_and_absolute_entries_are_problems(self):
        for text in ("code_roots: [../outside]\n", "code_roots: [/abs]\n",
                     "code_roots: [.]\n"):
            with tempfile.TemporaryDirectory() as td:
                roots, problem = code_roots(self._tree(td, text))
                self.assertEqual(roots, [], text)
                self.assertIn("code_roots", problem, text)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            roots, problem = code_roots(root)
            self.assertEqual(roots, [])
            self.assertNotEqual(problem, "")
