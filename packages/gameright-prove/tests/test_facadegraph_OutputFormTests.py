import importlib
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.contract.result import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES
from gameright.core.registry import Registry
from gameright.prove import definitions
from gameright.prove.facadegraph import facade_graph
from test_facadegraph_FacadeUnitTests import ROUTES, make_tree, unit_line


def body(found) -> str:
    return "\n".join(found.lines)


def inside_budget(found) -> bool:
    return (
        len(found.lines) <= DEFAULT_MAX_LINES
        and len(body(found)) <= DEFAULT_MAX_BYTES
    )


TWO_SCRIPTS = (
    '[project]\nname = "x"\n[project.scripts]\n'
    'a = "pkg.one:main"\nb = "pkg.two:main"\n'
)

# Two roots sharing one library: pkg.one fronts facade and piece
# as one unit, pkg.lib stands as its own unit (imported by two
# unrelated doors), pkg.two stands alone.
CLEAN = {
    "design/routes.yaml": ROUTES,
    "pyproject.toml": TWO_SCRIPTS,
    "src/pkg/__init__.py": "",
    "src/pkg/one.py": (
        "from .facade import f\nfrom .lib import b\n\n\n"
        "def main():\n    return f() + b()\n"
    ),
    "src/pkg/two.py": (
        "from .lib import b\n\n\n"
        "def main():\n    return b()\n"
    ),
    "src/pkg/facade.py": (
        "from .piece import thing\n\n\n"
        "def f():\n    return thing()\n"
    ),
    "src/pkg/piece.py": "def thing():\n    return 1\n",
    "src/pkg/lib.py": "def b():\n    return 2\n",
}

DEAD = {
    **CLEAN,
    "src/pkg/orphan.py": "from .orphanpiece import x\n",
    "src/pkg/orphanpiece.py": "x = 1\n",
}


class SummaryFormTests(unittest.TestCase):
    def test_the_default_form_is_the_summary_and_fits_the_budget(self):
        tree = make_tree(CLEAN)
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "PASS")
        # The header counts line and the shape-totals line, and
        # nothing else: no per-unit lines stand in the default form.
        self.assertEqual(len(found.lines), 2)
        self.assertTrue(found.lines[0].startswith("facade-graph: "))
        self.assertIn("verdicts:", found.lines[0])
        self.assertTrue(found.lines[1].startswith("facade-graph: shape totals"))
        for prefix in ("UNIT\t", "PIECE\t", "SHAPE\t", "DEAD\t", "NEIGHBOUR\t"):
            self.assertFalse(
                any(row.startswith(prefix) for row in found.lines),
                found.lines,
            )
        self.assertTrue(inside_budget(found), body(found))

    def test_the_summary_names_the_dead_set_in_one_line(self):
        tree = make_tree(DEAD)
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "FAIL")
        naming = [
            row for row in found.lines
            if row.startswith("facade-graph: dead unit(s) (")
        ]
        self.assertEqual(len(naming), 1)
        self.assertIn("pkg.orphan", naming[0])
        self.assertFalse(
            any(row.startswith("UNIT\t") for row in found.lines),
            found.lines,
        )
        self.assertTrue(inside_budget(found), body(found))


class ScopedFormTests(unittest.TestCase):
    def test_a_scoped_read_serves_the_unit_and_its_neighbours(self):
        tree = make_tree(CLEAN)
        with tree:
            found = facade_graph(Path(tree.name), unit="pkg.one")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unit"], "pkg.one")
        self.assertEqual(found.fields["unit_verdict"], "live")
        self.assertIn("pieces=2", unit_line(found, "pkg.one"))
        self.assertTrue(
            any(
                row.startswith("PIECE\tpkg.one\tpkg.piece\t")
                for row in found.lines
            )
        )
        # No other unit's own lines stand in the scoped read.
        self.assertEqual(
            [row for row in found.lines if row.startswith("UNIT\t")],
            [unit_line(found, "pkg.one")],
        )
        neighbours = {
            row.split("\t")[2]: row for row in found.lines
            if row.startswith("NEIGHBOUR\t")
        }
        self.assertIn("pkg.lib", neighbours)
        self.assertIn("relation=importee", neighbours["pkg.lib"])
        self.assertNotIn("pkg.two", neighbours)
        self.assertTrue(inside_budget(found), body(found))

    def test_a_shared_librarys_scoped_read_names_its_importers(self):
        tree = make_tree(CLEAN)
        with tree:
            found = facade_graph(Path(tree.name), unit="pkg.lib")
        self.assertEqual(found.status, "PASS")
        neighbours = {
            row.split("\t")[2]: row for row in found.lines
            if row.startswith("NEIGHBOUR\t")
        }
        self.assertIn("pkg.one", neighbours)
        self.assertIn("relation=importer", neighbours["pkg.one"])
        self.assertIn("pkg.two", neighbours)
        self.assertIn("relation=importer", neighbours["pkg.two"])

    def test_a_member_name_scopes_to_its_unit(self):
        tree = make_tree(CLEAN)
        with tree:
            found = facade_graph(Path(tree.name), unit="pkg.facade")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unit"], "pkg.one")
        self.assertTrue(
            any("(named by its member pkg.facade)" in row for row in found.lines)
        )

    def test_a_scoped_dead_unit_fails_with_its_detail(self):
        tree = make_tree(DEAD)
        with tree:
            found = facade_graph(Path(tree.name), unit="pkg.orphan")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unit_verdict"], "dead")
        self.assertTrue(
            any(row.startswith("DEAD\tpkg.orphan\t") for row in found.lines)
        )

    def test_a_scoped_miss_fails_and_names_itself(self):
        tree = make_tree(CLEAN)
        with tree:
            found = facade_graph(Path(tree.name), unit="pkg.nope")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unit-not-found")
        self.assertTrue(
            any(
                "no unit or module named 'pkg.nope'" in row
                for row in found.lines
            )
        )
        self.assertFalse(
            any(row.startswith("UNIT\t") for row in found.lines),
            found.lines,
        )


class WholeFormTests(unittest.TestCase):
    def test_the_whole_form_lists_every_unit(self):
        tree = make_tree(CLEAN)
        with tree:
            found = facade_graph(Path(tree.name), show_all=True)
        self.assertEqual(found.status, "PASS")
        # A plain live singleton stands in the whole form; it
        # stands nowhere in the summary.
        self.assertIn("verdict=live", unit_line(found, "pkg.lib"))


class RegistrationTests(unittest.TestCase):
    def test_the_command_carries_the_unit_positional_and_the_all_flag(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("prove", "facade-graph")
        args = {arg.name: arg for arg in command.args}
        self.assertEqual(args["unit"].kind, "positional")
        self.assertTrue(args["unit"].optional)
        self.assertEqual(args["all"].kind, "flag")
        module_name, func_name = command.handler.split(":")
        handler = getattr(importlib.import_module(module_name), func_name)
        self.assertTrue(callable(handler))


if __name__ == "__main__":
    unittest.main()
