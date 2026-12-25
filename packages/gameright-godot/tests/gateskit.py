from unittest import mock
from gameright.godot import gates as gates_mod
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src"))

from gameright.godot.gates import (
    GodotRun,
    _baseline_rows,
    _smoke_argv,
    _smoke_fatal,
    build_gate,
    gd_load,
    godot_bin,
    godot_import,
    parse_warn_log,
    smoke_fatal_lines,
    smoke_flag_pattern,
    smoke_phases_for,
    smokes,
    warnscan,
)








GODOT = godot_bin()


REPO_ROOT = Path(__file__).resolve().parents[1]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_project(root: Path, *, main: bool = False) -> Path:
    body = 'config_version=5\n[application]\nconfig/name="t"\n'
    if main:
        body += 'run/main_scene="res://main.tscn"\n'
    body += '[autoload]\nAuto="*res://auto.gd"\n'
    write(root, "project.godot", body)
    write(root, "auto.gd", "extends Node\nvar val := 1\n")
    write(root, "good.gd", "extends Node\nfunc f() -> int:\n\treturn Auto.val\n")
    return root


MAIN_GD = """extends Node

func _ready() -> void:
\tvar args := OS.get_cmdline_user_args()
\tif "--wdb-phase1-smoke" in args:
\t\tprint("P1: boot_ok=true")
\t\tget_tree().quit(0)
\telif "--wdb-phase2-smoke" in args:
\t\tprinterr("P2: boot_ok=false")
\t\tget_tree().quit(0)
"""


CUSTOM_MAIN_GD = """extends Node

func _ready() -> void:
\tvar args := OS.get_cmdline_user_args()
\tif "--acme-phase1-check" in args:
\t\tprint("P1: boot_ok=true")
\t\tget_tree().quit(0)
\telif "--wdb-phase1-smoke" in args:
\t\tprinterr("P1: boot_ok=false")
\t\tget_tree().quit(0)
"""


MAIN_TSCN = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node"]
script = ExtResource("1")
"""


class WarnscanSelectionCase(unittest.TestCase):
    """The run-selection surface (issue #549, the demo's --areas /
    --list / --repeat / --out-md in this scan's own terms): the
    scan's areas are its runs (import, boot) — selectable, listable,
    repeatable — and the document output writes the findings as
    Markdown. The scoped-baseline edge is pinned too: a partial
    scan refreshes the areas it ran and keeps an existing
    baseline's rows for the areas it did not. Runs are faked at
    the _run_godot seam, like the scoped-baseline tests."""

    IMPORT_WARN = (
        "WARNING: unused local 'x' in function\n"
        "   at: GDScript::reload (res://scripts/a.gd:12)\n"
    )
    IMPORT_WARN_2 = (
        "WARNING: a different import warning\n"
        "   at: GDScript::reload (res://scripts/b.gd:3)\n"
    )
    BOOT_WARN = "WARNING: boot-time wobble\n   at: f (res://main.gd:7)\n"
    BOOT_ERROR = "ERROR: boot-time boom\n   at: f (res://main.gd:7)\n"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fake_exe = str(Path(__file__).resolve())

    def _project(self, name="proj", *, main=True):
        return make_project(Path(self._tmp.name) / name, main=main)

    @staticmethod
    def _run(text, exit_code=0):
        return GodotRun(exit_code, False, 1, text, "")

    def _scan(self, root, queue, **kw):
        results = list(queue)
        calls = []

        def fake_run(exe, root_, argv, timeout):
            calls.append(argv)
            return results.pop(0)

        with mock.patch.object(gates_mod.runner, "_run_godot", side_effect=fake_run):
            found = warnscan(root, godot=self.fake_exe, timeout=10, **kw)
        return found, calls

    def _no_run_scan(self, root, **kw):
        with mock.patch.object(
            gates_mod.runner, "_run_godot", side_effect=AssertionError("ran Godot")
        ):
            return warnscan(root, godot=self.fake_exe, timeout=10, **kw)

    # --list ------------------------------------------------------
