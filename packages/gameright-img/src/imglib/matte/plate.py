from __future__ import annotations
import numpy as np


try:
    import cv2
except ImportError as exc:  # pragma: no cover
    raise SystemExit("OpenCV is required for keying: python -m pip install opencv-python-headless") from exc


PLATE_HUE = (275.0, 350.0)  # degrees; Imagine's magenta drifts from violet to pink


NOISE_K = 3.0  # plate = within NOISE_K sigma of B(x)


MIN_T = 8.0  # floor of the plate distance threshold (YCrCb units)


TINT = 0.15  # plate-tinted: magenta excess at least this share of the local plate's


RING_K = 2.0  # noise floor multiplier within 3 px of solid paint, outside tinted (glow) regions


POCKET = 4e-3  # a shadowed-plate patch at most this share of the picture is plate (an armpit), larger is paint


DEEP = 6  # pixels farther than DEEP x band from the plate are paint (pink or violet robes stay)


def _ycc(rgb: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(np.ascontiguousarray(rgb.astype(np.uint8)), cv2.COLOR_RGB2YCrCb).astype(np.float32)


def excess(c: np.ndarray) -> np.ndarray:
    """Magenta excess min(R,B)-G of float RGB."""
    return np.minimum(c[..., 0], c[..., 2]) - c[..., 1]


def plate_colour(rgb: np.ndarray, ring: int = 6):
    """(plate RGB tuple, chroma spread) from the border cluster on the plate hue, or (None, 0) when there is none."""
    s = np.concatenate([rgb[:ring].reshape(-1, 3), rgb[-ring:].reshape(-1, 3),
                        rgb[:, :ring].reshape(-1, 3), rgb[:, -ring:].reshape(-1, 3)])
    hsv = cv2.cvtColor(s.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32)
    hue = hsv[:, 0] * 360.0 / 256.0
    ok = (hue >= PLATE_HUE[0]) & (hue <= PLATE_HUE[1]) & (hsv[:, 1] >= 110) & (hsv[:, 2] >= 90)
    if ok.sum() < max(16, 0.05 * len(s)):
        return None, 0.0
    c = _ycc(s[ok].reshape(-1, 1, 3)).reshape(-1, 3)[:, 1:]
    c0 = np.median(c, axis=0)
    d = np.linalg.norm(c - c0, axis=1)
    keep = d <= max(6.0, 4.0 * float(np.median(d)))  # one cluster: drop border paint that only shares the hue
    pick = s[ok][keep]
    return tuple(int(round(v)) for v in np.median(pick, axis=0)), float(np.percentile(d[keep], 95))


def _border_flood(accept: np.ndarray) -> np.ndarray:
    n, lab = cv2.connectedComponents(accept.astype(np.uint8), connectivity=8)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return np.isin(lab, edge[edge > 0])


def clean_plate(rgb: np.ndarray, known: np.ndarray) -> np.ndarray:
    """B(x): the plate colour everywhere, from the `known` plate pixels, inpainted under the subject (at quarter size,
    plates are smooth) and blurred. float32 H x W x 3."""
    h, w = known.shape
    f = max(1, min(h, w) // 256)
    small = cv2.resize(rgb, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
    ks = cv2.resize(known.astype(np.uint8), small.shape[1::-1], interpolation=cv2.INTER_NEAREST).astype(bool)
    ks = cv2.erode(ks.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) | (ks & ~cv2.erode(np.ones_like(ks, np.uint8), np.ones((3, 3), np.uint8)).astype(bool))
    if not ks.any():
        ks = known[::f, ::f][: small.shape[0], : small.shape[1]]
    filled = cv2.inpaint(np.ascontiguousarray(small), (~ks).astype(np.uint8), 5, cv2.INPAINT_TELEA)
    filled = cv2.GaussianBlur(filled.astype(np.float32), (0, 0), 3.0)
    return cv2.resize(filled, (w, h), interpolation=cv2.INTER_LINEAR)


def _plate_dist(rgb: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Chroma distance to B(x) in YCrCb, luma at half weight (dark maroon paint is not plate)."""
    d = _ycc(rgb) - _ycc(np.clip(B, 0, 255))
    return np.sqrt((d[..., 1:] ** 2).sum(-1) + 0.25 * d[..., 0] ** 2)


def background(rgb: np.ndarray, plate, spread: float, clear=None):
    """(bg mask, B(x), noise sigma). Two rounds: a global plate seeds B(x), then the flood follows the local plate."""
    B = np.broadcast_to(np.array(plate, np.float32), rgb.shape).copy()
    t = max(MIN_T, 1.5 * spread)
    bg = None
    for _ in range(2):
        d = _plate_dist(rgb, B)
        flat = d <= t
        if clear is not None:
            flat |= clear
        bg = _border_flood(flat)
        # enclosed plate pockets (between hair strands, inside a ring)
        n, lab, st, _ = cv2.connectedComponentsWithStats((flat & ~bg).astype(np.uint8), connectivity=8)
        keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 6]
        if keep:
            bg |= np.isin(lab, keep)
        B = clean_plate(rgb, bg)
        inner = bg & ~cv2.dilate((~bg).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        res = _plate_dist(rgb, B)[inner]
        sig = float(np.percentile(res, 68)) if res.size > 64 else t / NOISE_K
        t = max(MIN_T, NOISE_K * sig)
    return bg, B, t / NOISE_K
