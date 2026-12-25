from __future__ import annotations
import numpy as np
from PIL import Image, ImageDraw
from .. import compare, geom, require_cv2, cv2
from ..color import contrast_ratio, delta_e, hsv, hue_gap, palette


def contrast(im: Image.Image, box: tuple, large: bool = False) -> dict:
    """WCAG contrast of the two dominant colours in a box (text vs background): the most common colour is the
    background, the colour farthest from it (Lab) with a real share is the text."""
    crop = np.asarray(im.convert("RGB").crop(box))
    px = crop.reshape(-1, 3)
    q = (px >> 3).astype(np.int32)
    key = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]
    vals, cnt = np.unique(key, return_counts=True)
    bg_key = vals[cnt.argmax()]
    bg = tuple(int(v) for v in px[key == bg_key].mean(axis=0).round())
    d = delta_e(px.reshape(1, -1, 3), [bg])[0]
    far = d >= 25
    if far.sum() < max(3, 0.01 * len(px)):
        return {"box": list(box), "bg": bg, "fg": None, "ratio": 1.0, "pass": False, "need": 3.0 if large else 4.5, "note": "no distinct foreground"}
    fg = tuple(int(v) for v in px[far][d[far] >= np.percentile(d[far], 70)].mean(axis=0).round())
    r = contrast_ratio(fg, bg)
    need = 3.0 if large else 4.5
    return {"box": list(box), "bg": bg, "fg": fg, "ratio": round(r, 2), "need": need, "pass": r >= need}


def fmt_contrast(c: dict) -> str:
    hx = lambda v: "none" if v is None else "#%02X%02X%02X" % v
    return f"box {c['box']} text {hx(c['fg'])} on {hx(c['bg'])} ratio {c['ratio']}:1 need {c['need']} -> {'PASS' if c['pass'] else 'FAIL'}" + (f" ({c['note']})" if c.get("note") else "")


def grid_overlay(im: Image.Image, step: int = 100, color=(255, 255, 0)) -> Image.Image:
    out = im.convert("RGB").copy()
    d = ImageDraw.Draw(out, "RGBA")
    for x in range(0, out.width, step):
        d.line((x, 0, x, out.height), fill=color + (110,))
        d.text((x + 2, 2), str(x), fill=color + (255,))
    for y in range(0, out.height, step):
        d.line((0, y, out.width, y), fill=color + (110,))
        d.text((2, y + 2), str(y), fill=color + (255,))
    return out


def zoom(im: Image.Image, box: tuple, factor: int = 4, label: bool = True) -> Image.Image:
    crop = im.convert("RGBA").crop(box)
    big = geom.scale_nearest(crop, factor)
    out = Image.new("RGB", big.size, (0, 0, 0))
    out.paste(compare.checker(big.size), (0, 0))
    out.paste(big, (0, 0), big)
    if label:
        d = ImageDraw.Draw(out)
        d.text((2, 2), f"{box[0]},{box[1]} x{factor}", fill=(255, 255, 0))
    return out
