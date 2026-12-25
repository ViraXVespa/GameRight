from __future__ import annotations
import numpy as np
from PIL import Image, ImageDraw
from .. import compare, geom, require_cv2, cv2
from ..color import contrast_ratio, delta_e, hsv, hue_gap, palette


def describe(im: Image.Image, n_colors: int = 6) -> dict:
    rgba = im.convert("RGBA")
    a = np.asarray(rgba)[..., 3]
    box = geom.bbox(rgba)
    w, h = rgba.size
    out = {"size": [w, h], "mode": im.mode, "alpha_pct": round(100.0 * float((a > 0).mean()), 1),
           "partial_alpha_pct": round(100.0 * float(((a > 0) & (a < 255)).mean()), 2), "box": list(box) if box else None,
           "palette": palette(rgba, n_colors)}
    out["margins"] = {"left": box[0], "top": box[1], "right": w - box[2], "bottom": h - box[3]} if box else None
    return out


def fmt_describe(d: dict) -> str:
    pal = " ".join("#%02X%02X%02X:%s%%" % (c[0], c[1], c[2], p) for c, p in d["palette"])
    m = d["margins"]
    mt = f"margins L{m['left']} T{m['top']} R{m['right']} B{m['bottom']}" if m else "empty"
    return f"size {d['size'][0]}x{d['size'][1]} {d['mode']} | opaque {d['alpha_pct']}% (partial {d['partial_alpha_pct']}%) | content box {d['box']} | {mt}\npalette {pal}"


def content_mask(im: Image.Image, thresh: float = 18.0) -> np.ndarray:
    """True where something is drawn: alpha > 0 on a transparent image, else Lab distance from the border colour."""
    rgba = np.asarray(im.convert("RGBA"))
    if (rgba[..., 3] < 255).any():
        return rgba[..., 3] > 0
    from ..color import background_refs
    rgb = np.ascontiguousarray(rgba[..., :3])
    return delta_e(rgb, background_refs(rgb, k=1)) > thresh


def regions(im: Image.Image, merge: int = 6, min_area: int = 12, mask: np.ndarray | None = None) -> list:
    """Element boxes (l, t, r, b), merged within `merge` px, reading order (top then left)."""
    m = content_mask(im) if mask is None else mask
    bx = compare.boxes(m, merge=merge, limit=400, min_area=min_area)
    return sorted(bx, key=lambda b: (b[1] // max(4, merge * 2), b[0]))
