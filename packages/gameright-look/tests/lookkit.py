import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))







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


def make_package_tree(root: Path) -> Path:
    """A Python-package tree that declares its code roots — the attrs
    shape from issue #183: src/ holds the code, design/ the docs, and
    a legacy-named scripts/ folder sits undeclared."""
    (root / "src" / "pkg").mkdir(parents=True)
    (root / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (root / "src" / "pkg" / "core.py").write_text(
        "def resolve_types(node):\n    return node\n", encoding="utf-8"
    )
    (root / "scripts").mkdir()
    (root / "scripts" / "leftover.py").write_text(
        "leftover_marker = 1\n", encoding="utf-8"
    )
    design = root / "design"
    design.mkdir()
    (design / "routes.yaml").write_text("code_roots: [src]\n", encoding="utf-8")
    (design / "overview.md").write_text(
        "# Overview\n\nThe design record mentions resolve_types in prose.\n",
        encoding="utf-8",
    )
    return root


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *argv],
        check=True, capture_output=True, text=True,
    )
