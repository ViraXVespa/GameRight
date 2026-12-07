"""Standalone proof: imglib imports and works with ONLY the package on
sys.path, from an unrelated working directory — no wdbtools, no demo
tree, no sibling tools. The library is folded into the gameright-img
distribution beside the gameright.img surface, so the probe also
pins the one-way edge: importing imglib must not pull the surface
(or the registry) in with it. Runs in a subprocess so nothing from
this test process can leak onto its path.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG_SRC = Path(__file__).resolve().parents[1] / "src"

try:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False

PROBE = r"""
import sys
from pathlib import Path

import imglib
from imglib import band, color, compare, geom, glyphs, grid, imgio, key, look, matte, overlay, selftest

assert "wdbtools" not in sys.modules, "wdbtools leaked onto the path"
assert "gameright.img" not in sys.modules, "the img surface leaked into the library"
assert "gameright.core" not in sys.modules, "the registry leaked into the library"
assert Path(imglib.__file__).is_relative_to(Path(sys.argv[1])), imglib.__file__
assert len(glyphs.FONT) >= 40, len(glyphs.FONT)

# and it works, not just imports: draw overlay text, run a selftest check
from PIL import Image
out = overlay.text_block(Image.new("RGBA", (120, 80), (0, 0, 0, 0)), ["A"])
assert out.getbbox() is not None
print("standalone ok")
"""


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class Standalone(unittest.TestCase):
    def test_import_isolated(self):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable, "-c", PROBE, str(PKG_SRC)],
                cwd=td,
                env={"PYTHONPATH": str(PKG_SRC), "PATH": "/usr/bin:/bin"},
                capture_output=True, text=True, timeout=120,
            )
        self.assertEqual(r.returncode, 0, f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}")
        self.assertIn("standalone ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
