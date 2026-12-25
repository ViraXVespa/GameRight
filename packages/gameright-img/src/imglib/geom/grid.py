from __future__ import annotations
import numpy as np
from PIL import Image


GRID_AGREE = 0.9  # share of tiles whose own comb peak sits within 3% of the grid pitch


def _comb(p: np.ndarray, pitches: np.ndarray) -> np.ndarray:
    """Complex comb response per pitch of a mean-free profile, normalised by its energy."""
    p = p - p.mean()
    z = np.exp(2j * np.pi * np.arange(len(p))[None, :] / pitches[:, None]) @ p
    return z / max(float(np.abs(p).sum()), 1e-6)


def detect_grid(im: Image.Image, lo: float = 2.0, hi: float = 16.0, alpha=None, tile: int = 192):
    """(pitch, phase x, phase y, confidence) of a pixel-art grid. Luma-gradient combs per tile (pixfix-style), on
    gradients inside the subject only (alpha >= 250, eroded; the silhouette is not the grid). Tiles are summed by
    magnitude, so AI art whose grid drifts a cell across the picture still scores. Pitch: the largest pitch within
    85% of the best (a comb at a divisor of the pitch, 2 or 3 for a 6 px grid, scores as high). Confidence is the mean tile score at that pitch, and 0 unless GRID_AGREE of
    the tiles peak there too. Phase comes from the whole-picture comb at that pitch. About 0.5+ is a real grid."""
    import cv2
    g = np.asarray(im.convert("L"), np.float32)
    H, W = g.shape
    m = np.ones_like(g, bool) if alpha is None else np.asarray(alpha) >= 250
    m = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    gx, gy = np.abs(np.diff(g, axis=1)), np.abs(np.diff(g, axis=0))
    gx[~(m[:, 1:] & m[:, :-1])] = 0
    gy[~(m[1:] & m[:-1])] = 0
    pitches = np.arange(lo, hi, 0.02)
    T = min(tile, H, W)
    specs = []
    for y in range(0, H - T + 1, max(1, T // 2)):
        for x in range(0, W - T + 1, max(1, T // 2)):
            if m[y:y + T, x:x + T].mean() < 0.6:
                continue
            sx = np.abs(_comb(gx[y:y + T, x:x + T - 1].sum(0), pitches))
            sy = np.abs(_comb(gy[y:y + T - 1, x:x + T].sum(1), pitches))
            specs.append(np.minimum(sx, sy))
    if not specs:
        return (0.0, 0.0, 0.0, 0.0)
    S = np.array(specs)
    mean = S.mean(0)
    def top(v):  # peak of the last run of pitches within 85% of the best
        i = j = int(np.nonzero(v >= 0.85 * v.max())[0][-1])
        while i > 0 and v[i - 1] >= 0.85 * v.max():
            i -= 1
        return i + int(np.argmax(v[i:j + 1]))
    k = top(mean)
    pitch = float(pitches[k])
    agree = float(np.mean([abs(pitches[top(v)] - pitch) / pitch < 0.03 for v in S]))
    ph = [float((np.angle(_comb(p, np.array([pitch]))[0]) * pitch / (2 * np.pi)) % pitch)
          for p in (gx.sum(0), gy.sum(1))]
    return (pitch, ph[0], ph[1], float(mean[k]) if agree >= GRID_AGREE else 0.0)


def grid_split(im: Image.Image, cols: int, rows: int) -> list[Image.Image]:
    """Equal cells, row-major."""
    cw, ch = im.width // cols, im.height // rows
    return [im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)) for r in range(rows) for c in range(cols)]
