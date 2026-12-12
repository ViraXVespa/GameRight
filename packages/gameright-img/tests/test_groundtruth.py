"""Ground-truth keying: the keyer against a scene whose correct keying is
known by construction (F-091 — the golden set's truths are the keyer's own
output, so they detect drift, never correctness; see test_keytest.py).

The scene is built only from the compositing equation I = a*F + (1-a)*B;
the keyer is never consulted while building it:

  plate  flat magenta B = (230, 20, 200) everywhere
  disc   centre (78, 82), r <= 20: paint F = (40, 160, 70) at a = 1
  ring   20 < r <= 32 around the disc: the same F at a = 0.45. The ring
         is thin on purpose, like a glow rim: every ring pixel sits
         within DEEP x band of plate or solid paint, the only place a
         partial alpha is recoverable at all — a wide translucent area
         is indistinguishable from pink paint, by the keyer's design
  slab   a rectangle of F1 = (100, 105, 115) at a = 1, one edge sampled
         pixel by pixel

What this case CAN prove, and asserts:

  - the plate is identified exactly (the run's stats name B's hex);
  - opaque paint keys exactly: alpha 255 and the paint's own RGB, over
    the whole disc and the slab's interior;
  - plate keys exactly: alpha 0 and the RGBA pixel all zero, away from
    the art;
  - a hard edge lands where it was built: the sampled row steps
    0 -> 255 at the constructed boundary pixel;
  - the ring's partial alpha is recovered within the keyer's own
    documented noise policy: solve_alpha lifts alpha by the floor
    NOISE_K * sigma * 1.6 / |F - B| (sigma from the run's stats), so
    the recovered alpha may sit below the constructed 0.45 by that
    floor's share, f(1-A)/(1-f), plus a small colour-carry slack;
  - the ring's premultiplied colour a*RGB matches the constructed A*F
    to within the plate-field error (the keyer unmixed against its
    inpainted B(x), not the constructed B): mean 6, max 10 codes.

What it CANNOT prove: anything about drifting, noisy or JPEG-degraded
plates, textured or plate-coloured paint, thin structures or enclosed
pockets. The golden set pins the keyer's behaviour on those, but only
against itself; correctness there stays unproven until a construction
covers it.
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

B = (230, 20, 200)      # the plate, by construction
F = (40, 160, 70)       # disc + ring paint
F1 = (100, 105, 115)    # slab paint
A = 0.45                # ring alpha, by construction


def constructed_plate() -> Image.Image:
    """The scene above, composited in float and rounded once to uint8
    (rounding moves any pixel by at most half a code, far under every
    tolerance asserted below)."""
    h = w = 240
    yy, xx = np.mgrid[:h, :w].astype(np.float64)
    r = np.sqrt((xx - 78.0) ** 2 + (yy - 82.0) ** 2)
    alpha = np.zeros((h, w))
    paint = np.zeros((h, w, 3))
    core = r <= 20.0
    ring = (r > 20.0) & (r <= 32.0)
    slab = (xx >= 150) & (xx < 216) & (yy >= 30) & (yy < 96)
    alpha[core] = 1.0
    paint[core] = F
    alpha[ring] = A
    paint[ring] = F
    alpha[slab] = 1.0
    paint[slab] = F1
    comp = alpha[..., None] * paint + (1.0 - alpha[..., None]) * np.array(B, np.float64)
    return Image.fromarray(np.rint(comp).astype(np.uint8), "RGB")


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class GroundTruthKeytest(unittest.TestCase):
    def test_keyer_against_constructed_truth(self):
        from imglib import matte

        keyed, stats = matte.key(constructed_plate())
        out = np.asarray(keyed).astype(np.float64)
        oa = out[..., 3]
        h = w = 240
        yy, xx = np.mgrid[:h, :w].astype(np.float64)
        r = np.sqrt((xx - 78.0) ** 2 + (yy - 82.0) ** 2)
        core = r <= 20.0
        ring = (r > 20.0) & (r <= 32.0)

        self.assertEqual(stats["plate"], "#%02X%02X%02X" % B)
        # opaque paint keys exactly: alpha 255 and the paint's own colour
        self.assertTrue((oa[core] == 255).all(), "disc alpha not exactly 255")
        self.assertTrue((out[..., :3][core] == np.array(F)).all(), "disc colour not exactly the paint")
        inner = (xx >= 154) & (xx < 212) & (yy >= 34) & (yy < 92)
        self.assertTrue((oa[inner] == 255).all(), "slab alpha not exactly 255")
        self.assertTrue((out[..., :3][inner] == np.array(F1)).all(), "slab colour not exactly the paint")
        # plate keys exactly: the whole RGBA pixel is zero away from the art
        away = (r > 38) & ~((xx >= 144) & (xx < 222) & (yy >= 24) & (yy < 102))
        away[:6, :] = away[-6:, :] = False
        away[:, :6] = away[:, -6:] = False
        self.assertTrue((out[away] == 0).all(), "plate did not key to all-zero RGBA")
        # the hard edge lands on the constructed boundary pixel (slab edge x = 150, mid-height row)
        self.assertTrue((oa[63, 144:150] == 0).all(), "plate side of the slab edge not 0")
        self.assertTrue((oa[63, 150:157] == 255).all(), "paint side of the slab edge not 255")
        # the ring's partial alpha, within the documented noise floor + carry slack
        floor = min(matte.NOISE_K * stats["sigma"] * 1.6
                    / float(np.linalg.norm(np.array(F) - np.array(B))), 0.3)
        tol = floor * (1.0 - A) / (1.0 - floor) + 0.02
        ra = oa[ring] / 255.0
        self.assertLessEqual(float(np.abs(ra - A).max()), tol, "ring alpha outside the noise-floor bound")
        self.assertLessEqual(float(np.abs(ra - A).mean()), tol, "ring alpha mean outside the noise-floor bound")
        # the ring's premultiplied colour matches the constructed A*F (plate-field bound)
        pm = (oa[..., None] / 255.0) * out[..., :3]
        d = np.abs(pm[ring] - A * np.array(F, np.float64))
        self.assertLessEqual(float(d.mean()), 6.0, "ring premultiplied colour drifted (mean)")
        self.assertLessEqual(float(d.max()), 10.0, "ring premultiplied colour drifted (max)")
        # the unmixed colour stays the paint's, loosely: the floored alpha
        # rescales it by A/a and the plate field adds its error; a wrong
        # carried colour (the slab's, say) would break this by multiples
        du = np.abs(out[..., :3][ring] - np.array(F, np.float64))
        self.assertLessEqual(float(du.max()), 24.0, "ring unmixed colour is not the paint's")


if __name__ == "__main__":
    unittest.main()
