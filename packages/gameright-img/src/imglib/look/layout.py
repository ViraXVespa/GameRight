from __future__ import annotations
from PIL import Image, ImageDraw


def _nested(a, b) -> bool:
    """One box fully inside the other (a panel and its contents): not an overlap."""
    return (a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]) or (b[0] <= a[0] and b[1] <= a[1] and b[2] >= a[2] and b[3] >= a[3])


def _inter(a, b) -> int:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0


def layout(boxes: list, size: tuple[int, int], safe: float = 0.05, tol: int = 3) -> dict:
    """Layout facts for element boxes on a (w, h) screen."""
    w, h = size
    sx, sy = int(w * safe), int(h * safe)
    res = {"count": len(boxes), "offscreen": [], "clipped": [], "outside_safe": [], "overlaps": [], "near_aligned": [], "gaps": {}}
    for i, b in enumerate(boxes):
        if b[0] < 0 or b[1] < 0 or b[2] > w or b[3] > h:
            res["offscreen"].append(i)
        elif b[0] == 0 or b[1] == 0 or b[2] == w or b[3] == h:
            res["clipped"].append(i)
        if b[0] < sx or b[1] < sy or b[2] > w - sx or b[3] > h - sy:
            res["outside_safe"].append(i)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            ov = _inter(boxes[i], boxes[j])
            if ov and not _nested(boxes[i], boxes[j]):
                res["overlaps"].append((i, j, ov))
    for name, idx in (("left", 0), ("top", 1), ("right", 2), ("bottom", 3)):
        vals = sorted((boxes[i][idx], i) for i in range(len(boxes)))
        for (v1, i1), (v2, i2) in zip(vals, vals[1:]):
            if 0 < v2 - v1 <= tol:
                res["near_aligned"].append((name, i1, i2, v2 - v1))
    for axis, name in ((0, "horizontal"), (1, "vertical")):
        gaps = []
        order = sorted(range(len(boxes)), key=lambda i: boxes[i][axis])
        for a_i, b_i in zip(order, order[1:]):
            a, b = boxes[a_i], boxes[b_i]
            cross = min(a[3 - axis], b[3 - axis]) - max(a[1 - axis], b[1 - axis])
            g = b[axis] - a[axis + 2]
            if cross > 0 and g >= 0:
                gaps.append(g)
        if gaps:
            res["gaps"][name] = {"values": gaps[:20], "min": min(gaps), "max": max(gaps), "spread": max(gaps) - min(gaps)}
    return res


def fmt_layout(boxes: list, res: dict, limit: int = 30) -> str:
    lines = [f"{res['count']} elements"]
    for i, b in enumerate(boxes[:limit]):
        lines.append(f"  #{i} x{b[0]} y{b[1]} {b[2] - b[0]}x{b[3] - b[1]}")
    if len(boxes) > limit:
        lines.append(f"  ... {len(boxes) - limit} more")
    for key in ("offscreen", "clipped", "outside_safe"):
        if res[key]:
            lines.append(f"{key}: {res[key][:20]}")
    if res["overlaps"]:
        lines.append("overlaps: " + ", ".join(f"#{i}/#{j} {a}px" for i, j, a in res["overlaps"][:12]))
    if res["near_aligned"]:
        lines.append("near-aligned (off by 1-3 px): " + ", ".join(f"{n} #{i}/#{j} by {d}" for n, i, j, d in res["near_aligned"][:12]))
    for k, g in res["gaps"].items():
        lines.append(f"gaps {k}: min {g['min']} max {g['max']} spread {g['spread']} {g['values']}")
    return "\n".join(lines)


def annotate(im: Image.Image, boxes: list, res: dict | None = None) -> Image.Image:
    """Boxes numbered on a copy: green ok, red off-screen/clipped, orange overlap."""
    out = im.convert("RGB").copy()
    d = ImageDraw.Draw(out)
    bad = set(res["offscreen"] + res["clipped"]) if res else set()
    ov = {k for t in res["overlaps"] for k in t[:2]} if res else set()
    for i, b in enumerate(boxes):
        col = (255, 60, 60) if i in bad else (255, 160, 0) if i in ov else (0, 220, 90)
        d.rectangle((b[0], b[1], b[2] - 1, b[3] - 1), outline=col)
        d.text((b[0] + 2, b[1] + 1), str(i), fill=col)
    return out
