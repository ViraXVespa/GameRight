from __future__ import annotations
from collections import deque
import numpy as np
from .. import HAVE_CV2, cv2


def components(mask: np.ndarray):
    """8-connected labels of a bool mask: (count, labels int32, areas list indexed by label, border-touch set)."""
    h, w = mask.shape
    if HAVE_CV2:
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
        areas = [0] + [int(v) for v in st[1:, cv2.CC_STAT_AREA]]
    else:
        lab = np.zeros((h, w), dtype=np.int32)
        areas = [0]
        n = 1
        for sy, sx in zip(*np.nonzero(mask)):
            if lab[sy, sx]:
                continue
            lab[sy, sx] = n
            q = deque([(sx, sy)])
            cnt = 0
            while q:
                x, y = q.popleft()
                cnt += 1
                for ny in range(max(0, y - 1), min(h, y + 2)):
                    for nx in range(max(0, x - 1), min(w, x + 2)):
                        if mask[ny, nx] and not lab[ny, nx]:
                            lab[ny, nx] = n
                            q.append((nx, ny))
            areas.append(cnt)
            n += 1
    edge = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    return n - 1, lab, areas, set(int(v) for v in np.unique(edge) if v)


def flood_border(accept: np.ndarray) -> np.ndarray:
    """8-connected flood from the border through `accept` (H x W bool). Returns a uint8 H x W mask."""
    n, lab, _areas, touch = components(accept.astype(bool))
    if n == 0 or not touch:
        return np.zeros(accept.shape, dtype=np.uint8)
    return np.isin(lab, np.fromiter(touch, dtype=np.int32)).astype(np.uint8)


def fill_pockets(mask: np.ndarray, dist: np.ndarray, pocket_dist: float, pocket_frac: float, tight_dist: float) -> int:
    """Grab enclosed chroma islands the border wand cannot reach (sets them in `mask`, a bool/uint8 H x W).

    Components of cells within pocket_dist are kept when small (pocket_frac of the image, at least 64 px) or
    when their mean distance is within tight_dist. Returns how many cells were added.
    """
    h, w = mask.shape
    cap = max(64, int(h * w * pocket_frac))
    cand = (dist <= pocket_dist) & (mask == 0)
    n, lab, areas, _t = components(cand)
    if n == 0:
        return 0
    sums = np.bincount(lab.ravel(), weights=np.where(cand, dist, 0.0).ravel(), minlength=n + 1)
    added = 0
    for i in range(1, n + 1):
        if areas[i] <= cap or sums[i] / max(1, areas[i]) <= tight_dist:
            sel = lab == i
            mask[sel] = 1
            added += areas[i]
    return added


def dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    """Chebyshev dilation of a bool mask by `radius` pixels."""
    if radius <= 0:
        return mask.copy()
    if HAVE_CV2:
        k = np.ones((2 * radius + 1, 2 * radius + 1), np.uint8)
        return cv2.dilate(mask.astype(np.uint8), k).astype(bool)
    h, w = mask.shape
    out = mask.copy()
    for _ in range(radius):
        pad = np.pad(out, 1)
        nxt = out.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nxt |= pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
        out = nxt
    return out


def _fill_speckle(accept: np.ndarray, loose: np.ndarray, max_area: int = 3) -> np.ndarray:
    """Close JPEG speckle: non-plate specks of at most `max_area` px inside the plate join it when most of
    their pixels are still plate-ish (`loose`). Thin features (outlines, antennae) are long and dark dots or
    sparks are not plate coloured, so they stay; a 3x3 closing would erase them."""
    n, lab, areas, touch = components(~accept)
    small = [i for i in range(1, n + 1) if areas[i] <= max_area and i not in touch]
    if not small:
        return accept
    share = np.bincount(lab.ravel(), weights=loose.ravel().astype(np.float32), minlength=n + 1)
    fill = [i for i in small if share[i] >= 0.5 * areas[i]]
    return accept | np.isin(lab, np.array(fill, dtype=np.int32)) if fill else accept
