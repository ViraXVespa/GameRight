"""Scene-tracking and montage helpers for ``gameright media clip`` —
ported from the demo's clip_track.py.

  keys / track   a callout box over time: inline [[t, x, y, w, h], ...],
                 a named track in movies.json (movie["tracks"][name],
                 same rows, px or fractions), or a per-frame JSON file
                 ([{"t": s, "box": [...]}, ...])
  tracked        keyed box with owned half-open occupancy and a
                 sticky/eased/clamped chip slot
  hold           freeze one frame for a while, then play on
  lower_third    a full-width title strip low in the frame (distinct
                 from the top-left chip titles)
  place_chip     chip spot beside a box that keeps out of the
                 label/title corners and of chips already placed
  portrait       the subject-tracking portrait fill: crop source
                 pixels to the native canvas before any chips, with
                 comparison rebuilds from clean legs (reframe)
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from . import promo
from .clip import H264, ClipError, _font, _run, aspect_box, info, join as _xfade_join, load_movies, trim, zoom

# Label and title corners: ba/wipe labels and montage chip titles sit top-left and top-right.
CORNERS = ((0.0, 0.0, 0.36, 0.2), (0.64, 0.0, 0.36, 0.2))


def corners(w: int, h: int) -> list[tuple[float, float, float, float]]:
    return [(0, 0, w, h * 0.2)] if h > w else [(x * w, y * h, cw * w, ch * h) for x, y, cw, ch in CORNERS]


def _hit(a, b) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def place_chip(cw: int, ch: int, box, w: int, h: int, avoid=(), gap: int = 4) -> tuple[int, int]:
    """Find an in-frame spot clear of the subject box and avoid rectangles.

    Prefer below/above/right/left, then rectangle edges. If packing is
    impossible, reserve avoid rectangles first, then minimize subject
    overlap; never return negatives. Identity/title reservations are
    hard constraints whenever any reserved-free spot exists.
    """
    x, y, bw, bh = box
    clamp = lambda cx, cy: (int(min(max(0, cx), max(0, w - cw))), int(min(max(0, cy), max(0, h - ch))))  # noqa: E731
    blocked = [box, *avoid]
    cands = [(x, y + bh + gap), (x, y - ch - gap), (x + bw + gap, y), (x - cw - gap, y)]
    xs, ys = [0, w - cw, x], [0, h - ch, y]
    for rx, ry, rw, rh in blocked:
        xs.extend((rx - cw - gap, rx + rw + gap))
        ys.extend((ry - ch - gap, ry + rh + gap))
    cands.extend((cx, cy) for cy in ys for cx in xs)
    candidates = list(dict.fromkeys(clamp(cx, cy) for cx, cy in cands))
    for cx, cy in candidates:
        if not any(_hit((cx, cy, cw, ch), r) for r in blocked):
            return cx, cy

    def overlap(p):
        cx, cy = p
        areas = [max(0, min(cx + cw, r[0] + r[2]) - max(cx, r[0])) *
                 max(0, min(cy + ch, r[1] + r[3]) - max(cy, r[1])) for r in blocked]
        return sum(areas[1:]), areas[0]

    return min(candidates, key=overlap)


def _is_number(v) -> bool:
    """A JSON number, as clip.region validates them: bools are not
    numbers, and a numeric string is a wrong type, not a coercion."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _checked_rows(rows, source: str) -> list[list[float]]:
    """Track rows as floats, or a ClipError naming the source: every
    row must be [t, x, y, w, h] numbers — the conversion in keys()
    used to meet a wrong-typed value or a short box as a bare
    ValueError / IndexError traceback."""
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, (list, tuple)) or len(r) != 5:
            raise ClipError(f"{source} is not usable: row {i + 1} is not a [t, x, y, w, h] row")
        for v in r:
            if not _is_number(v):
                raise ClipError(f"{source} is not usable: row {i + 1} value {v!r} is not a number")
        out.append([float(v) for v in r])
    return out


