"""The correlation engine under ``gameright media audiocheck``:
a pure-Python FFT, the linear cross-correlation it powers, and
the locally normalised template search (issue #384).

This toolset carries no numeric dependency, so the correlation
is computed here from first principles: zero-padded FFT
cross-correlation over the search region, with each candidate
start's score normalised by the energy of the delivered window
it would cover and of the template — the production script's
locally normalised cross-correlation, whose 1.0 is an exact
match of the template at that start, whatever the loudness.
"""
from __future__ import annotations

import cmath
import math
from array import array

from .clip import ClipError


def _fft(a: list[complex]) -> list[complex]:
    """In-place iterative radix-2 FFT (forward, -2pi i)."""
    n, j = len(a), 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    size = 2
    while size <= n:
        half = size // 2
        step = cmath.exp(-2j * math.pi / size)
        for base in range(0, n, size):
            w = 1 + 0j
            for k in range(base, base + half):
                v = a[k + half] * w
                a[k + half] = a[k] - v
                a[k] = a[k] + v
                w *= step
        size *= 2
    return a


def _xcorr(region: array, tpl: array) -> list[float]:
    """corr[L] = sum_i region[L+i] * tpl[i] wherever the template
    fits inside the region (linear, via zero-padded FFT)."""
    n = 1
    while n < len(region) + len(tpl):
        n *= 2
    f = _fft([complex(v, 0) for v in region] + [0j] * (n - len(region)))
    g = _fft([complex(v, 0) for v in tpl] + [0j] * (n - len(tpl)))
    back = _fft([v.conjugate() for v in
                 [x * y.conjugate() for x, y in zip(f, g)]])
    return [back[i].conjugate().real / n
            for i in range(len(region) - len(tpl) + 1)]


def measure_offset(fin: array, tpl: array, expect: int,
                   search: int) -> tuple[int, float]:
    """(best start, its locally normalised correlation) for the
    template in the delivered samples, over starts in
    [expect - search, expect + search]."""
    lo = max(0, expect - search)
    hi = min(len(fin) - len(tpl), expect + search)
    if hi < lo:
        raise ClipError("the search window falls outside the delivered audio")
    region = fin[lo: hi + len(tpl)]
    corr = _xcorr(region, tpl)
    cs = [0.0]
    for v in region:
        cs.append(cs[-1] + v * v)
    energy = sum(v * v for v in tpl)
    best, best_val = lo, -2.0
    for lag, raw in enumerate(corr):
        win = cs[lag + len(tpl)] - cs[lag]
        val = raw / math.sqrt(win * energy) if win > 0 and energy > 0 else 0.0
        if val > best_val:
            best, best_val = lo + lag, val
    return best, best_val


def rms_window(samples: array, at: int, width: int) -> float:
    """Root-mean-square of ``width`` samples starting at ``at``."""
    seg = samples[at: at + width]
    return math.sqrt(sum(v * v for v in seg) / len(seg)) if seg else 0.0
