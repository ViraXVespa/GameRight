"""The extracted gameright-look package (packages/gameright-look).

Layout checks are stdlib-only and always run. The behavioural check
runs the look toolset's generic half in a subprocess with only
gameright-look and gameright-core on the path: the generic commands
must import and work without wdbtools — a toolset distribution stands
on core alone, never back on the root distribution it was extracted
from. (Its commands reach the registry only through the
``gameright.commands`` entry point — see gameright.look.definitions
— never by core importing it.) The look group's Godot third (scenes,
facade, scripts) split out with this half in step 4 and moved into
the Godot toolset in step 5, so unlike the doc and media extractions
this one splits a module instead of moving it: the checks below pin
both halves of that seam.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-look"
CORE = ROOT / "packages" / "gameright-core"
MODULES = ("__init__", "context", "definitions", "look")

STANDALONE_SCRIPT = r"""
import sys
import tempfile
from pathlib import Path

from gameright.core.registry import Registry
from gameright.look import context, definitions, look

assert "wdbtools" not in sys.modules, "gameright-look imported wdbtools at import time"

registry = Registry()
definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "look about", "look changed", "look context", "look func",
    "look output", "look route", "look stat", "look summary", "look xref",
], ids

assert look.decl_span(["func strike():", "\tpass", "func other():", "\tpass"], "strike", python=False) == (0, 2)
with tempfile.TemporaryDirectory() as tmp:
    target = Path(tmp) / "a.txt"
    target.write_text("one\ntwo\n", encoding="utf-8")
    found = look.stat_paths(Path(tmp), "a.txt")
    assert found.fields["files"] == 1 and found.fields["bytes"] == 8, found.fields
    packet = context.build_packet(Path(tmp), "zzzqqq", registry)
    assert packet.matches == 0  # unknown target degrades to a packet, not an error

print("STANDALONE OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/look/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "look" / f"{mod}.py").is_file(), mod)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.look is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_point_and_core_dep(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-look")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        self.assertEqual(data["project"]["dependencies"], ["gameright-core"])
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(entry_points, {"look": "gameright.look.definitions:register"})

    def test_context_moved_not_copied(self):
        self.assertFalse(
            (ROOT / "src" / "wdbtools" / "context.py").exists(),
            "src/wdbtools/context.py still exists — move, don't copy",
        )

    def test_look_module_split_at_the_seam(self):
        generic = (PKG / "src" / "gameright" / "look" / "look.py").read_text(encoding="utf-8")
        godot_pkg = ROOT / "packages" / "gameright-godot"
        godot = (godot_pkg / "src" / "gameright" / "godot" / "look.py").read_text(encoding="utf-8")
        for name in ("xref_search", "func_lookup", "route_card", "stat_paths", "changed_list"):
            self.assertIn(f"def {name}", generic, name)
            self.assertNotIn(f"def {name}", godot, name)
        for name in ("scenes_list", "facade_cluster", "scripts_inventory", "gd_funcs"):
            self.assertIn(f"def {name}", godot, name)
            self.assertNotIn(f"def {name}", generic, name)
        godot_defs = (
            godot_pkg / "src" / "gameright" / "godot" / "definitions" / "look.py"
        ).read_text(encoding="utf-8")
        self.assertIn('handler="gameright.godot.look:scenes"', godot_defs)
        self.assertNotIn('name="xref"', godot_defs)
        # The Godot third moved, not copied: no look module remains
        # in the root distribution.
        self.assertFalse((ROOT / "src" / "wdbtools" / "look.py").exists())
        self.assertFalse((ROOT / "src" / "wdbtools" / "definitions" / "look.py").exists())


class StandaloneLook(unittest.TestCase):
    def test_look_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": f"{PKG / 'src'}:{CORE / 'src'}",
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("STANDALONE OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