def keys(spec, w: int, h: int, root: Path | None = None, movie: str = "", base: Path | None = None) -> list[list[float]]:
    """Track rows [t, x, y, w, h] in px, sorted by t. The row sources
    are user-maintained data: a row whose t or box entries are not
    numbers, or whose box does not carry 4 entries, refuses with a
    ClipError naming the file instead of a traceback."""
    if isinstance(spec, str):
        p = Path(spec) if Path(spec).is_absolute() else (base or Path.cwd()) / spec
        if spec.endswith(".json") and p.is_file():
            try:
                frames = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
                raise ClipError(f"track file {p} is not usable: not readable JSON ({e})") from None
            if not isinstance(frames, list) or not all(
                isinstance(r, dict) and "t" in r and isinstance(r.get("box"), (list, tuple))
                for r in frames
            ):
                raise ClipError(f"track file {p} is not usable: rows must be objects with \"t\" and \"box\"")
            spec = _checked_rows([[r["t"], *r["box"]] for r in frames], f"track file {p}")
        else:
            mpath = (root or Path.cwd()) / "tools" / "data" / "movies.json"
            if not mpath.is_file():
                raise ClipError(f"no tools/data/movies.json under {root or Path.cwd()} for track {spec!r}")
            m = load_movies(mpath).get(movie, {})
            if not isinstance(m, dict):
                raise ClipError(f"movies.json {mpath} is not usable: movie {movie!r} is not an object")
            if spec not in m.get("tracks", {}):
                raise ClipError("no track %r in movie %r" % (spec, movie))
            track_rows = m["tracks"][spec]
            if not isinstance(track_rows, list):
                raise ClipError(f"movies.json {mpath} is not usable: track {spec!r} is not a list of rows")
            spec = _checked_rows(track_rows, f"movies.json {mpath} (track {spec!r})")
    elif isinstance(spec, list):
        spec = _checked_rows(spec, "track")
    rows = []
    for r in spec:
        v = r[1:5]
        if all(a <= 1.0 for a in v):
            v = [v[0] * w, v[1] * h, v[2] * w, v[3] * h]
        rows.append([r[0], *v])
    if not rows:
        raise ClipError("empty track")
    return sorted(rows)


def at(rows: list[list[float]], t: float) -> list[float]:
    """The box at time t (same interpolation as expr)."""
    if t <= rows[0][0]:
        return rows[0][1:]
    for a, b in zip(rows, rows[1:]):
        if t < b[0]:
            f = (t - a[0]) / max(1e-3, b[0] - a[0])
            return [a[k] + (b[k] - a[k]) * f for k in range(1, 5)]
    return rows[-1][1:]


def chip_records(placed):
    """Read owned (rect,start,end,owner) records and legacy 3-tuples."""
    for row in placed or ():
        yield (*row[:3], row[3] if len(row) > 3 else None)


def live_chips(placed, t: float, owner=None):
    """Half-open windows; a callout never avoids its own previous-frame
    records."""
    return [rect for rect, start, end, other in chip_records(placed)
            if start <= t < end and (owner is None or other is not owner)]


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


PLATE_W = 0.44  # lower-third plate width cap, share of the frame width
SUB_K = 0.045  # lower-third subline height as a share of the frame height


def strip_png(title: str, sub: str, w: int, h: int, font: str, path: Path, accent=(255, 206, 92, 255), sub_k: float = SUB_K, bottom_pad: int = 0) -> tuple[int, int]:
    """Lower-third strip, bottom-centre (clear of the top BEFORE/AFTER
    chips): a dark plate sized to the text, accent bar on its left, title
    and optional subline (sub_k x h). Returns its (y, height)."""
    Image, _, ImageDraw, _, _ = promo._pil()
    k = h / 720
    f1, f2 = promo._f(font, int(46 * k)), promo._f(font, max(10, int(sub_k * h)), "Medium")
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    t1 = d.textbbox((0, 0), title, font=f1)
    t2 = d.textbbox((0, 0), sub, font=f2) if sub else (0, 0, 0, 0)
    room = int(w * PLATE_W) - int(62 * k)  # the promo BEFORE/AFTER chips sit bottom-left/right: keep the plate between them
    while max(t1[2], t2[2]) > room and f1.size > 12:
        f1, f2 = promo._f(font, f1.size - 2), promo._f(font, max(10, f2.size - 1), "Medium")
        t1, t2 = d.textbbox((0, 0), title, font=f1), (d.textbbox((0, 0), sub, font=f2) if sub else (0, 0, 0, 0))
    pad = int(18 * k)
    bh = pad * 2 + (t1[3] - t1[1]) + ((t2[3] - t2[1]) + int(10 * k) if sub else 0)
    bw = min(w, max(t1[2], t2[2]) + int(64 * k) + pad)
    x, y = (w - bw) // 2, int(h * 0.95) - bh - bottom_pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + bw, y + bh], fill=(12, 12, 16, 200))
    d.rectangle([x + int(16 * k), y + pad, x + int(24 * k), y + bh - pad], fill=accent)
    d.text((x + int(44 * k), y + pad - t1[1]), title, font=f1, fill=(245, 245, 245, 255))
    if sub:
        d.text((x + int(44 * k), y + pad + (t1[3] - t1[1]) + int(10 * k) - t2[1]), sub, font=f2, fill=(200, 200, 205, 255))
    img.save(path)
    return y, bh


