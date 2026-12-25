from __future__ import annotations
import numpy as np
from ..color import background_refs, border_samples, delta_e, hsv, hue_gap
from ..imgio import MAGENTA, hex_of
from .components import _fill_speckle, fill_pockets, flood_border


KEY_RGB = MAGENTA


POCKET_FRAC = 0.07


LAB_TOL = 20.0


PLATE_HUE = 310.0


def rgb_dist(rgb: np.ndarray, refs) -> np.ndarray:
    """Euclidean RGB distance of every pixel to the nearest of `refs`. H x W float32."""
    out = None
    for r in refs:
        d = rgb.astype(np.int32) - np.array(r, dtype=np.int32)
        v = np.sqrt((d * d).sum(axis=-1).astype(np.float32))
        out = v if out is None else np.minimum(out, v)
    return out


def hue_band(rgb: np.ndarray, refs, hue_tol: float = 14.0, sat_min: float = 0.50, val_min: float = 0.40) -> np.ndarray:
    """Pixels whose hue is near a reference hue and that are saturated and bright enough: plate shades that
    sit far from every reference in Lab but are still plainly the plate colour."""
    h, s, v = hsv(rgb)
    hit = np.zeros(h.shape, dtype=bool)
    for r in refs:
        rh, rs, rv = hsv(np.array(r, dtype=np.uint8).reshape(1, 1, 3))
        if rs[0, 0] < 0.2:
            continue
        hit |= hue_gap(h, float(rh[0, 0])) <= hue_tol
    return hit & (s >= sat_min) & (v >= val_min)


def plate_mask(rgb: np.ndarray, refs=None, alpha: np.ndarray | None = None, tol: float = LAB_TOL, rgb_wand: float = 0.0,
               pocket_frac: float = POCKET_FRAC, tight: float = 12.0, extra: np.ndarray | None = None):
    """Boolean plate mask for an opaque chroma-plate picture. Returns (mask, refs, lab_distance).

    accept = Lab distance <= tol | hue band | RGB distance <= rgb_wand | alpha < 8 | extra; specks <= 3 px filled; border
    flood; enclosed islands that are small or tight (Lab) join; pixels within `tight` of a reference always join.
    """
    if refs is None:
        refs = background_refs(rgb, hue=PLATE_HUE, hue_tol=45.0)
    d = delta_e(rgb, refs)
    accept = (d <= tol) | hue_band(rgb, refs)
    if rgb_wand > 0:
        accept |= rgb_dist(rgb, refs) <= rgb_wand
    if alpha is not None:
        accept |= alpha < 8
    if extra is not None:
        accept |= extra
    mask = flood_border(_fill_speckle(accept, (d <= tol * 2.0) | hue_band(rgb, refs, sat_min=0.25, val_min=0.25))).astype(bool)
    mask[d <= tight] = True
    m8 = mask.astype(np.uint8)
    fill_pockets(m8, d, tol * 1.25, pocket_frac, tight)
    return m8.astype(bool), refs, d


def plate_amount(rgb: np.ndarray, refs) -> tuple[np.ndarray, np.ndarray]:
    """GIMP colour-to-alpha plate mix against the nearest reference. Returns (amount 0-1, reference per pixel)."""
    dists = np.stack([delta_e(rgb, [r]) for r in refs])
    pick = np.array(refs, dtype=np.float32)[dists.argmin(axis=0)]
    p = rgb.astype(np.float32) / 255.0
    k = pick / 255.0
    alpha = np.zeros(rgb.shape[:2], dtype=np.float32)
    for i in range(3):
        pv, kv = p[..., i], k[..., i]
        hi, lo = pv > kv, pv < kv
        ch = np.zeros_like(pv)
        ch[hi] = (pv[hi] - kv[hi]) / np.maximum(1.0 - kv[hi], 1e-3)
        ch[lo] = (kv[lo] - pv[lo]) / np.maximum(kv[lo], 1e-3)
        alpha = np.maximum(alpha, ch)
    return np.clip(1.0 - alpha, 0.0, 1.0), pick


def plate_border_refs(rgb: np.ndarray):
    """Magenta-plate colours from the border, or None when that border is not a plate.

    Wood, black, and an already-cut sprite stay as drawn. background_refs would
    otherwise take the border colour itself as the plate and eat the picture.
    """
    samples = border_samples(rgb)
    h, sat, v = hsv(samples.reshape(-1, 1, 3))
    ok = (hue_gap(h, PLATE_HUE) <= 36.0) & (sat >= 0.40) & (v >= 0.28)
    hit = int(np.asarray(ok).sum())
    # A real plate covers the margin. A handful of red roof pixels must not count.
    if hit < 16 or hit / float(max(1, samples.shape[0])) < 0.05:
        return None
    return background_refs(rgb, hue=PLATE_HUE, hue_tol=36.0, sat_min=0.40, val_min=0.28)
