"""Shared found-machinery tests: the routes.yaml subset parser and
the jobs-shape check its consumers share."""
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.found import _root, parse_routes, read_routes, routes_jobs


class RootResolutionTests(unittest.TestCase):
    """A relative --root resolves to the same absolute path as the
    same root given absolutely: consumers hand the root to
    subprocesses as both cwd and a path argument (the Godot gates)
    or join it onto paths derived from it (ship notes), so an
    unresolved relative root was applied twice."""

    def ctx(self, root):
        return types.SimpleNamespace(args=types.SimpleNamespace(root=root))

    def test_relative_root_resolves(self):
        got = _root(self.ctx("some/relative/tree"))
        self.assertTrue(got.is_absolute())
        self.assertEqual(got, Path("some/relative/tree").resolve())

    def test_dot_root_resolves_to_the_cwd(self):
        self.assertEqual(_root(self.ctx(".")), Path.cwd().resolve())

    def test_absolute_root_is_unchanged(self):
        absolute = str(Path(__file__).resolve().parent)
        self.assertEqual(_root(self.ctx(absolute)), Path(absolute))


class ParseRoutesTests(unittest.TestCase):
    def test_mapping_jobs_parse_as_a_mapping(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs:\n"
            "      pause: design/ui-pause.md\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], {"pause": "design/ui-pause.md"})

    def test_flow_list_parses_as_a_list_not_literal_text(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs: [pause, settings]\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], ["pause", "settings"])

    def test_block_list_parses_as_a_list(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs:\n"
            "      - pause\n"
            "      - settings\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], ["pause", "settings"])

    def test_empty_flow_list_is_an_empty_list(self):
        data = parse_routes("doors:\n  ui:\n    jobs: []\n")
        self.assertEqual(data["doors"]["ui"]["jobs"], [])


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


if __name__ == "__main__":
    unittest.main()
