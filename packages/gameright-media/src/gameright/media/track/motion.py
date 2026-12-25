from __future__ import annotations
import os
import shutil
import tempfile
from pathlib import Path
from .. import promo
from ..clip import H264, ClipError, _font, _run, aspect_box, info, join as _xfade_join, load_movies, trim, zoom
from .chips import _hit, at, corners, live_chips, place_chip
from .plates import join


class ChipMotion:
    """Sticky relative slot, short switch hold and eased motion, clamped
    every frame.

    Free-band fallback anchors stay locked and preserve identity
    reservations even when a subject box is too large for disjoint
    packing. Owner identity and occupancy are handled separately by
    live_chips.
    """

    def __init__(self, cw, ch, w, h, hold=0.18, ease=0.12):
        self.cw, self.ch, self.w, self.h = cw, ch, w, h
        self.hold, self.ease = hold, ease
        self.slot = None
        self.point = None
        self.pending = None
        self.since = self.last_t = 0.0

    def at(self, box, t, avoid=(), gap=4):
        import math
        x, y, bw, bh = box
        clamp = lambda p: (min(max(0, p[0]), max(0, self.w - self.cw)), min(max(0, p[1]), max(0, self.h - self.ch)))  # noqa: E731
        blocked = [box, *avoid]
        safe = lambda p: not any(_hit((*p, self.cw, self.ch), r) for r in blocked)  # noqa: E731
        reserved_free = lambda p: not any(_hit((*p, self.cw, self.ch), r) for r in avoid)  # noqa: E731
        slots = {"below": (x, y + bh + gap), "above": (x, y - self.ch - gap),
                 "right": (x + bw + gap, y), "left": (x - self.cw - gap, y)}
        slots = {key: clamp(p) for key, p in slots.items()}
        valid = {key: p for key, p in slots.items() if safe(p)}
        chosen = self.slot if self.slot in valid else next(iter(valid), "free")
        target = valid[chosen] if chosen in valid else place_chip(self.cw, self.ch, box, self.w, self.h, avoid, gap)
        # Keep a free-band anchor rather than chasing the least-overlap subject edge.
        # Oversized subject boxes can make fully disjoint packing impossible.
        if chosen == self.slot == "free" and self.point is not None:
            previous = tuple(int(round(v)) for v in clamp(self.point))
            if safe(previous) or (reserved_free(previous) and not safe(target)):
                target = previous
        if self.point is None:
            self.point, self.slot = target, chosen
        elif chosen != self.slot:
            if self.pending != chosen:
                self.pending, self.since = chosen, t
            if t - self.since < self.hold and safe(tuple(int(round(v)) for v in clamp(self.point))):
                self.last_t = t
                return tuple(int(round(v)) for v in clamp(self.point))
            self.slot, self.pending = chosen, None
        else:
            self.pending = None
        dt = max(0.0, t - self.last_t)
        alpha = 1.0 - math.exp(-dt / self.ease) if self.ease > 0 else 1.0
        point = clamp(tuple(a + (b - a) * alpha for a, b in zip(self.point, target)))
        rounded = tuple(int(round(v)) for v in point)
        if not safe(rounded):
            # A best-effort subject overlap must not defeat easing or reservations.
            fallback = not safe(target) or not safe(tuple(int(round(v)) for v in self.point))
            if not (fallback and reserved_free(rounded)):
                point = target
        self.point, self.last_t = point, t
        return tuple(int(round(v)) for v in point)


def tracked(src: Path, rows: list[list[float]], text: str, out: Path, start: float = 0.0, end: float = 0.0,
            color: str = "#ffd23f", font: str = "", avoid=(), placed: list | None = None, owner=None,
            src_info: dict | None = None) -> Path:
    """Track a box with a stable, eased chip slot; active during [start,end).

    placed receives (rect,t0,t1,owner) with a real per-callout identity
    (not label text); legacy 3-tuples are accepted. Other callouts avoid
    its live records. src_info: a caller that already probed src (the
    compose pipeline, issue #346) threads its result in instead of
    paying a second ffprobe for the same file.
    """
    Image, ImageColor, ImageDraw, _, _ = promo._pil()
    i = src_info if src_info is not None else info(src)
    w, h, fps = i["w"], i["h"], float(i["fps"]) or 30.0
    end = end or i["sec"]
    th = max(2, h // 180)
    rgb = ImageColor.getrgb(color)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        promo.chip(text, "", rgb + (255,), _font(font), int(h * 0.6), T / "c.png")
        c = Image.open(T / "c.png")
        if c.width > w or c.height > h:
            ratio = min(w / c.width, h / c.height)
            c = promo.resize_rgba(c, (max(1, int(c.width * ratio)), max(1, int(c.height * ratio))))
        motion = ChipMotion(c.width, c.height, w, h)
        owner = object() if owner is None else owner
        prior = list(placed or [])
        av = corners(w, h) + list(avoid)
        blank = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        # Frames outside [start, end) are the blank itself. Encode it
        # once and link that file into the sequence instead of paying a
        # full-frame PNG encode for every out-of-window frame: measured
        # at ~26 ms per 640x360 frame, the repeated blank encodes were
        # a third of a narrow-window tracked call's wall time (issue
        # #291). The sequence bytes ffmpeg reads are unchanged.
        blank_path = T / "blank.png"
        blank.save(blank_path)
        for n in range(int(round(i["sec"] * fps))):
            t = n / fps
            frame = T / ("o%05d.png" % n)
            if not (start <= t < end):
                try:
                    os.link(blank_path, frame)
                except OSError:
                    shutil.copy2(blank_path, frame)
                continue
            img = blank.copy()
            x, y, bw, bh = at(rows, t)
            ImageDraw.Draw(img).rectangle([x, y, x + bw, y + bh], outline=rgb, width=th)
            live = live_chips(prior, t, owner)
            p = motion.at((x, y, bw, bh), t, av + live, th)
            img.alpha_composite(c, p)
            if placed is not None:
                placed.append(((p[0], p[1], c.width, c.height), max(t, start), min((n + 1) / fps, end), owner))
            img.save(frame)
        _run(["-i", str(src), "-framerate", "%g" % fps, "-i", str(T / "o%05d.png"),
              "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[o]", "-map", "[o]", "-an", *H264, str(out)])
    return out


def hold(src: Path, t: float, dur: float, out: Path, src_info: dict | None = None) -> Path:
    """Play to t, freeze that frame for dur seconds, play on (total =
    clip + dur). src_info: a caller that already probed src (the
    compose pipeline, issue #346) threads its result in."""
    i = src_info if src_info is not None else info(src)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        _run(["-ss", "%.3f" % t, "-i", str(src), "-frames:v", "1", str(T / "f.png")])
        _run(["-loop", "1", "-framerate", "%g" % i["fps"], "-t", "%.3f" % dur, "-i", str(T / "f.png"), "-vf", "format=yuv420p", *H264, str(T / "h.mp4")])
        parts = [T / "h.mp4", T / "b.mp4"]
        _run(["-i", str(src), "-ss", "%.3f" % t, "-an", *H264, str(T / "b.mp4")])
        if t > 0.02:
            _run(["-i", str(src), "-t", "%.3f" % t, "-an", *H264, str(T / "a.mp4")])
            parts.insert(0, T / "a.mp4")
        join(parts, "cut", 0.0, out)
    return out


def hold_end(src: Path, dur: float, out: Path) -> Path:
    _run(["-i", str(src), "-vf", "tpad=stop_mode=clone:stop_duration=%.3f,format=yuv420p" % dur, "-an", *H264, str(out)])
    return out
