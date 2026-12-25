from __future__ import annotations

try:
    import cv2
except ImportError as exc:  # pragma: no cover
    raise SystemExit("OpenCV is required for keying: python -m pip install opencv-python-headless") from exc
from pathlib import Path
import numpy as np
from PIL import Image
from .plate import DEEP, NOISE_K, POCKET, RING_K, TINT, _plate_dist, background, excess, plate_colour
from .alpha import _grow_from, colour_field, despill, edge_frame, solve_alpha


def key(im: Image.Image, band: int | None = None, debug: str | Path | None = None, name: str = "key", plate=None):
    """Key one opaque plate picture at full resolution. Returns (RGBA image, stats). `plate` pins the plate RGB.
    A picture with no plate on its border (wood, an already cut sprite) returns unchanged."""
    src = im.convert("RGBA")
    arr = np.array(src)
    rgb = np.ascontiguousarray(arr[..., :3])
    if plate is None:
        plate, spread = plate_colour(rgb)
    else:
        plate, spread = tuple(int(v) for v in plate), 2.0
    if plate is None:
        return src, {"plate": None}
    if band is None:
        band = max(3, min(rgb.shape[:2]) // 120)
    bg, B, sig = background(rgb, plate, spread, clear=arr[..., 3] < 8)
    p = rgb.astype(np.float32)
    dist = cv2.distanceTransform((~bg).astype(np.uint8), cv2.DIST_L2, 5)
    # plate-tinted: magenta excess of the plate's order (a mix with the plate: glow, veil, shadowed pocket)
    tinted = ~bg & (excess(p) >= TINT * np.maximum(excess(B), 1.0))
    deep = dist > DEEP * band  # far inside: paint, even when it is pink or violet (a robe)
    # unknown = the edge band, plus tinted regions that reach the plate or hold a near-plate seed (armpit pocket)
    seed = bg | (tinted & (_plate_dist(rgb, B) <= 4.0 * NOISE_K * sig))
    cand = ~bg & ~deep & ((dist <= band) | tinted)
    unknown = _grow_from(cand, seed)
    # deep plate pockets (between an arm and the body): tinted patches holding a pixel close to the plate
    # (or, when the patch is small, holding shadowed plate: half the plate's magenta excess)
    unknown |= _grow_from(tinted, tinted & (_plate_dist(rgb, B) <= 2.0 * NOISE_K * sig))
    n, lab, st, _ = cv2.connectedComponentsWithStats(tinted.astype(np.uint8), connectivity=8)
    shade = tinted & (excess(p) >= 0.5 * excess(B))
    small = [i for i in np.unique(lab[shade]) if i and st[i, cv2.CC_STAT_AREA] <= max(64, int(POCKET * lab.size))]
    if small:
        unknown |= np.isin(lab, small)
    fg = ~bg & ~unknown
    # paint references: untinted pixels off the plate, or deep paint
    ref = ~bg & ~unknown & (~tinted | deep)
    ref |= ~bg & ~tinted & (_plate_dist(rgb, B) > 12.0 * max(sig, 1.0))  # a thin bright line has no inside
    F0 = colour_field(p, ref if ref.any() else ~bg)
    alpha = fg.astype(np.float32)
    if unknown.any():
        # JPEG ringing beside hard paint is well above the flat plate's noise: twice the floor there (not in glows)
        ring = (cv2.distanceTransform((~fg).astype(np.uint8), cv2.DIST_L2, 5) <= 3) & ~tinted
        alpha[unknown] = solve_alpha(p[unknown], B[unknown], F0[unknown], np.where(ring, RING_K * sig, sig)[unknown])
        # specks: alpha islands that reach neither paint nor half coverage
        keep = _grow_from(alpha > 0, fg | (alpha >= 0.5))
        alpha[~keep] = 0.0
    a3 = alpha[..., None]
    col = np.clip((p - (1.0 - a3) * B) / np.maximum(a3, 1e-3), 0, 255)
    w = np.clip(1.0 - alpha / 0.25, 0.0, 1.0)[..., None]  # a faint pixel's own colour is amplified noise
    col = w * F0 + (1 - w) * col
    # spill: every mixed pixel and the edge band keep no more magenta excess than the paint (a glow whose colour is
    # lighter than the carried paint unmixes violet otherwise: the plate's blue cannot be told from the glow's)
    col = despill(col, F0, unknown | (~bg & (dist <= band + 2)))
    col = np.where(fg[..., None], p, col)
    a8 = np.rint(alpha * arr[..., 3]).astype(np.uint8)
    out = np.zeros_like(arr)
    out[..., :3] = np.rint(col).astype(np.uint8)
    a8[edge_frame(a8 > 0)] = 0
    out[..., 3] = a8
    out[a8 == 0] = 0
    stats = {"plate": "#%02X%02X%02X" % plate, "spread": round(spread, 1), "sigma": round(sig, 2), "band": band,
             "bg": int(bg.sum()), "unknown": int(unknown.sum()), "fg": int(fg.sum())}
    if debug:
        dd = Path(debug)
        dd.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.clip(B, 0, 255).astype(np.uint8)).save(dd / f"{name}-1-plate.png")
        tri = np.zeros(rgb.shape, np.uint8)
        tri[fg] = 255
        tri[unknown] = 128
        Image.fromarray(tri).save(dd / f"{name}-2-trimap.png")
        Image.fromarray(a8).save(dd / f"{name}-3-alpha.png")
        Image.fromarray(out).save(dd / f"{name}-4-keyed.png")
    return Image.fromarray(out, "RGBA"), stats
