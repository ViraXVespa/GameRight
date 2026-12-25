from __future__ import annotations

try:
    import cv2
except ImportError as exc:  # pragma: no cover
    raise SystemExit("OpenCV is required for keying: python -m pip install opencv-python-headless") from exc
import numpy as np
from .plate import NOISE_K, excess


def _grow_from(accept: np.ndarray, seed: np.ndarray) -> np.ndarray:
    """Components of `accept` touching `seed` (8-connected, one px dilation)."""
    n, lab = cv2.connectedComponents(accept.astype(np.uint8), connectivity=8)
    hit = np.unique(lab[cv2.dilate(seed.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & accept])
    return np.isin(lab, hit[hit > 0])


def edge_frame(mask: np.ndarray, depth: int = 3) -> np.ndarray:
    """Crop seams: 1-2 px lines of paint along the picture's own border; art that really reaches the border is thick
    there and survives a 5 px opening."""
    h, w = mask.shape
    if h < 4 * depth or w < 4 * depth:
        return np.zeros_like(mask)
    k = np.ones((5, 5), np.uint8)
    # outside the picture counts as clear, or a strip along the border would survive the erosion
    thick = cv2.dilate(cv2.erode(mask.astype(np.uint8), k, borderType=cv2.BORDER_CONSTANT, borderValue=0), k).astype(bool)
    edge = np.zeros_like(mask)
    edge[:depth], edge[-depth:], edge[:, :depth], edge[:, -depth:] = True, True, True, True
    return mask & edge & ~thick


def colour_field(p: np.ndarray, ref: np.ndarray, scales=(1.5, 4, 12, 36)) -> np.ndarray:
    """Colour of `ref` pixels carried smoothly outward (normalised Gaussian blur summed over scales): near the rim the
    paint right behind dominates, further out the wider art colour."""
    w = np.zeros(p.shape[:2], np.float32)
    acc = np.zeros(p.shape, np.float32)
    m = ref.astype(np.float32)
    for sg in scales:
        k = int(sg * 3) | 1
        w += cv2.GaussianBlur(m, (k, k), sg)
        acc += cv2.GaussianBlur(p * m[..., None], (k, k), sg)
    return acc / np.maximum(w[..., None], 1e-6)


def solve_alpha(p: np.ndarray, B: np.ndarray, F: np.ndarray, sig, ) -> np.ndarray:
    """One alpha for I = a F + (1 - a) B: the projection onto B -> F, raised to the least alpha that keeps the unmixed
    colour in 0..255; alpha inside the plate's noise (NOISE_K sigma along B -> F) is 0."""
    dp = p - B
    fb = F - B
    gl = np.maximum((fb * fb).sum(-1), 1.0)
    a_line = (dp * fb).sum(-1) / gl
    lim = np.where(dp > 0, 255.0 - B, B)
    a_need = (np.abs(dp) / np.maximum(lim, 1.0)).max(-1)
    a = np.clip(np.maximum(a_line, a_need), 0.0, 1.0)
    floor = np.clip(NOISE_K * sig * 1.6 / np.sqrt(gl), 0.0, 0.3)  # YCrCb chroma units are ~0.6 of RGB
    return np.clip((a - floor) / np.maximum(1.0 - floor, 1e-3), 0.0, 1.0)


def despill(rgb: np.ndarray, F: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Limit magenta excess min(R,B)-G in `mask` to the paint colour's own excess."""
    out = rgb.copy()
    cut = np.clip(excess(rgb) - np.maximum(excess(F), 0.0), 0.0, None) * mask
    out[..., 0] -= cut
    out[..., 2] -= cut
    return np.clip(out, 0, 255)
