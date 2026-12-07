"""Look find-command tests, Godot third: scripts, scenes, facade.

The generic half's tests moved to packages/gameright-look/tests in
step 4, mirroring the split; these stay with the root distribution
until step 5 moves the commands themselves.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "gameright-core" / "src"))

from wdbtools.look import (
    facade_cluster,
    gd_funcs,
    scenes_list,
    scripts_inventory,
)


GD_FILE = (
    "extends Node\n"
    "\n"
    "const MAX_HP := 10\n"
    "\n"
    "func strike(target):\n"
    "\tvar dmg := 3\n"
    "\t# inner note\n"
    "\treturn dmg\n"
    "\n"
    "## The next one's doc comment.\n"
    "func other():\n"
    "\tpass\n"
)


PY_FILE = (
    "def helper(x,\n"
    "           y=1):\n"
    '    """Doc\n'
    "dedented doc line\n"
    '    """\n'
    "    return x + y\n"
    "\n"
    "VALUE = helper(1)\n"
)


def make_tree(root: Path) -> Path:
    (root / "scripts" / "app").mkdir(parents=True)
    (root / "scripts" / "combat.gd").write_text(GD_FILE, encoding="utf-8")
    (root / "scripts" / "app.gd").write_text("extends Node\nfunc run():\n\tpass\n", encoding="utf-8")
    (root / "scripts" / "app" / "build.gd").write_text("extends RefCounted\n", encoding="utf-8")
    (root / "scripts" / "app" / "dress.gd").write_text("extends RefCounted\n# x\n", encoding="utf-8")
    (root / "scripts" / "app_extra.gd").write_text("extends Node\n", encoding="utf-8")
    (root / "tools").mkdir()
    (root / "tools" / "util.py").write_text(PY_FILE, encoding="utf-8")
    (root / "scenes").mkdir()
    (root / "scenes" / "main.tscn").write_text(
        '[ext_resource type="Script" path="res://scripts/combat.gd" id="1"]\n'
        '[node name="Main" type="Node2D"]\n'
        'script = ExtResource("1")\n'
        '[node name="Hero" type="Sprite2D" parent="."]\n',
        encoding="utf-8",
    )
    design = root / "design"
    design.mkdir()
    (design / "routes.yaml").write_text(
        "version: 1\n"
        "gates:\n"
        "  tunables:\n"
        "    file: design/tunables.md\n"
        "    when: numbers_change\n"
        "doors:\n"
        "  combat:\n"
        "    file: design/combat.md\n"
        '    read_when: "strikes, hit registration"\n'
        "    jobs:\n"
        "      melee: design/combat-melee.md\n"
        "  ui:\n"
        "    file: design/ui.md\n"
        '    read_when: "menus"\n'
        "    jobs:\n"
        "      pause: design/ui-pause.md\n"
        "      hud: design/ui-hud.md\n"
        "smokes:\n"
        '  combat: "2,4"\n',
        encoding="utf-8",
    )
    (design / "combat.md").write_text(
        "# Combat\n\nStatus: draft\n\n## Strikes\n\nBody.\n", encoding="utf-8"
    )
    (design / "combat-melee.md").write_text(
        "# Melee\n\nRead when: swinging\n\n## Rolls\n", encoding="utf-8"
    )
    return root


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name) / "tree")


class ScriptsTests(TreeCase):
    def test_inventory_lists_funcs_largest_first(self):
        found = scripts_inventory(self.root, path="scripts/combat.gd")
        joined = "\n".join(found.lines)
        self.assertIn("scripts/combat.gd bytes=", joined)
        self.assertIn("strike L5-10", joined)
        self.assertEqual(found.fields["funcs"], 2)

    def test_names_modes(self):
        named = scripts_inventory(self.root, path="scripts/combat.gd", names_only=True)
        self.assertIn("strike", "\n".join(named.lines))
        all_named = scripts_inventory(
            self.root, path="scripts/combat.gd", all_names=True
        )
        body = "\n".join(all_named.lines)
        self.assertLess(body.index("strike"), body.index("other"))

    def test_gd_funcs_sizes(self):
        funcs = gd_funcs(GD_FILE)
        self.assertEqual([f[0] for f in funcs], ["strike", "other"])
        self.assertGreater(funcs[0][3], funcs[1][3])


class SceneFacadeTests(TreeCase):
    def test_scenes_lists_nodes_and_scripts(self):
        found = scenes_list(self.root)
        joined = "\n".join(found.lines)
        self.assertEqual(found.fields["scenes"], 1)
        self.assertIn("NODE Hero type=Sprite2D parent=.", joined)
        self.assertIn("SCRIPT res://scripts/combat.gd", joined)
        empty = scenes_list(self.root, path="scripts")
        self.assertEqual(empty.status, "INFO")

    def test_facade_cluster_collects_folder_and_loose_helpers(self):
        found = facade_cluster(self.root, "scripts/app.gd")
        joined = "\n".join(found.lines)
        self.assertEqual(found.fields["siblings"], 4)
        self.assertIn("scripts/app/dress.gd", joined)
        self.assertIn("scripts/app_extra.gd", joined)
        helper = facade_cluster(self.root, "scripts/app/build.gd")
        self.assertEqual(helper.fields["siblings"], 4)  # resolves to the facade
        missing = facade_cluster(self.root, "scripts/gone.gd")
        self.assertEqual(missing.status, "INFO")


if __name__ == "__main__":
    unittest.main()