def lower_third(src: Path, title: str, out: Path, sub: str = "", start: float = 0.1, dur: float = 2.2, font: str = "",
                sub_k: float = SUB_K, bottom_pad: int = 0, src_info: dict | None = None) -> Path:
    i = src_info if src_info is not None else info(src)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        strip_png(title, sub, i["w"], i["h"], _font(font), T / "s.png", sub_k=sub_k, bottom_pad=bottom_pad)
        fc = ("[1:v]format=rgba,fade=t=in:st=%.3f:d=0.3:alpha=1,fade=t=out:st=%.3f:d=0.3:alpha=1[l];"
              "[0:v][l]overlay=0:0:shortest=1,format=yuv420p[o]") % (start, start + max(0.4, dur - 0.3))
        _run(["-i", str(src), "-loop", "1", "-framerate", "30", "-t", "%.3f" % i["sec"], "-i", str(T / "s.png"),
              "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
    return out


JOINS = {"fade": ("fade", None), "cut": ("cut", 0.0), "dip": ("fadeblack", 0.5), "whip": ("slideleft", 0.25)}


def join(segs: list[Path], how: str, fade: float, out: Path, first_info: dict | None = None) -> Path:
    """Montage join: fade (crossfade by `fade`), cut (straight concat),
    dip (through black) or whip (fast slide). first_info: a caller that
    already probed segs[0] (the compose pipeline, issue #346) threads
    its result in instead of paying a second ffprobe for the same file."""
    tr, d = JOINS[how]
    if tr == "cut":
        first = first_info if first_info is not None else info(segs[0])
        norm = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,fps=%s,format=yuv420p,setsar=1" % (
            first["w"], first["h"], first["w"], first["h"], first["fps"])
        n = len(segs)
        fc = ";".join("[%d:v]%s[v%d]" % (k, norm, k) for k in range(n)) + ";" + "".join("[v%d]" % k for k in range(n)) + "concat=n=%d:v=1:a=0[o]" % n
        _run([a for s in segs for a in ("-i", str(s))] + ["-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
        return out
    return _xfade_join(segs, d if d is not None else fade, out, tr, first_info=first_info)


def join_each(segs: list[Path], hows: list[str], fade: float, out: Path, first_info: dict | None = None) -> Path:
    """Join with one way per seam (hows[k] joins segs[k] to segs[k + 1]);
    one way for all -> join(). first_info threads a caller's existing
    probe of segs[0] into the first seam only (issue #346); later seams
    start from join outputs nobody has probed."""
    if len(set(hows)) <= 1:
        return join(segs, hows[0] if hows else "fade", fade, out, first_info=first_info)
    with tempfile.TemporaryDirectory() as td:
        acc = segs[0]
        for k, s in enumerate(segs[1:]):
            nxt = Path(td) / ("j%d.mp4" % k)
            join([acc, s], hows[k], fade, nxt, first_info=first_info if k == 0 else None)
            acc = nxt
        shutil.copy2(acc, out)
    return out


def portrait_geometry(region, w: int, h: int, size=(720, 1280)):
    """Shared source crop and native-canvas content rectangle for
    portrait/map boxes."""
    W, H = size
    ph = min(H, W * 9 // 8) // 2 * 2
    aspect = W / ph
    x, y, cw, ch = aspect_box(region, aspect, w, h, pad=0.125, min_w=h * 0.6 * aspect)
    cw, ch = max(2, int(cw) // 2 * 2), max(2, int(ch) // 2 * 2)
    return (int(min(x, w - cw)), int(min(y, h - ch)), cw, ch), (0, (H - ph) // 2, W, ph)


def portrait_box(box, geometry):
    """Map source-pixel callout geometry after the portrait crop (not
    burned-in chips)."""
    (x, y, cw, ch), (dx, dy, dw, dh) = geometry
    return [(box[0] - x) * dw / cw + dx, (box[1] - y) * dh / ch + dy, box[2] * dw / cw, box[3] * dh / ch]


def load_comparison_sidecar(sidecar: Path) -> dict:
    """Load a producer's .comparison.json sidecar, refusing in plain
    words when it is not readable JSON or not an object naming
    "before" and "after" — the shape every comparison recipe needs.
    The one guarded load, shared by the montage compose site and
    reframe() so a bad sidecar refuses the same way from either door.
    """
    try:
        comparison = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise ClipError(f"comparison sidecar {sidecar} is not usable: not readable JSON") from None
    if not isinstance(comparison, dict) or "before" not in comparison or "after" not in comparison:
        raise ClipError(f"comparison sidecar {sidecar} is not usable: "
                        "it must be an object naming \"before\" and \"after\"")
    return comparison


def reframe(src: Path, region, out: Path, size, comparison=None, base=Path("."), identity=True) -> bool:
    """Rebuild a known comparison from clean legs, crop both, THEN draw
    native identity chips.

    Explicit spec recipes or the producer's sidecar are required; opaque
    legacy video cannot reveal hidden source pixels or reliable
    comparison timing. Missing legs fail.
    """
    sidecar = src.with_suffix(".comparison.json")
    if comparison is None:
        if not sidecar.is_file():
            return False
        comparison = load_comparison_sidecar(sidecar)
        base = sidecar.parent
    d = dict(comparison)
    expected = d.pop("source_sha256", None)
    if expected and promo._digest(src) != expected:
        raise ClipError("comparison recipe is stale for baked source: " + str(src))
    clean_hashes = d.pop("clean_sha256", None)
    before, after = [Path(d.pop(key)) for key in ("before", "after")]
    legs = [p if p.is_absolute() else base / p for p in (before, after)]
    for leg in legs:
        if not leg.is_file():
            raise ClipError("comparison clean source missing: " + str(leg))
    if clean_hashes and [promo._digest(leg) for leg in legs] != clean_hashes:
        raise ClipError("comparison clean sources changed since baking")
    zoom_spec, zoom_in = d.pop("zoom", None), d.pop("zoom_in", 0.8)
    start, end = d.pop("trim", (0, None))
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        for k, leg in enumerate(legs):
            if zoom_spec:
                i = info(leg)
                leg = zoom(leg, (0, 0, i["w"], i["h"]), zoom_spec, T / ("z%d.mp4" % k), (i["w"], i["h"]), 0, zoom_in)
            legs[k] = portrait(leg, region, T / ("p%d.mp4" % k), size=size, comparison=False)
        promo.wipe(legs[0], legs[1], T / "native.mp4", record=False, identity=identity, **d)
        if start or end is not None:
            trim(T / "native.mp4", start, end if end is not None else info(T / "native.mp4")["sec"], out)
        else:
            shutil.copy2(T / "native.mp4", out)
    return True


def portrait(src: Path, region, out: Path, title: str = "", sub: str = "", font: str = "", size=(720, 1280), comparison=None, base=Path("."), defer_identity=False) -> Path:
    """Crop source pixels to the native canvas before any chips; optional
    band text.

    size is preserved (including 4:5); geometry is shared with
    portrait_box. Known comparisons rebuild clean A/B legs and redraw
    identity after cropping.
    """
    Image, _, ImageDraw, _, _ = promo._pil()
    if comparison is not False and reframe(src, region, out, size, comparison, base, identity=not defer_identity):
        return out
    i = info(src)
    W, H = size
    (cx, cy, cw, ch), (_, top, _, ph) = portrait_geometry(region, i["w"], i["h"], size)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        f1, f2 = promo._f(_font(font), int(0.06 * H)), promo._f(_font(font), int(0.032 * H), "Medium")
        for txt, f, band_y in ((title, f1, top // 2), (sub, f2, top + ph + (H - top - ph) // 2)):
            if txt:
                b = d.textbbox((0, 0), txt, font=f)
                while b[2] - b[0] > W * 0.92 and f.size > 12:
                    f = promo._f(_font(font), f.size - 4)
                    b = d.textbbox((0, 0), txt, font=f)
                d.text(((W - (b[2] - b[0])) // 2 - b[0], band_y - (b[3] - b[1]) // 2 - b[1]), txt, font=f, fill=(245, 245, 245, 255))
        img.save(T / "bands.png")
        fc = ("[0:v]crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos,setsar=1,pad=%d:%d:0:%d:color=0x0c0c10[v];"
              "[v][1:v]overlay=0:0:shortest=1,format=yuv420p[o]") % (int(cw) // 2 * 2, int(ch) // 2 * 2, int(cx), int(cy), W, ph, W, H, top)
        _run(["-i", str(src), "-loop", "1", "-framerate", "30", "-t", "%.3f" % i["sec"], "-i", str(T / "bands.png"),
              "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
    return out
