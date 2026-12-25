import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.core.found import file_components








CAP = "design/file-cap-baseline.json"


DOCS = "design/docs-baseline.json"


ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100\n"
    "file_components:\n"
    "  whole:\n"
    "    paths: [src/*]\n"
    "  alpha:\n"
    "    paths: [src/a.py]\n"
    "  empty:\n"
    "    paths: [lib/*]\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def records(root: Path, rel: str) -> list[dict]:
    return json.loads((root / rel).read_text(encoding="utf-8"))


def component_records(root: Path, rel: str) -> dict[str, dict]:
    return {
        record["component"]: record
        for record in records(root, rel)
        if "component" in record
    }


class FileComponentsDeclarationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _components(self, routes_text: str | None):
        if routes_text is not None:
            write(self.root, "design/routes.yaml", routes_text)
        return file_components(self.root)

    def test_undeclared_declares_no_components(self):
        components, problem = self._components("code_roots: [src]\n")
        self.assertEqual(problem, "")
        self.assertEqual(components, [])

    def test_declared_components_parse(self):
        components, problem = self._components(ROUTES)
        self.assertEqual(problem, "")
        self.assertEqual(
            components,
            [
                ("whole", ("src/*",)),
                ("alpha", ("src/a.py",)),
                ("empty", ("lib/*",)),
            ],
        )

    def test_a_component_limit_is_refused(self):
        # The tier's doctrine: no declared limit — the banked
        # total is the budget, so a limit key is not a setting.
        components, problem = self._components(
            "file_components:\n  whole:\n    paths: [src/*]\n    limit: 500\n"
        )
        self.assertEqual(components, [])
        self.assertIn("only paths", problem)

    def test_empty_paths_is_a_problem(self):
        components, problem = self._components(
            "file_components:\n  whole:\n    paths: []\n"
        )
        self.assertEqual(components, [])
        self.assertIn("totals no files", problem)

    def test_duplicate_component_name_is_a_problem(self):
        components, problem = self._components(
            "file_components:\n"
            "  whole:\n    paths: [src/*]\n"
            "  whole:\n    paths: [lib/*]\n"
        )
        self.assertEqual(components, [])
        self.assertIn("more than once", problem)
