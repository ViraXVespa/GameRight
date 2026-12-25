from __future__ import annotations
import tempfile
from pathlib import Path
from .formats import ClipError, H264, _run
from .ops import _ease
from .text import _text
from .probe import info


def _legs(a: dict, b: dict, total: float) -> tuple[str, str]:
    """Both clips at the before clip's size and fps, held on their last frame
    to `total` seconds."""
    norm = "scale=%d:%d,setsar=1,fps=%s,format=gbrp,tpad=stop_mode=clone:stop_duration=%.3f"
    return (norm % (a["w"], a["h"], a["fps"], total - a["sec"] + 0.1),
            norm % (a["w"], a["h"], a["fps"], total - b["sec"] + 0.1))


def wipe(before: Path, after: Path, out: Path, labels: tuple[str, str] = ("Before", "After"),
         hold: float = 0.6, sweep: float = 1.6, back: bool = True, line: int = 3,
         font: str = "") -> Path:
    """Slider wipe: a white line sweeps left to right; left of it is the after
    clip, right of it the before clip. Holds, sweeps, holds, and (back) sweeps
    back. Labels sit top-left (after) and top-right (before)."""
    a, b = info(before), info(after)
    t1 = hold + sweep + max(hold, 1.0)
    total = max(a["sec"], b["sec"], t1 + (sweep + hold if back else hold))
    la, lb = _legs(a, b, total)
    e1, e2 = _ease(hold, sweep), _ease(t1, sweep)
    f = "(%s-%s)" % (e1, e2) if back else e1
    w, h = a["w"] - a["w"] % 2, a["h"] - a["h"] % 2
    mask = ("color=c=black:s=%dx%d:r=%s:d=%.3f[k];color=c=white:s=%dx%d:r=%s:d=%.3f[wt];"
            "[k][wt]overlay=x='W*%s-W':eval=frame,format=gray[m]"
            % (w, h, a["fps"], total, w, h, a["fps"], total, f))
    with tempfile.TemporaryDirectory() as td:
        caps = ",".join([
            _text(labels[1], a["h"], "top", font, x="w*0.03", tmp=Path(td), idx=0),
            _text(labels[0], a["h"], "top", font, x="w*0.97-text_w", tmp=Path(td), idx=1),
        ])
        fc = ("[0:v]%s,scale=%d:%d[a];[1:v]%s,scale=%d:%d,format=yuva420p[b];%s;"
              "[b][m]alphamerge[bm];[a][bm]overlay=0:0,"
              "drawbox=x='iw*%s-%d':y=0:w=%d:h=ih:color=white:t=fill,trim=duration=%.3f,format=yuv420p,%s[o]"
              % (la, w, h, lb, w, h, mask, f, max(1, line) // 2, max(1, line), total, caps))
        _run(["-i", str(before), "-i", str(after), "-filter_complex", fc,
              "-map", "[o]", "-an", *H264, str(out)])
    return out


def pip(main: Path, inset: Path, out: Path, corner: str = "tr", scale: float = 0.33,
        start: float = 0.0, end: float = 0.0, border: int = 4) -> Path:
    if scale <= 0:
        raise ClipError(
            f"pip scale is {scale}, not a positive share of the main clip's width"
        )
    m = info(main)
    w = int(m["w"] * scale) // 2 * 2
    mg = max(8, m["h"] // 40)
    x = "%d" % mg if "l" in corner else "W-w-%d" % mg
    y = "%d" % mg if "t" in corner else "H-h-%d" % mg
    en = ":enable='between(t,%.3f,%.3f)'" % (start, end) if end > 0 else ""
    fc = ("[1:v]scale=%d:-2,pad=iw+%d:ih+%d:%d:%d:white[p];[0:v][p]overlay=%s:%s:eof_action=pass%s,format=yuv420p[o]"
          % (w, 2 * border, 2 * border, border, border, x, y, en))
    _run(["-i", str(main), "-i", str(inset), "-filter_complex", fc,
          "-map", "[o]", "-an", *H264, str(out)])
    return out


def _arrow(d, box, w: int, h: int, color, th: int) -> None:
    """Arrow from the open side of the frame to the box edge."""
    cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
    dx, dy = (w / 2 - cx) or 1.0, (h / 2 - cy) + h * 0.25
    n = (dx * dx + dy * dy) ** 0.5
    dx, dy = dx / n, dy / n
    tip = (cx + dx * (box[2] / 2 + th * 2) * min(1.0, abs(dx) * 3), cy + dy * (box[3] / 2 + th * 2))
    tail = (tip[0] + dx * h * 0.18, tip[1] + dy * h * 0.18)
    d.line([tail, tip], fill=color, width=th)
    hx, hy = -dx * h * 0.035, -dy * h * 0.035
    d.polygon([tip, (tip[0] - hx + hy * 0.6, tip[1] - hy - hx * 0.6),
               (tip[0] - hx - hy * 0.6, tip[1] - hy + hx * 0.6)], fill=color)


def mark(src: Path, boxes: list, out: Path, arrows: bool = True, start: float = 0.0,
         end: float = 0.0, color: str = "#ffd23f") -> Path:
    try:
        from PIL import Image, ImageColor, ImageDraw
    except ImportError:
        raise ClipError("mark needs Pillow (the PIL package) to draw its overlay") from None
    i = info(src)
    th = max(2, i["h"] // 180)
    img = Image.new("RGBA", (i["w"], i["h"]), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    try:
        rgb = ImageColor.getrgb(color)
    except ValueError:
        raise ClipError(f"mark color {color!r} is not a color ffmpeg/PIL know") from None
    for bx in boxes:
        d.rectangle([bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]], outline=rgb, width=th)
        if arrows:
            _arrow(d, bx, i["w"], i["h"], rgb, th)
    en = ":enable='between(t,%.3f,%.3f)'" % (start, end) if end > 0 else ""
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "mark.png"
        img.save(png)
        _run(["-i", str(src), "-i", str(png), "-filter_complex",
              "[0:v][1:v]overlay=0:0%s,format=yuv420p[o]" % en,
              "-map", "[o]", "-an", *H264, str(out)])
    return out


def _frame(src: Path, t: float, dst: Path):
    """One frame of src at t seconds, as a greyscale PIL image."""
    try:
        from PIL import Image
    except ImportError:
        raise ClipError("change detection needs Pillow (the PIL package)") from None
    _run(["-ss", "%.3f" % t, "-i", str(src), "-frames:v", "1", str(dst)])
    return Image.open(dst).convert("L")


def change_box(before: Path, after: Path, samples: int = 6, floor: float = 3.0):
    """Where after differs from before: the 32x18 grid cells whose mean
    difference beats the noise (3x the median cell, between `floor` and
    2.5x that) in at least half the sampled frames, so a subtle shade
    change counts; the box spans the biggest connected patch and any
    patch at least a quarter its size (stray noise cells drop out). Also
    returns the mean difference over the changed cells (0-255). Returns
    (box in before-clip pixels or None, share of the frame changed,
    strength). Ported from the demo's clip_fx.change_box."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        raise ClipError("change detection needs Pillow (the PIL package)") from None
    a, b = info(before), info(after)
    dur = min(a["sec"], b["sec"])
    gw, gh = 32, 18
    hits = [0] * (gw * gh)
    level = [0.0] * (gw * gh)
    with tempfile.TemporaryDirectory() as td:
        for k in range(samples):
            t = dur * (k + 0.5) / samples
            x = _frame(before, t, Path(td) / ("a%d.png" % k))
            y = _frame(after, t, Path(td) / ("b%d.png" % k)).resize(x.size)
            g = list(ImageChops.difference(x, y).convert("L").resize((gw, gh), Image.BOX).get_flattened_data())
            cut = max(floor, 3.0 * min(sorted(g)[len(g) // 2], 2.5 * floor / 3.0))
            for n, v in enumerate(g):
                hits[n] += 1 if v > cut else 0
                level[n] += v / samples
    on = {(n % gw, n // gw) for n, c in enumerate(hits) if c * 2 >= samples}
    if not on:
        return None, 0.0, 0.0
    strength = round(sum(level[x + y * gw] for x, y in on) / len(on), 1)
    share = len(on) / float(gw * gh)
    patches: list[list] = []
    while on:
        todo, patch = [on.pop()], []
        while todo:
            c = todo.pop()
            patch.append(c)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                q = (c[0] + d[0], c[1] + d[1])
                if q in on:
                    on.discard(q)
                    todo.append(q)
        patches.append(patch)
    big = max(len(p) for p in patches)
    cells = [c for p in patches if len(p) * 4 >= big for c in p]
    cw, ch = a["w"] / gw, a["h"] / gh
    x0, y0 = min(c[0] for c in cells), min(c[1] for c in cells)
    x1, y1 = max(c[0] for c in cells) + 1, max(c[1] for c in cells) + 1
    return (x0 * cw, y0 * ch, (x1 - x0) * cw, (y1 - y0) * ch), share, strength
