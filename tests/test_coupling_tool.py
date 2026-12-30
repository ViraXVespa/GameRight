"""The coupling tool's derived package set (issue #1004,
GR #2924).

A consumer's coupling declaration used to carry its package
list by hand — a copy of the partner tree's distribution
set with no staleness signal, so a distribution joining the
partner broke every coupled consumer's CI at its next run,
surfacing as a resolution error in the consumer's repo.
These tests pin the cure's two halves: the set is derived
from the partner tree's own declaration (the root project's
pins read through the pyprojects that carry them), and the
declared list survives as a check — a disagreement is a
named line at setup, and where no derivation stands the
declared list stands with the note saying it stands
unchecked. The set's consumption form is the path set
(GR #2924): each package mapped to the source directories
its own declaration names, printed by the path verb as one
line a shim consumes verbatim.
"""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "coupling_tool", ROOT / "tools" / "coupling.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


coupling = _load_tool()


def _pyproject(name: str, dependencies: list[str] | None = None) -> str:
    lines = ["[project]", f'name = "{name}"', 'version = "1.0"']
    if dependencies is not None:
        deps = ", ".join(f'"{dep}"' for dep in dependencies)
        lines.append(f"dependencies = [{deps}]")
    return "\n".join(lines) + "\n"


def make_tree(files: dict[str, str]) -> tempfile.TemporaryDirectory:
    tree = tempfile.TemporaryDirectory()
    root = Path(tree.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tree


# A partner tree in the harness's shape: a root metapackage
# pinning its toolsets, one pyproject per toolset.
PARTNER_FILES = {
    "pyproject.toml": _pyproject(
        "gameright",
        ["gameright-core==1.0", "gameright-doc==1.0", "requests>=2"],
    ),
    "packages/gameright-core/pyproject.toml": _pyproject("gameright-core"),
    "packages/gameright-doc/pyproject.toml": _pyproject("gameright-doc"),
}


class DerivePackagesTests(unittest.TestCase):
    def test_the_pins_read_through_the_pyprojects(self):
        with make_tree(PARTNER_FILES) as root:
            derived, notes = coupling.derive_packages(Path(root))
        # The root first, then the pinned toolsets in pin
        # order; the third-party pin (requests) is no part
        # of the tree's own set.
        self.assertEqual(
            derived, [".", "packages/gameright-core", "packages/gameright-doc"]
        )
        self.assertEqual(notes, [])

    def test_a_distribution_joining_the_tree_enters_the_list(self):
        # The break this issue cures: a new dist joins the
        # partner (a packages/ pyproject and a pin on the
        # root) and the derived list carries it with no
        # consumer's declaration changing by hand.
        files = {
            **PARTNER_FILES,
            "pyproject.toml": _pyproject(
                "gameright",
                [
                    "gameright-core==1.0",
                    "gameright-doc==1.0",
                    "gameright-signal==1.0",
                ],
            ),
            "packages/gameright-signal/pyproject.toml": _pyproject(
                "gameright-signal"
            ),
        }
        with make_tree(files) as root:
            derived, _notes = coupling.derive_packages(Path(root))
        self.assertEqual(
            derived,
            [
                ".",
                "packages/gameright-core",
                "packages/gameright-doc",
                "packages/gameright-signal",
            ],
        )

    def test_a_tree_declaring_no_distributions_derives_nothing(self):
        with make_tree({"README.md": "# no pyprojects\n"}) as root:
            derived, notes = coupling.derive_packages(Path(root))
        self.assertIsNone(derived)
        self.assertEqual(len(notes), 1)
        self.assertIn("stands unchecked", notes[0])

    def test_a_rootless_tree_derives_its_declared_paths(self):
        files = {
            "packages/alpha/pyproject.toml": _pyproject("alpha"),
            "packages/beta/pyproject.toml": _pyproject("beta"),
        }
        with make_tree(files) as root:
            derived, notes = coupling.derive_packages(Path(root))
        self.assertEqual(derived, ["packages/alpha", "packages/beta"])
        self.assertEqual(notes, [])


class ResolvePackagesTests(unittest.TestCase):
    def partner(self, packages: list[str]) -> dict:
        return {"name": "gameright", "packages": packages}

    def test_agreement_installs_the_derived_list_quietly(self):
        carried = [".", "packages/gameright-core", "packages/gameright-doc"]
        with make_tree(PARTNER_FILES) as root:
            packages, notes = coupling.resolve_packages(
                self.partner(carried), Path(root)
            )
        self.assertEqual(packages, carried)
        self.assertEqual(notes, [])

    def test_a_stale_declaration_is_named_and_the_tree_wins(self):
        # The incident's shape: the declaration predates a
        # distribution the tree now carries. The setup names
        # the disagreement and installs the tree's set, so
        # the failure never reaches a CI resolution step.
        carried = [".", "packages/gameright-core"]
        with make_tree(PARTNER_FILES) as root:
            packages, notes = coupling.resolve_packages(
                self.partner(carried), Path(root)
            )
        self.assertEqual(
            packages, [".", "packages/gameright-core", "packages/gameright-doc"]
        )
        self.assertEqual(len(notes), 1)
        self.assertIn("disagrees", notes[0])
        self.assertIn("packages/gameright-doc", notes[0])

    def test_a_declaration_naming_what_the_tree_dropped_is_named(self):
        carried = [
            ".",
            "packages/gameright-core",
            "packages/gameright-doc",
            "packages/gameright-gone",
        ]
        with make_tree(PARTNER_FILES) as root:
            packages, notes = coupling.resolve_packages(
                self.partner(carried), Path(root)
            )
        self.assertNotIn("packages/gameright-gone", packages)
        self.assertEqual(len(notes), 1)
        self.assertIn("packages/gameright-gone", notes[0])

    def test_no_derivation_leaves_the_declared_list_standing(self):
        carried = [".", "packages/gameright-core"]
        with make_tree({"README.md": "# nothing declared\n"}) as root:
            packages, notes = coupling.resolve_packages(
                self.partner(carried), Path(root)
            )
        self.assertEqual(packages, carried)
        self.assertEqual(len(notes), 1)
        self.assertIn("stands unchecked", notes[0])


def _src_pyproject(name: str) -> str:
    return (
        _pyproject(name)
        + "\n[tool.setuptools.packages.find]\n"
        + 'where = ["src"]\nnamespaces = true\n'
    )


# The harness's standing shape: the root a pure metapackage
# (an explicit empty package list), each toolset src-layout.
PATH_FILES = {
    "pyproject.toml": _pyproject(
        "gameright", ["gameright-core==1.0", "gameright-doc==1.0"]
    )
    + "\n[tool.setuptools]\npackages = []\n",
    "packages/gameright-core/pyproject.toml": _src_pyproject("gameright-core"),
    "packages/gameright-doc/pyproject.toml": _src_pyproject("gameright-doc"),
}


class PathSetTests(unittest.TestCase):
    def partner(self) -> dict:
        return {
            "name": "gameright",
            "packages": [".", "packages/gameright-core",
                         "packages/gameright-doc"],
        }

    def test_the_path_set_is_each_packages_declared_src(self):
        import os

        with make_tree(PATH_FILES) as root:
            joined, notes = coupling.path_set(self.partner(), Path(root))
        expected = os.pathsep.join([
            str((Path(root) / "packages" / "gameright-core" / "src").resolve()),
            str((Path(root) / "packages" / "gameright-doc" / "src").resolve()),
        ])
        self.assertEqual(joined, expected)
        self.assertEqual(notes, [])

    def test_the_retired_venv_machinery_is_gone(self):
        for name in ("_venv_coupled_to", "_venv_python",
                     "_install_editable", "_write_marker", "MARKER"):
            self.assertFalse(hasattr(coupling, name), name)


if __name__ == "__main__":
    unittest.main()
