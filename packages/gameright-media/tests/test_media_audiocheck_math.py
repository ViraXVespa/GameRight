from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import random
import unittest
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402


class TestAudiocheckMath(unittest.TestCase):
    """The correlation engine (issue #384) against arrays whose
    alignment is known by construction — the #304 discipline: a
    checker that only agrees with itself proves nothing."""

    def test_fft_matches_naive_dft(self):
        import cmath
        import math

        data = [complex(v, 0) for v in (1, 2, 3, 4, 0, 0, 0, 0)]
        got = audiocheck_corr._fft(list(data))
        for k in range(8):
            ref = sum(data[i] * cmath.exp(-2j * math.pi * k * i / 8)
                      for i in range(8))
            self.assertAlmostEqual(got[k].real, ref.real, places=9)
            self.assertAlmostEqual(got[k].imag, ref.imag, places=9)

    def test_measure_offset_known_alignments(self):
        from array import array

        rng = random.Random(42)
        sig = array("f", [rng.uniform(-1, 1) for _ in range(40000)])
        tpl = sig[10000:15000]
        best, val = audiocheck_corr.measure_offset(sig, tpl, 10000, 3000)
        self.assertEqual((best, round(val, 4)), (10000, 1.0))
        shifted = array("f", [0.0] * 40000)
        shifted[12500:17500] = tpl
        best, val = audiocheck_corr.measure_offset(shifted, tpl, 10000, 3000)
        self.assertEqual((best, round(val, 4)), (12500, 1.0))
        other = array("f", [rng.uniform(-1, 1) for _ in range(40000)])
        _best, val = audiocheck_corr.measure_offset(other, tpl, 10000, 3000)
        self.assertLess(val, 0.3)
        # Local normalisation: a half-loud, slightly noisy copy of
        # the signal still measures at the same start.
        noisy = array("f", [0.5 * v + rng.uniform(-0.05, 0.05) for v in sig])
        best, val = audiocheck_corr.measure_offset(noisy, tpl, 10000, 3000)
        self.assertEqual(best, 10000)
        self.assertGreater(val, 0.9)
