"""GR #2924: registry.pathfind — the coupled tree's discovery.

The planted fake tree is the specimen: a root pyproject
naming the metapackage, a packages/gameright-core naming
gameright-core, and one provider package whose registrar
module stands as a file under its declared src dir. The
tree's entry points read from its own declarations; its
registrars load by path; the merge serves installed first
and admits only the tree providers no installed entry point
carries; and a layout that is not a tree (an installed
site-packages shape) stands as no tree at all.
"""
from __future__ import annotations

import importlib.metadata
import sys
import tempfile
import unittest
from pathlib import Path

from gameright.core.registry import model, pathfind


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fake_tree(root: Path) -> Path:
    _write(
        root / "pyproject.toml",
        '[project]\nname = "gameright"\nversion = "9.9.9"\n'
        'dependencies = ["gameright-core", "gameright-fake"]\n'
        "[tool.setuptools]\npackages = []\n",
    )
    core = root / "packages" / "gameright-core"
    _write(
        core / "pyproject.toml",
        '[project]\nname = "gameright-core"\nversion = "9.9.9"\n'
        "[tool.setuptools.packages.find]\n"
        'where = ["src"]\nnamespaces = true\n',
    )
    fake = root / "packages" / "gameright-fake"
    _write(
        fake / "pyproject.toml",
        '[project]\nname = "gameright-fake"\nversion = "9.9.9"\n'
        '[project.entry-points."gameright.commands"]\n'
        'fake = "fakeprov:register"\n'
        "[tool.setuptools.packages.find]\n"
        'where = ["src"]\nnamespaces = true\n',
    )
    _write(
        fake / "src" / "fakeprov.py",
        "def register(registry):\n"
        "    registry.add('fake.thing', 'a planted command')\n",
    )
    return root


class FakeRegistry:
    def __init__(self) -> None:
        self.ids: list[str] = []

    def add(self, command_id: str, _help: str) -> None:
        self.ids.append(command_id)


class CoupledTreeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = _fake_tree(Path(self.tmp.name) / "tree")

    def tearDown(self) -> None:
        self.tmp.cleanup()
        sys.modules.pop("fakeprov", None)
        for entry in list(sys.path):
            if "gameright-fake" in entry:
                sys.path.remove(entry)

    def test_the_tree_stands_from_its_own_declarations(self) -> None:
        anchor = (
            self.root
            / "packages" / "gameright-core" / "src"
            / "gameright" / "core" / "registry" / "model.py"
        )
        self.assertEqual(pathfind.coupled_tree(anchor), self.root)

    def test_a_non_tree_layout_stands_as_no_tree(self) -> None:
        site = Path(self.tmp.name) / "site-packages"
        anchor = site / "gameright" / "core" / "registry" / "model.py"
        anchor.parent.mkdir(parents=True)
        self.assertIsNone(pathfind.coupled_tree(anchor))

    def test_entry_points_read_the_trees_declarations(self) -> None:
        entries = pathfind.tree_entry_points(self.root)
        self.assertEqual([e.name for e in entries], ["fake"])
        entry = entries[0]
        self.assertEqual(entry.dist, "gameright-fake")
        self.assertEqual(entry.module, "fakeprov")
        self.assertEqual(entry.attr, "register")
        self.assertEqual(
            entry.package_dir, self.root / "packages" / "gameright-fake"
        )

    def test_a_tree_registrar_loads_by_path_and_registers(self) -> None:
        entry = pathfind.tree_entry_points(self.root)[0]
        registrar = pathfind.load_tree_registrar(entry)
        registry = FakeRegistry()
        registrar(registry)
        self.assertEqual(registry.ids, ["fake.thing"])

    def test_a_missing_load_time_dep_refuses_in_plain_words(self) -> None:
        fake = self.root / "packages" / "gameright-fake"
        _write(
            fake / "src" / "fakeprov.py",
            "import no_such_module_anywhere_2924\n"
            "def register(registry):\n    pass\n",
        )
        entry = pathfind.tree_entry_points(self.root)[0]
        with self.assertRaises(ModuleNotFoundError) as caught:
            pathfind.load_tree_registrar(entry)
        text = str(caught.exception)
        self.assertIn("no_such_module_anywhere_2924", text)
        self.assertIn("gameright-fake", text)
        self.assertIn("by path", text)

    def test_declaration_for_reads_the_trees_bundled_data(self) -> None:
        fake = self.root / "packages" / "gameright-fake"
        _write(fake / "src" / "fakeprov" / "data" / "providers.toml", "x = 1\n")
        entry = pathfind.tree_entry_points(self.root)[0]
        found = pathfind.declaration_for(entry, "providers.toml")
        self.assertEqual(
            found, fake / "src" / "fakeprov" / "data" / "providers.toml"
        )


class _FakeEntryPoint:
    def __init__(self, name: str, registrar) -> None:
        self.name = name
        self._registrar = registrar

    def load(self):
        return self._registrar


class MergeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = _fake_tree(Path(self.tmp.name) / "tree")
        self._tree = pathfind.coupled_tree
        self._entry_points = importlib.metadata.entry_points

    def tearDown(self) -> None:
        pathfind.coupled_tree = self._tree
        importlib.metadata.entry_points = self._entry_points
        self.tmp.cleanup()
        sys.modules.pop("fakeprov", None)

    def _plant_installed(self, eps: list[_FakeEntryPoint]) -> None:
        importlib.metadata.entry_points = lambda group=None: list(eps)

    def test_the_tree_provider_stands_when_nothing_is_installed(self) -> None:
        pathfind.coupled_tree = lambda: self.root
        self._plant_installed([])
        registry = FakeRegistry()
        for registrar in model._provider_registrars():
            registrar(registry)
        self.assertEqual(registry.ids, ["fake.thing"])

    def test_an_installed_name_wins_over_the_trees(self) -> None:
        def installed_registrar(registry: FakeRegistry) -> None:
            registry.add("installed.thing", "the installed form")

        pathfind.coupled_tree = lambda: self.root
        self._plant_installed([_FakeEntryPoint("fake", installed_registrar)])
        registry = FakeRegistry()
        for registrar in model._provider_registrars():
            registrar(registry)
        self.assertEqual(registry.ids, ["installed.thing"])

    def test_no_tree_means_the_installed_form_alone(self) -> None:
        pathfind.coupled_tree = lambda: None
        self._plant_installed([])
        self.assertEqual(model._provider_registrars(), [])

    def test_a_register_walk_missing_a_module_refuses_plainly(self) -> None:
        def broken_registrar(registry: FakeRegistry) -> None:
            raise ModuleNotFoundError(
                "No module named 'no_such_module_anywhere_2924'",
                name="no_such_module_anywhere_2924",
            )

        pathfind.coupled_tree = lambda: None
        self._plant_installed([_FakeEntryPoint("fake", broken_registrar)])
        (registrar,) = model._provider_registrars()
        with self.assertRaises(ModuleNotFoundError) as caught:
            registrar(FakeRegistry())
        text = str(caught.exception)
        self.assertIn("no_such_module_anywhere_2924", text)
        self.assertIn("provider fake", text)


if __name__ == "__main__":
    unittest.main()
