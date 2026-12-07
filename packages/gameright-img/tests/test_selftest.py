"""Run imglib's own synthetic self-test (imglib.selftest) as a unit test.

The self-test is part of the library: small synthetic images exercising
keying, remap, diff, layout, contrast, halo, motion, template find,
shrink/grid/pixelate. It came with the library from the demo tools.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class SelfTest(unittest.TestCase):
    def test_selftest_all_pass(self):
        from imglib import selftest

        results = selftest.run()
        self.assertTrue(results, "selftest returned no checks")
        failed = [f"{name}: {detail}" for name, ok, detail in results if not ok]
        self.assertEqual(failed, [], "imglib selftest failures:\n" + "\n".join(failed))


if __name__ == "__main__":
    unittest.main()
