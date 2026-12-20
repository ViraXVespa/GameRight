"""``gameright prove facade-graph`` (issue #1406): split
surfaces analyzed as one functional whole. Fixture trees in
temp dirs: a piece reachable only through its facade reads as
a live unit; a genuinely dead unit fails; a string-wired unit
reads string-reached, never dead; a shared library is nobody's
piece; layered and hollow pieces are named; code repeated
inside a unit and a function family implemented in parallel
are measured; a test-only unit is reported, not failed; the
empty tree is INFO; a bare sibling import resolves; and the
command stands registered with a handler that resolves.
"""
import importlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.registry import Registry
from gameright.prove import definitions
from gameright.prove.facadegraph import facade_graph


def make_tree(files: dict[str, str]) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp


ROUTES = "code_roots: [src]\n"
SCRIPT = '[project]\nname = "x"\n[project.scripts]\nx = "{}:main"\n'


def unit_line(found, door: str) -> str:
    for line in found.lines:
        if line.startswith(f"UNIT\t{door}\t"):
            return line
    return ""


class FacadeUnitTests(unittest.TestCase):
    def test_a_piece_reachable_only_through_its_facade_reads_live(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": SCRIPT.format("pkg.facade"),
                "src/pkg/__init__.py": "",
                "src/pkg/facade.py": (
                    "from .piece import thing\n\n\n"
                    "def main():\n    return thing()\n"
                ),
                "src/pkg/piece.py": "def thing():\n    return 1\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["facade_units"], 1)
        line = unit_line(found, "pkg.facade")
        self.assertIn("pieces=1", line)
        self.assertIn("verdict=live", line)
        self.assertTrue(
            any(
                row.startswith("PIECE\tpkg.facade\tpkg.piece\t")
                for row in found.lines
            )
        )

    def test_a_genuinely_dead_unit_fails_and_is_named(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": SCRIPT.format("pkg.facade"),
                "src/pkg/__init__.py": "",
                "src/pkg/facade.py": "def main():\n    return 1\n",
                "src/pkg/orphan.py": "from .orphanpiece import x\n",
                "src/pkg/orphanpiece.py": "x = 1\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "FAIL")
        self.assertIn("pkg.orphan", found.fields["dead_units"])
        self.assertTrue(
            any(row.startswith("DEAD\tpkg.orphan\t") for row in found.lines)
        )

    def test_a_string_wired_unit_is_string_reached_never_dead(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": SCRIPT.format("pkg.main"),
                "src/pkg/__init__.py": "",
                "src/pkg/main.py": (
                    'HANDLERS = "pkg.wired:run"\n\n\n'
                    "def main():\n    return HANDLERS\n"
                ),
                "src/pkg/wired.py": "from .piece import run\n",
                "src/pkg/piece.py": "def run():\n    return 1\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "PASS")
        self.assertIn("verdict=string-reached", unit_line(found, "pkg.wired"))

    def test_a_shared_library_is_nobodys_piece(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": (
                    '[project]\nname = "x"\n[project.scripts]\n'
                    'a = "pkg.one:main"\nb = "pkg.two:main"\n'
                ),
                "src/pkg/__init__.py": "",
                "src/pkg/one.py": (
                    "from . import lib\nfrom .pieceone import a\n\n\n"
                    "def main():\n    return a() + lib.b()\n"
                ),
                "src/pkg/two.py": (
                    "from . import lib\nfrom .piecetwo import c\n\n\n"
                    "def main():\n    return c() + lib.b()\n"
                ),
                "src/pkg/lib.py": "def b():\n    return 2\n",
                "src/pkg/pieceone.py": "def a():\n    return 1\n",
                "src/pkg/piecetwo.py": "def c():\n    return 3\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["facade_units"], 2)
        self.assertFalse(
            any(
                row.startswith("PIECE\t") and row.rsplit("\t", 2)[1] == "pkg.lib"
                for row in found.lines
            )
        )

    def test_layered_and_hollow_pieces_are_named(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": SCRIPT.format("pkg.facade"),
                "src/pkg/__init__.py": "",
                "src/pkg/facade.py": (
                    "from .sub import deep\nfrom .shim import thing\n\n\n"
                    "def main():\n    return deep() + thing()\n"
                ),
                "src/pkg/sub.py": "from .leaf import deep\n",
                "src/pkg/leaf.py": "def deep():\n    return 1\n",
                "src/pkg/shim.py": "from .sub import deep as thing\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                row
                == "SHAPE\tpkg.facade\tlayered\tpkg.facade -> pkg.sub -> pkg.leaf"
                for row in found.lines
            ),
            found.lines,
        )
        self.assertTrue(
            any(
                row.startswith("SHAPE\tpkg.facade\thollow\tpkg.shim")
                for row in found.lines
            ),
            found.lines,
        )


class ShapeReadTests(unittest.TestCase):
    def test_repeated_blocks_and_a_parallel_family_are_measured(self):
        shared_body = "\n".join(
            [
                "    total = 0",
                "    total = total + values[0]",
                "    total = total * 2",
                "    total = total - values[1]",
                "    total = abs(total)",
                "    total = total + values[2]",
                "    total = total // 3",
                "    total = total + values[3]",
                "    total = total % 7",
                "    total = total + values[4]",
                "    total = total * 5",
                "    total = total - values[5]",
                "    return total",
            ]
        )
        report = (
            "def {name}(rows):\n"
            "    out = []\n"
            "    for row in rows:\n"
            "        out.append(row * {factor})\n"
            "    out.append('marker-{name}')\n"
            "    out.sort()\n"
            "    total = len(out)\n"
            "    if total > 9:\n"
            "        total = 9\n"
            "    return total\n"
        )
        text = (
            "def alpha(values):\n"
            + shared_body
            + "\n\n\n"
            "def beta(values):\n"
            + shared_body
            + "\n\n\n"
            + report.format(name="size_report_lines", factor=2)
            + "\n"
            + report.format(name="cap_report_lines", factor=3)
            + "\n"
            + report.format(name="comp_report_lines", factor=5)
            + "\n\nif __name__ == '__main__':\n    pass\n"
        )
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "src/pkg/__init__.py": "",
                "src/pkg/report.py": text,
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertGreater(found.fields["duplicated_lines"], 0)
        self.assertGreater(found.fields["parallel_excess_lines"], 0)
        self.assertTrue(
            any("duplicated" in row for row in found.lines), found.lines
        )
        self.assertTrue(
            any(
                row.startswith("SHAPE\tpkg.report\tparallel\t_report_lines x3")
                for row in found.lines
            ),
            found.lines,
        )


class VerdictTests(unittest.TestCase):
    def test_a_test_only_unit_is_reported_not_failed(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": SCRIPT.format("pkg"),
                "src/pkg/__init__.py": "",
                "src/pkg/tool.py": "def work():\n    return 1\n",
                "src/pkg/tests/test_tool.py": (
                    "from pkg.tool import work\n\n\n"
                    "def test_work():\n    assert work() == 1\n"
                ),
            }
        )
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "PASS")
        self.assertIn("verdict=test-only", unit_line(found, "pkg.tool"))
        self.assertEqual(found.fields["test_only"], 1)

    def test_a_bare_sibling_import_resolves(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "src/runner.py": (
                    "import helper\n\n\n"
                    "if __name__ == '__main__':\n    helper.go()\n"
                ),
                "src/helper.py": "def go():\n    return 1\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name), show_all=True)
        self.assertEqual(found.status, "PASS")
        line = unit_line(found, "runner")
        self.assertIn("pieces=1", line)
        self.assertIn("verdict=live", line)
        self.assertTrue(
            any(
                row.startswith("PIECE\trunner\thelper\t") for row in found.lines
            )
        )

    def test_no_python_under_the_code_roots_is_info(self):
        tree = make_tree({"design/routes.yaml": ROUTES, "src/.keep": ""})
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_its_handler_resolves(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("prove", "facade-graph")
        module_name, func_name = command.handler.split(":")
        handler = getattr(importlib.import_module(module_name), func_name)
        self.assertTrue(callable(handler))


if __name__ == "__main__":
    unittest.main()
