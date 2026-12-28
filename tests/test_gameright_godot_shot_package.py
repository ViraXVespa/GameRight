"""The extracted gameright-godot-shot package (packages/gameright-godot-shot).

The behavioural checks
run the shot toolset in a subprocess with only gameright-godot-shot
and its declared foundation (gameright-core) on the path: the shot
commands must import and work without wdbtools — a toolset
distribution stands on its declared dependencies alone, never back
on the root distribution it was extracted from. (Its commands reach
the registry only through the ``gameright.commands`` entry point —
see gameright.godot_shot.definitions — never by core importing it.)

The package also carries the group's own stdlib PNG codec
(``gameright.godot_shot.pngimg``): the probe below proves the codec
stands alone and never reaches for imglib — the shot group's
deliberate duplication, kept by the step-4 img split and by this
extraction.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-godot-shot"
CORE = ROOT / "packages" / "gameright-core"
PROVE = ROOT / "packages" / "gameright-prove"

STANDALONE_SCRIPT = r"""
import sys

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.godot_shot import definitions as shot_definitions
from gameright.prove.prove import contracts_check

assert "wdbtools" not in sys.modules, "gameright-godot-shot imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
shot_definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
for wanted in ("shot about", "doc changelog"):
    assert wanted in ids, ids

# The contract check passes over the partial registry: every handler
# here resolves from core + this package alone.
found = contracts_check(registry)
assert found.status == "PASS", found.lines

print("STANDALONE OK")
"""

CODEC_PROBE = r"""
import sys
import tempfile
from pathlib import Path

from gameright.godot_shot import pngimg

assert "wdbtools" not in sys.modules, "wdbtools leaked into the codec"
assert "imglib" not in sys.modules, "the codec reached for imglib"
assert "gameright.core" not in sys.modules, "the registry leaked into the codec"
assert "gameright.godot_shot.driver" not in sys.modules, "the toolset leaked into the codec"

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "probe.png"
    pngimg.write(path, pngimg.Image(2, 2, bytes((10, 20, 30, 255)) * 4))
    assert pngimg.png_size(path) == (2, 2)

print("CODEC OK")
"""


class StandaloneShot(unittest.TestCase):
    def test_shot_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": ":".join(
                        str(p / "src") for p in (PKG, CORE, PROVE)
                    ),
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("STANDALONE OK", result.stdout)

    def test_codec_stands_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", CODEC_PROBE],
                env={
                    "PYTHONPATH": str(PKG / "src"),
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("CODEC OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
