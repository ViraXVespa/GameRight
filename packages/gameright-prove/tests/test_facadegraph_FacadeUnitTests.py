import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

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
            found = facade_graph(Path(tree.name), show_all=True)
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
            whole = facade_graph(Path(tree.name), show_all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("pkg.orphan", found.fields["dead_units"])
        # The default form is the summary (issue #2717): the dead
        # set is named in its one line; the per-unit DEAD line
        # stands in the whole form.
        self.assertTrue(
            any(
                row.startswith("facade-graph: dead unit(s)")
                and "pkg.orphan" in row
                for row in found.lines
            )
        )
        self.assertTrue(
            any(row.startswith("DEAD\tpkg.orphan\t") for row in whole.lines)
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
            found = facade_graph(Path(tree.name), show_all=True)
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
            found = facade_graph(Path(tree.name), show_all=True)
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
            found = facade_graph(Path(tree.name), show_all=True)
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
