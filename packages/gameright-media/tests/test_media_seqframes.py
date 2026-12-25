from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import unittest
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import HAVE_PIL


@unittest.skipUnless(HAVE_PIL, "Pillow not installed")
class TestSeqframesMath(unittest.TestCase):
    """The diff helpers over synthetic raw frames: identical
    frames differ by 0; a pure red frame against a pure blue
    one differs by (255 + 0 + 255) / 3 on average, 255 at
    most."""

    W, H = 160, 120

    def frame(self, rgb: tuple[int, int, int]) -> bytes:
        return bytes(rgb) * (self.W * self.H)

    def test_identical_frames(self):
        red = self.frame((255, 0, 0))
        self.assertEqual(
            seqframes.mean_abs_diff(red, red, self.W, self.H), 0.0)
        self.assertEqual(
            seqframes.max_abs_diff(red, red, self.W, self.H), 0)

    def test_red_against_blue(self):
        red, blue = self.frame((255, 0, 0)), self.frame((0, 0, 255))
        self.assertAlmostEqual(
            seqframes.mean_abs_diff(red, blue, self.W, self.H),
            170.0, places=6)
        self.assertEqual(
            seqframes.max_abs_diff(red, blue, self.W, self.H), 255)
