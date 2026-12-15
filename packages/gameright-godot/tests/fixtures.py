"""Fixture Godot trees with known dupes / dead code planted, built in
throwaway directories (the demo selftests' style: never live code)."""
from __future__ import annotations

import io
import json
from pathlib import Path

from gameright.core import cli


def run_cli(argv, log_root, *, lines: bool = False):
    """Run the CLI in-process against a throwaway log root.

    The one shared copy of the wrapper the godot suites used to
    redefine per test class (F-007). The copies differed on exactly
    two axes, both explicit here: the log root each class supplies,
    and whether the caller wants the output split into lines
    (``lines=True``) or as one string.
    """
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=Path(log_root))
    out = stream.getvalue()
    return code, out.splitlines() if lines else out


def write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def dupes_tree(root: Path) -> Path:
    """Two exact-dupe funcs, a shape pair, an unrolled run, and a quiet file."""
    write(root, "scripts/a.gd", """extends RefCounted

static func shared_work(v: int) -> int:
\tvar total := v + 1
\ttotal = total * 2
\ttotal = total - 3
\treturn total

static func shape_one(alpha: int) -> int:
\tvar acc := alpha + 1
\tacc = acc * 3
\tacc = acc - 2
\treturn acc
""")
    write(root, "scripts/b.gd", """extends RefCounted

static func other_name(v: int) -> int:
\tvar total := v + 1
\ttotal = total * 2
\ttotal = total - 3
\treturn total

static func shape_two(beta: int) -> int:
\tvar sum := beta + 1
\tsum = sum * 3
\tsum = sum - 2
\treturn sum
""")
    write(root, "scripts/run.gd", """extends Node

func build() -> void:
\tspawn(1)
\tspawn(2)
\tspawn(3)
\tspawn(4)

func spawn(n: int) -> void:
\tpass
""")
    # A data table and a loop: the fix, not the smell — must stay quiet.
    write(root, "scripts/quiet.gd", """extends RefCounted

const TABLE := [
\t{"name": "a", "hp": 1},
\t{"name": "b", "hp": 2},
\t{"name": "c", "hp": 3},
]

static func total_hp() -> int:
\tvar t := 0
\tfor row in TABLE:
\t\tt += row["hp"]
\treturn t
""")
    return root


def unused_tree(root: Path) -> Path:
    """A tiny project: a scene-rooted main, a helper with a dead func and a
    dead const, a held func, a string-named func, and an orphan file."""
    write(root, "project.godot", """[application]
run/main_scene="res://scenes/main.tscn"
""")
    write(root, "scenes/main.tscn", """[gd_scene format=3]
[ext_resource type="Script" path="res://scripts/main.gd" id="1"]
[node name="Main" type="Node"]
script = ExtResource("1")
[connection signal="pressed" from="." to="." method="_on_pressed"]
""")
    write(root, "scripts/main.gd", """extends Node
const Helper := preload("res://scripts/helper.gd")
const C := preload("res://scripts/c.gd")

func _ready() -> void:
\tHelper.used_fn()
\tC.called_fn()

func _on_pressed() -> void:
\tHelper.used_fn()
""")
    write(root, "scripts/helper.gd", """extends RefCounted

const NEVER_CONST := 7

static func used_fn() -> void:
\tpass

static func dead_fn() -> void:
\tvar x := 1
\tprint(x)
""")
    write(root, "scripts/c.gd", """extends RefCounted

static func called_fn() -> void:
\tpass

static func held_fn() -> void:
\tpass
""")
    write(root, "scripts/orphan.gd", """extends RefCounted

static func lonely_fn() -> void:
\tpass
""")
    write(root, "tools/data/unused_hold.json",
          json.dumps({"hold": [{"path": "scripts/c.gd", "name": "held_fn", "why": "fixture hold"}]}))
    return root


DEPS_POLICY = """# fixture dependency policy
groups:
  combat: ["scripts/combat/**"]
  debug: ["scripts/debug/**"]
  numbers: ["scripts/data/**"]
  player: ["scripts/world/**"]
forbidden:
  combat:
    - debug
"""


def deps_tree(root: Path, policy: str | None = DEPS_POLICY) -> Path:
    """A tiny project with one cross-group edge the default policy
    forbids (combat -> debug), one intra-group edge, one permitted
    cross-group edge (player -> combat), a grouped leaf, and one
    script no group claims. Tests rewrite the policy per case."""
    write(root, "project.godot", """[application]
run/main_scene="res://scenes/main.tscn"
""")
    write(root, "scripts/combat/hit.gd", """extends RefCounted
const Util := preload("res://scripts/combat/util.gd")
const Dbg := preload("res://scripts/debug/dbg.gd")

static func land() -> void:
\tUtil.help()
\tDbg.note()
""")
    write(root, "scripts/combat/util.gd", """extends RefCounted

static func help() -> void:
\tpass
""")
    write(root, "scripts/debug/dbg.gd", """extends RefCounted

static func note() -> void:
\tpass
""")
    write(root, "scripts/world/player.gd", """extends RefCounted
const Hit := preload("res://scripts/combat/hit.gd")

static func act() -> void:
\tHit.land()
""")
    write(root, "scripts/data/leaf.gd", """extends RefCounted

static func value() -> int:
\treturn 1
""")
    write(root, "scripts/misc.gd", """extends RefCounted

static func loose() -> void:
\tpass
""")
    if policy is not None:
        write(root, "design/deps.yaml", policy)
    return root
