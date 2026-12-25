from __future__ import annotations
import tempfile
from pathlib import Path
from .. import promo, track
from ..clip import (
    H264, SIZES, ClipError, _font, _run, aspect_box, box_px, caption,
    change_box, export as _export, fit, info, size_of, sbs,
    wipe as _fx_wipe, zoom,
)


class Run:
    """The state one compose run's steps share. spec() and
    montage() create one per run (a caller driving the steps itself
    may pass its own) and every step of the run receives it, so the
    state's lifetime is the run's: nothing survives into the next
    run, and no step can see another run's leftovers. This object
    replaces the module globals LAST_CHIP / REGIONS, whose clearing
    ritual (spec() emptied REGIONS on entry; montage() never did)
    let one run's state leak into any later reader that did not
    know to clear it first (issue #294).

    last_chip: the last static callout's chip rect (x, y, w, h) —
    callout() records it, _step reads it into the run's `placed`
    records, and later callouts nudge their chips off those.
    regions: the run's callout / track regions — a portrait
    --fill track|focus export crops to their union.
    """

    def __init__(self) -> None:
        self.last_chip: list[float] = []
        self.regions: list[list[float]] = []


def punch(src: Path, box, out: Path, start: float = 0.5, dur: float = 0.4, hold: float = 1.2,
          src_info: dict | None = None) -> Path:
    i = src_info if src_info is not None else info(src)
    return zoom(src, (0, 0, i["w"], i["h"]), box, out, (0, 0), start, dur, back=hold, src_info=i)


def callout(src: Path, box, text: str, out: Path, start: float = 0.0, end: float = 0.0, color: str = "#ffd23f", font: str = "",
            shape: str = "box", leader: bool = False, avoid=(), run: Run | None = None,
            src_info: dict | None = None) -> Path:
    """Box or ring outline + chip: the chip sits below the shape (above
    it when it is in the lower half), kept inside the frame, offset by
    a leader line when `leader`; the shape fades in first and the chip
    0.2 s later (out in reverse). The placed chip's rect is recorded
    on `run` (a throwaway Run when the caller passes none). src_info:
    a caller that already probed src (_step, issue #346) threads its
    result in instead of paying a second ffprobe for the same file."""
    run = run if run is not None else Run()
    Image, ImageColor, ImageDraw, _, _ = promo._pil()
    i = src_info if src_info is not None else info(src)
    w, h = i["w"], i["h"]
    end = end or i["sec"]
    th = max(2, h // 180)
    font = _font(font)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        promo.chip(text, "", ImageColor.getrgb(color) + (255,), font, int(h * 0.6), T / "c.png")
        c = Image.open(T / "c.png")
        if c.width > w or c.height > h:
            ratio = min(w / c.width, h / c.height)
            c = promo.resize_rgba(c, (max(1, int(c.width * ratio)), max(1, int(c.height * ratio))))
        img, lab = Image.new("RGBA", (w, h), (0, 0, 0, 0)), Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        x, y, bw, bh = [int(v) for v in box]
        rgb = ImageColor.getrgb(color)
        (d.ellipse if shape == "ring" else d.rectangle)([x, y, x + bw, y + bh], outline=rgb, width=th)
        gap = h // 12 if leader else th
        below = y + bh / 2 < h / 2
        # keep out of the label/title corners and of chips already placed (track.place_chip)
        cx, cy = track.place_chip(c.width, c.height, (x + (bw // 2 if leader else 0), y, bw, bh), w, h,
                                        track.corners(w, h) + list(avoid), gap)
        below = cy > y
        run.last_chip = [cx, cy, c.width, c.height]
        if leader:
            d.line([(x + bw // 2, y + bh if below else y), (cx + th, cy if below else cy + c.height)], fill=rgb, width=th)
        lab.alpha_composite(c, (cx, cy))
        img.save(T / "o.png")
        lab.save(T / "l.png")
        f = min(0.25, (end - start) / 5)
        g = min(0.2, (end - start) / 5)
        fade = "format=rgba,fade=t=in:st=%.3f:d=%.3f:alpha=1,fade=t=out:st=%.3f:d=%.3f:alpha=1"
        fc = ("[1:v]%s[s];[2:v]%s[c];[0:v][s]overlay=0:0:shortest=1[a];[a][c]overlay=0:0:shortest=1,format=yuv420p[o]"
              % (fade % (start, f, end - f, f), fade % (start + g, f, end - f - g, f)))
        loop = ["-loop", "1", "-framerate", str(round(float(i["fps"])) or 30), "-t", "%.3f" % i["sec"]]
        _run(["-i", str(src), *loop, "-i", str(T / "o.png"), *loop, "-i", str(T / "l.png"),
              "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
    return out


def focus_region(steps: list[dict], info: dict, root=None, base=Path("."), box=None, movie=""):
    """One segment's source region; never union regions from unrelated
    segments."""
    if box is not None:
        return box_px(box, info["w"], info["h"], root, movie)
    boxes = []
    for step in steps:
        if "track" in step:
            rows = track.keys(step["track"], info["w"], info["h"], root, step.get("movie", ""), base)
            boxes.extend(row[1:] for row in rows)
        elif "box" in step:
            boxes.append(box_px(step["box"], info["w"], info["h"], root, step.get("movie", "")))
    return _union(boxes) if boxes else [info["w"] * 0.25, 0, info["w"] * 0.5, info["h"]]


def portrait_step(step: dict, info: dict, geometry, root=None, base=Path(".")) -> dict:
    """Resolve source-coordinate boxes/tracks once, then move them to
    the cropped canvas."""
    step = dict(step)
    if "box" in step:
        step["box"] = track.portrait_box(box_px(step["box"], info["w"], info["h"], root, step.get("movie", "")), geometry)
    if "track" in step:
        step["track"] = [[row[0], *track.portrait_box(row[1:], geometry)] for row in
                         track.keys(step["track"], info["w"], info["h"], root, step.get("movie", ""), base)]
    return step


def _fade_spent(join_style: str, segments: list, has_end_card: bool) -> bool:
    """True when some montage seam will spend the montage `fade` on
    an xfade: a seam styled "fade" (track.JOINS maps it to the
    caller's fade; "dip"/"whip" spend fixed durations and "cut"
    spends none), plus the end-card seam, which montage() joins
    with the top-level style — or "fade" when that style is "cut"."""
    styles = [
        seg.get("join", join_style) if isinstance(seg, dict) else join_style
        for seg in segments[1:]
    ]
    if has_end_card:
        styles.append("fade" if join_style == "cut" else join_style)
    return "fade" in styles


def _union(boxes) -> list[float]:
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return [x0, y0, max(b[0] + b[2] for b in boxes) - x0, max(b[1] + b[3] for b in boxes) - y0]
