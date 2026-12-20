"""The extracted gameright-look package (packages/gameright-look).

The behavioural check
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
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-look"
CORE = ROOT / "packages" / "gameright-core"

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
