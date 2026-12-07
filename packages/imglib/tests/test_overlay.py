"""Overlay with the bundled glyph table.

In the demo, overlay reached back into the tools tree (via boot) to
import the 5x7 FONT from a sibling tool at draw time — the one import
that kept imglib from standing alone. The table is bundled as
imglib.glyphs now; these tests prove text draws with nothing but the
package on the path.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import numpy as np
    from PIL import Image

    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class Overlay(unittest.TestCase):
    def test_text_block_draws_fill_and_shadow(self):
        from imglib import overlay

        im = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
        out = overlay.text_block(im, ["AB"], fill=(236, 214, 164))
        a = np.asarray(out)
        self.assertTrue((a[..., 3] > 0).any(), "no pixels drawn")
        rgb = a[a[..., 3] > 0][..., :3]
        self.assertIn((236, 214, 164), {tuple(px) for px in rgb.tolist()}, "fill colour missing")
        self.assertIn(overlay.SHADOW[:3], {tuple(px) for px in rgb.tolist()}, "drop shadow missing")

    def test_apply_none_is_identity_and_spec_draws(self):
        from imglib import overlay

        im = Image.new("RGBA", (160, 100), (10, 10, 10, 255))
        self.assertIs(overlay.apply(im, None), im)
        out = overlay.apply(im, {"lines": ["7"], "box": [0.2, 0.2, 0.8, 0.8]})
        self.assertEqual(out.size, im.size)
        self.assertFalse(np.array_equal(np.asarray(out), np.asarray(im)), "spec drew nothing")

    def test_cloth_centre(self):
        from imglib import overlay

        a = np.zeros((60, 100, 4), np.uint8)
        a[10:50, 40:60] = (180, 40, 40, 255)  # red cloth block, centre x = 50
        cx = overlay.cloth_centre_x(Image.fromarray(a, "RGBA"), 0, 60)
        self.assertIsNotNone(cx)
        self.assertAlmostEqual(cx, 50.0, delta=2.0)
        self.assertIsNone(overlay.cloth_centre_x(Image.new("RGBA", (100, 60), (0, 0, 0, 255)), 0, 60))


if __name__ == "__main__":
    unittest.main()
