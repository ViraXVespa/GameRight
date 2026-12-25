from __future__ import annotations
import numpy as np
from PIL import Image, ImageDraw
from .. import compare, geom, require_cv2, cv2
from ..color import contrast_ratio, delta_e, hsv, hue_gap, palette
from ..key import components, dilate


def find(shot: Image.Image, template: Image.Image, threshold: float = 0.9, limit: int = 8) -> list:
    """Where `template` appears in `shot`: [(x, y, w, h, score)], best first (OpenCV normalised correlation;
    a transparent template is matched through its alpha)."""
    require_cv2("find (template matching)")
    s = np.asarray(shot.convert("RGB"))
    t_rgba = np.asarray(template.convert("RGBA"))
    t = np.ascontiguousarray(t_rgba[..., :3])
    mask = None
    if (t_rgba[..., 3] < 255).any():
        mask = np.ascontiguousarray(np.repeat((t_rgba[..., 3:4] > 0).astype(np.uint8) * 255, 3, axis=2))
    if t.shape[0] > s.shape[0] or t.shape[1] > s.shape[1]:
        return []
    res = cv2.matchTemplate(s, t, cv2.TM_CCORR_NORMED if mask is not None else cv2.TM_CCOEFF_NORMED, mask=mask) if mask is not None else cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED)
    res = np.nan_to_num(res, nan=0.0, posinf=0.0, neginf=0.0)
    out = []
    th, tw = t.shape[:2]
    work = res.copy()
    while len(out) < limit:
        _mn, mx, _a, loc = cv2.minMaxLoc(work)
        if mx < threshold:
            break
        x, y = loc
        out.append((int(x), int(y), tw, th, round(float(mx), 4)))
        work[max(0, y - th // 2):y + th // 2 + 1, max(0, x - tw // 2):x + tw // 2 + 1] = -1.0
    return out


def rim(im: Image.Image) -> np.ndarray:
    """Opaque pixels that touch a transparent pixel (8-neighbourhood)."""
    a = np.asarray(im.convert("RGBA"))[..., 3]
    clear = a < 8
    return (a >= 8) & dilate(clear, 1)


def halo(im: Image.Image, hue: float = 310.0, hue_tol: float = 40.0) -> dict:
    """Colour bleed on a keyed picture's rim: share of rim pixels tinted with the plate hue, compared with the
    interior (pixels 3+ px inside), plus a count of leftover bright, saturated plate-coloured opaque pixels anywhere
    (maroon and crimson art do not count)."""
    arr = np.asarray(im.convert("RGBA"))
    rgb = np.ascontiguousarray(arr[..., :3])
    h, s, v = hsv(rgb)
    tint = (hue_gap(h, hue) <= hue_tol) & (s >= 0.25) & (v >= 0.2)
    opaque = arr[..., 3] >= 8
    r = rim(im)
    inner = opaque & ~dilate(~opaque, 3)
    plate_like = (hue_gap(h, hue) <= 30.0) & (s >= 0.55) & (v >= 0.6) & opaque
    n_rim = int(r.sum())
    return {"rim_px": n_rim, "halo_px": int((tint & r).sum()),
            "halo_pct": round(100.0 * float((tint & r).sum()) / max(1, n_rim), 2),
            "interior_tint_pct": round(100.0 * float((tint & inner).sum()) / max(1, int(inner.sum())), 2),
            "plate_like_px": int(plate_like.sum()), "plate_like_blobs": components(plate_like)[0],
            "mask": tint & r}


def fmt_halo(d: dict) -> str:
    verdict = "CLEAN" if d["plate_like_px"] == 0 and d["halo_pct"] <= d["interior_tint_pct"] + 2.0 else "CHECK"
    return (f"rim {d['rim_px']} px | halo (plate-hue rim) {d['halo_px']} px = {d['halo_pct']}% vs interior {d['interior_tint_pct']}% | "
            f"leftover plate-coloured opaque {d['plate_like_px']} px in {d['plate_like_blobs']} blobs -> {verdict}")


def motion(frames: list, tol: int = 8) -> dict:
    """Changed-pixel % between consecutive frames (PIL images, same size)."""
    rows = []
    for i in range(1, len(frames)):
        d = compare.delta_map(frames[i - 1], frames[i])
        m = d > tol
        ys, xs = np.nonzero(m)
        rows.append({"frame": i, "changed_pct": round(100.0 * float(m.mean()), 3),
                     "bbox": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None})
    pcts = [r["changed_pct"] for r in rows]
    return {"frames": len(frames), "rows": rows, "static": sum(p == 0 for p in pcts), "max_pct": max(pcts, default=0.0),
            "mean_pct": round(sum(pcts) / max(1, len(pcts)), 3)}


def fmt_motion(d: dict) -> str:
    lines = [f"{d['frames']} frames | static steps {d['static']}/{len(d['rows'])} | mean {d['mean_pct']}% max {d['max_pct']}%"]
    lines += [f"  {r['frame'] - 1}->{r['frame']}: {r['changed_pct']}%  {r['bbox']}" for r in d["rows"][:40]]
    return "\n".join(lines)
