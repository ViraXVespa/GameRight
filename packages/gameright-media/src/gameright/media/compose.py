"""Composed promo edits for ``gameright media clip`` — ported from the
demo's clip_compose.py (promo / track hold its layers):

  punch     punch-in: ease into a box, hold, ease back out (zoom with back)
  callout   a box or ring (style) plus a promo chip label, optional
            leader line, staggered fade over [start, end]
  montage   clips joined with crossfades, each opening with its own
            chip title (top-left, centred on portrait), optional end card
  ba        before/after recipe: finds what changed; a small change
            gets zoom + wipe, a big one side by side
  spec      a JSON edit list: {"in": CLIP | "montage": [CLIPS],
            "titles": [...], "steps": [{"op": punch|callout|caption|
            ba|export, ...}]} run in order, each step's output feeding
            the next (paths relative to the spec file)
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from . import promo, track
from .clip import (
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


def montage(srcs: list, out: Path, titles: list[str] | None = None, fade: float = 0.4, end: tuple[str, str] | None = None, font: str = "",
            join: str = "fade", title_style: str = "chip", hold_end: float = 0.0, root: Path | None = None, base: Path = Path("."),
            size=(0, 0), fill: str = "pad", box=None, movie: str = "", run: Run | None = None) -> Path:
    """Each clip at size (else first clip size), title over its first
    1.6 s (portrait chip centred), joined by `join` (track.JOINS:
    fade, cut, dip, whip); then the optional end card. A src may be a
    dict {"clip": PATH, "title", "sub", "sub_size" (x h, default
    0.045), "trim": [IN, OUT] s (cut before a camera handback), "join"
    (how this segment joins the one before), "callouts": [callout
    steps]}; its callouts run on that segment only and share one
    `placed` list. fill track/focus/box crops EACH segment before chips
    and remaps callout geometry; comparison recipes rebuild clean A/B
    before native identity chips; segment box overrides the shared box;
    named boxes use the segment movie or shared movie. Native end cards
    are never cropped. hold_end freezes the last frame."""
    segs_in = [s if isinstance(s, dict) else {"clip": s} for s in srcs]
    if fade <= 0 and _fade_spent(join, segs_in, bool(end)):
        # A zero/negative fade on an xfade seam ends the output at
        # the first cut's offset, silently dropping every later
        # clip under a PASS (round-18 audit F1); clip.join refuses
        # the same value, and the montage refuses it before any
        # rendering. A montage whose seams are all "cut" (and which
        # has no end card) never spends the fade, so it is not
        # refused here.
        raise ClipError(
            f"montage fade is {fade}, not a positive number of seconds: "
            "a crossfade of 0 or less drops every clip after the first "
            "(the \"cut\" join makes a hard cut)"
        )
    run = run if run is not None else Run()
    srcs = [Path(s["clip"]) for s in segs_in]
    a = info(srcs[0])
    # Probe results are threaded through the whole assembly (issue
    # #346): a file is probed at most once per montage, and the result
    # is handed across the _step / track.join boundaries instead of
    # each site re-probing a file another site probed moments earlier.
    known: dict[Path, dict] = {srcs[0]: a}

    def probe(p: Path) -> dict:
        if p not in known:
            known[p] = info(p)
        return known[p]
    if fill in ("track", "focus", "box") and not size[0]:
        size = SIZES["x-portrait"]
    w, h = size if size[0] else (a["w"] - a["w"] % 2, a["h"] - a["h"] % 2)
    font = _font(font)
    titles = (titles or []) + [""] * len(srcs)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        segs = []
        for k, s in enumerate(srcs):
            original = s
            if segs_in[k].get("trim"):
                a0, a1 = (float(v) for v in segs_in[k]["trim"])
                _run(["-ss", "%.3f" % a0, "-i", str(s), "-t", "%.3f" % (a1 - a0), "-an", *H264, str(T / ("tr%d.mp4" % k))])
                s = T / ("tr%d.mp4" % k)
            # probe() returns the cached result for a file already
            # probed in this assembly: segment 0 untrimmed is the
            # file `a` probed above (issue #291), and the cache
            # generalises that reuse to every boundary (issue #346).
            source_info = probe(s)
            steps = segs_in[k].get("callouts", [])
            identity_pad = 0
            comparison = None
            if fill in ("track", "focus", "box"):
                explicit = segs_in[k].get("box", box)
                if fill == "box" and explicit is None:
                    raise ClipError("portrait fill box needs a segment box or --box")
                region = focus_region(steps, source_info, root, base, explicit, segs_in[k].get("movie", movie))
                geometry = track.portrait_geometry(region, source_info["w"], source_info["h"], (w, h))
                comparison = segs_in[k].get("comparison")
                sidecar = original.with_suffix(".comparison.json")
                if comparison is None and sidecar.is_file():
                    comparison = track.load_comparison_sidecar(sidecar)
                    comparison = dict(comparison, **{key: str((sidecar.parent / comparison[key]).resolve())
                                                     for key in ("before", "after")})
                if comparison is not None:
                    identity_pad = promo.identity_space(w, h)
                if comparison is not None and segs_in[k].get("trim"):
                    comparison = dict(comparison, trim=segs_in[k]["trim"])
                fitted = track.portrait(original if comparison is not None else s, region, T / ("f%d.mp4" % k),
                                              size=(w, h), comparison=comparison, base=base, defer_identity=comparison is not None)
                steps = [portrait_step(st, source_info, geometry, root, base) for st in steps]
            else:
                fitted = fit(s, (w, h), T / ("f%d.mp4" % k), fill) if (source_info["w"], source_info["h"]) != (w, h) else s
            seg_placed: list = [((0, h - identity_pad, w, identity_pad), 0, probe(fitted)["sec"], object())] if identity_pad else []
            for j, st in enumerate(steps):
                fitted = _step(st, fitted, T / ("c%d_%d.mp4" % (k, j)), T, root, font, base, seg_placed, run,
                               known=known)
            title = segs_in[k].get("title", titles[k])
            if title and title_style == "lower":
                fitted = track.lower_third(fitted, title, T / ("l%d.mp4" % k), segs_in[k].get("sub", ""), 0.1, 2.2, font,
                                                 float(segs_in[k].get("sub_size", track.SUB_K)), bottom_pad=identity_pad,
                                                 src_info=known.get(fitted))
                titles[k] = ""
            elif title:
                Image, *_ = promo._pil()
                titles[k] = title
                promo.chip(titles[k], segs_in[k].get("sub", ""), promo.COL[1], font, h, T / ("t%d.png" % k))
                with Image.open(T / ("t%d.png" % k)) as chip_img:
                    if chip_img.width > w * 0.92:
                        promo.resize_rgba(chip_img, (int(w * 0.92), max(1, int(chip_img.height * w * 0.92 / chip_img.width)))).save(T / ("t%d.png" % k))
                with Image.open(T / ("t%d.png" % k)) as chip_img:
                    lx = (w - chip_img.width) // 2 if h > w else int(30 * h / 720)
                ly = int(30 * h / 720)
                fc = ("[1:v]format=rgba,fade=t=in:st=0.1:d=0.3:alpha=1,fade=t=out:st=1.6:d=0.3:alpha=1[l];[0:v][l]overlay=%d:%d:shortest=1,format=yuv420p[o]" % (lx, ly))
                seg = T / ("s%d.mp4" % k)
                _run(["-i", str(fitted), "-loop", "1", "-framerate", "30", "-t", "%.3f" % probe(fitted)["sec"], "-i", str(T / ("t%d.png" % k)),
                      "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(seg)])
                fitted = seg
            if comparison is not None:
                fitted = promo.identities(fitted, T / ("identity%d.mp4" % k), comparison)
            segs.append(fitted)
        body = T / "body.mp4"
        track.join_each(segs, [segs_in[k].get("join", join) for k in range(1, len(segs))], fade, body,
                        first_info=known.get(segs[0])) if len(segs) > 1 else shutil.copy2(segs[0], body)
        if hold_end > 0:
            track.hold_end(body, hold_end, T / "held.mp4")
            body = T / "held.mp4"
        if end:
            promo.card(end[0], end[1], font, w, h, T / "e.png")
            _run(["-sseof", "-0.2", "-i", str(body), "-frames:v", "1", str(T / "last.png")])
            fc = ("[0:v]gblur=sigma=%.1f,eq=brightness=-0.18:saturation=0.8[eb];"
                  "[1:v]format=rgba,fade=t=in:st=0.15:d=0.45:alpha=1[ec];[eb][ec]overlay=0:0,format=yuv420p[o]") % (14 * h / 720)
            _run(["-loop", "1", "-framerate", "30", "-t", "1.8", "-i", str(T / "last.png"), "-loop", "1", "-framerate", "30", "-t", "1.8", "-i", str(T / "e.png"),
                  "-filter_complex", fc, "-map", "[o]", "-an", "-t", "1.8", *H264, str(T / "end.mp4")])
            track.join([body, T / "end.mp4"], join if join != "cut" else "fade", fade, out)
        else:
            shutil.copy2(body, out)
    return out


SMALL = 0.35  # ba: a change covering less than this share of the frame (padded box) is zoomed in on and wiped
SUBTLE = 24.0  # ba: a change whose mean difference (0-255 levels, changed cells) is at most this is wiped however wide


def ba(before: Path, after: Path, out: Path, box=None, layout: str = "auto", labels=("Before", "After"), zoom_in: float = 0.8,
       max_zoom: float = 2.5, font: str = "", style: str = "plain", subs=("", ""), end=None,
       src_info: dict | None = None) -> dict:
    """Before/after recipe. auto: find the change; a small one (padded
    box under SMALL of the frame) is zoomed in on (Ken Burns from the
    full frame over zoom_in s, at most max_zoom) and slider-wiped; a
    subtle one (strength at most SUBTLE, e.g. a shade change) is wiped
    however wide, since side by side hides it; a strong wide one is
    side by side. src_info: a caller that already probed `before`
    (_step, issue #346) threads its result in."""
    a = src_info if src_info is not None else info(before)
    found, share, strength = (box, -1.0, -1.0) if box else change_box(before, after)
    pick = {"layout": layout, "share": round(share, 3), "strength": strength, "box": None}
    zb = None
    if found:
        zb = aspect_box(found, a["w"] / a["h"], a["w"], a["h"], pad=0.35, min_w=a["w"] / max_zoom)
        pick["box"] = [round(v) for v in zb]
    if layout == "auto":
        small = zb is not None and zb[2] * zb[3] <= SMALL * a["w"] * a["h"]
        pick["layout"] = "wipe" if small or not found or strength <= SUBTLE else "sbs"
        if pick["layout"] == "sbs" and style == "promo" and 2 * a["w"] > 1920:
            pick["layout"], pick["why"] = "wipe", "promo: side by side would be %d wide" % (2 * a["w"])
    if pick["layout"] != "wipe":
        zb = None
    with tempfile.TemporaryDirectory() as td:
        legs = [before, after]
        if zb and pick["layout"] == "wipe":
            full = (0, 0, a["w"], a["h"])
            legs = [zoom(p, full, zb, Path(td) / ("z%d.mp4" % k), (a["w"], a["h"]), 0.0, zoom_in,
                         src_info=a if k == 0 else None) for k, p in enumerate(legs)]
            pick["zoom"] = round(a["w"] / zb[2], 2)
        if pick["layout"] == "wipe" and style == "promo":
            pick["promo"] = promo.wipe(legs[0], legs[1], out, ("BEFORE", "AFTER"), subs if any(subs) else labels, hold=max(1.2, zoom_in + 0.3), end=end, font=font)
            promo.recipe(out, before, after, labels=["BEFORE", "AFTER"], subs=list(subs if any(subs) else labels),
                               hold=max(1.2, zoom_in + 0.3), end=list(end) if end else None, font=font,
                               zoom=list(zb) if zb else None, zoom_in=zoom_in)
        elif pick["layout"] == "wipe":
            _fx_wipe(legs[0], legs[1], out, labels, hold=max(0.6, zoom_in + 0.3), font=font)
        else:
            sbs(legs[0], legs[1], out, labels, font, stack="v" if pick["layout"] == "stack" else "h")
    return pick


def _union(boxes) -> list[float]:
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return [x0, y0, max(b[0] + b[2] for b in boxes) - x0, max(b[1] + b[3] for b in boxes) - y0]


def _step(s: dict, cur: Path, nxt: Path, T: Path, root, font: str, base: Path, placed: list, run: Run,
          known: dict | None = None) -> Path:
    """One spec step from cur into nxt. placed: owned (chip rect, start,
    end, owner) records; legacy 3-tuples accepted. run: the Run whose
    regions/last_chip this step reads and appends to. known: the
    assembly's probe cache (montage's, issue #346) — the step reads
    cur's probe from it when present, writes its own probe back for
    later sites, and hands the result on to the leaf op instead of
    each layer paying its own ffprobe for the same file."""
    op = s["op"]
    i = known.get(cur) if known is not None else None
    if i is None:
        i = info(cur)
        if known is not None:
            known[cur] = i
    rel = lambda p: p if Path(p).is_absolute() else base / p  # noqa: E731
    box = box_px(s["box"], i["w"], i["h"], root, s.get("movie", "")) if "box" in s else None
    st, en = float(s.get("start", 0.0)), float(s.get("end", 0.0)) or i["sec"]
    avoid = [r for r, a, b, _ in track.chip_records(placed) if a < en and st < b]
    if op == "punch":
        punch(cur, box, nxt, s.get("start", 0.5), s.get("dur", 0.4), s.get("hold", 1.2), src_info=i)
    elif op == "callout" and "track" in s:
        rows = track.keys(s["track"], i["w"], i["h"], root, s.get("movie", ""), base)
        track.tracked(cur, rows, s["text"], nxt, st, en, s.get("color", "#ffd23f"), font, [], placed, src_info=i)
        run.regions.append(_union([track.at(rows, r[0]) for r in rows]))
    elif op == "callout":
        callout(cur, box, s["text"], nxt, st, en, s.get("color", "#ffd23f"), font, s.get("style", "box"), bool(s.get("leader", False)), avoid, run=run, src_info=i)
        run.regions.append(list(box))
        placed.append((tuple(run.last_chip), st, en, object()))
    elif op == "hold":
        track.hold(cur, float(s["at"]), float(s.get("dur", 1.0)), nxt, src_info=i)
    elif op == "lower_third":
        track.lower_third(cur, s["title"], nxt, s.get("sub", ""), s.get("start", 0.1), s.get("dur", 2.2), font,
                                float(s.get("sub_size", track.SUB_K)), src_info=i)
    elif op == "caption":
        caption(cur, s.get("text", ""), nxt, s.get("start", 0.0), s.get("end", 0.0), s.get("pos", "bottom"), font, src_info=i)
    elif op == "ba":
        ba(cur, rel(s["after"]), nxt, box, s.get("layout", "auto"), tuple(s.get("labels", ("Before", "After"))), font=font,
           style=s.get("style", "promo"), subs=tuple(s.get("subs", ("", ""))), end=tuple(s["end_card"]) if s.get("end_card") else None,
           src_info=i)
    elif op == "export":
        nxt = nxt.with_suffix(".gif" if s.get("for") == "gif" else ".mp4")
        src = cur
        if s.get("for") == "portrait" and s.get("fill") in ("track", "focus", "box"):
            if s.get("fill") == "box" and "box" not in s:
                raise ClipError("portrait fill box needs box")
            reg = box_px(s["box"], i["w"], i["h"], root, s.get("movie", "")) if "box" in s else (
                _union(run.regions) if run.regions else [i["w"] * 0.25, 0, i["w"] * 0.5, i["h"]])
            src = track.portrait(cur, reg, T / "portrait_focus.mp4", s.get("title", ""), s.get("sub", ""), font, size_of(s.get("size", "x-portrait")))
        elif s.get("for") == "portrait":
            target = size_of(s.get("size", "x-portrait"))
            src = fit(cur, target, T / "portrait_fit.mp4", s.get("fill", "blur"))
        _export(src, s.get("for", "x"), nxt, s.get("width", 0))
    else:
        raise ClipError("spec step: unknown op %r" % op)
    return nxt


def _number_field_error(d: dict, key: str, where: str) -> str:
    """Validate (and normalize) one numeric field of a spec document.

    The runner coerces these fields with float() — and a few readers
    (clip.caption) consume the raw value and compare it — so the load
    accepts exactly what float() accepts and rewrites a numeric string
    to the float it names, in place: every reader downstream then sees
    a number, and a non-numeric value refuses here instead of
    tracebacking there. Booleans are not numbers (float(True) parses,
    but True is never a timestamp). Returns the refusal text, or ''."""
    if key not in d:
        return ""
    head = f"{where} " if where else ""
    v = d[key]
    if isinstance(v, bool):
        return f"{head}\"{key}\" is {v!r}, not a number"
    if isinstance(v, (int, float)):
        return ""
    if isinstance(v, str):
        try:
            d[key] = float(v)
        except ValueError:
            return f"{head}\"{key}\" is {v!r}, not a number"
        return ""
    return f"{head}\"{key}\" is {v!r}, not a number"


_STEP_NUMBER_FIELDS = ("start", "end", "at", "dur", "sub_size")

_STEP_OP_NUMBER_FIELDS = {"export": ("width",)}

_STEP_TEXT_FIELDS = {
    "caption": ("text",),
    "lower_third": ("title", "sub"),
}

_EXPORT_KINDS = ("x", "gif", "portrait")  # the clip command's --kind choices

_STEP_REQUIRED_KEYS = {
    "callout": ("text",),
    "hold": ("at",),
    "lower_third": ("title",),
    "ba": ("after",),
}


def _step_number_error(s: dict, where: str) -> str:
    """The first wrong-typed numeric field of a spec step, or ''."""
    fields = _STEP_NUMBER_FIELDS + _STEP_OP_NUMBER_FIELDS.get(s.get("op"), ())
    for key in fields:
        err = _number_field_error(s, key, where)
        if err:
            return err
    if s.get("op") == "export" and "width" in s and s["width"] < 0:
        # A negative width is a number, so the type check passes it —
        # but export() feeds it to ffmpeg's scale expression, which
        # assigns it an unintended meaning and the run PASSes with an
        # arbitrarily scaled video. 0 is the sanctioned "default"
        # sentinel; below 0 refuses here, the way export() itself
        # refuses a negative CLI --width.
        head = f"{where} " if where else ""
        return f"{head}\"width\" is {s['width']!r}, not 0 or more"
    return ""


def _step_text_error(s: dict, where: str) -> str:
    """The first wrong-typed text field of a spec step, or ''.

    The runner hands these to the text layout bare — a caption's text
    to the subtitle writer, a lower-third's title/sub to PIL — so a
    non-string died as a TypeError/AttributeError mid-run; the load
    refuses it here instead. An export step's kind is held to the same
    choices the clip command's --kind flag allows: the spec spells the
    key "for" (a stray "kind" key is read as the same intent), and an
    unknown value silently produced the default MP4 export."""
    head = f"{where} " if where else ""
    for key in _STEP_TEXT_FIELDS.get(s.get("op"), ()):
        if key in s and not isinstance(s[key], str):
            return f"{head}\"{key}\" is {s[key]!r}, not text"
    if s.get("op") == "export":
        for key in ("for", "kind"):
            if key in s and s[key] not in _EXPORT_KINDS:
                return (
                    f"{head}(export) \"{key}\" is {s[key]!r}, "
                    f"not one of {', '.join(_EXPORT_KINDS)}"
                )
    return ""


def _step_caption_error(s: dict, where: str) -> str:
    """A caption step with nothing to caption, or a range that can
    never display, or ''.

    _step hands a caption's text/start/end to clip.caption bare: an
    empty (or absent) text rendered an uncaptioned re-encode under a
    PASS, and an end at or before the start drew nothing (end 0 is
    the sanctioned to-the-end). The clip command's caption refuses
    the same shapes; the spec load refuses them at the same standard.
    Runs after the number/text checks, so the fields it reads are
    already known to be a number and text."""
    if s.get("op") != "caption":
        return ""
    head = f"{where} " if where else ""
    text = s.get("text", "")
    if not isinstance(text, str) or not text.strip():
        return (
            f"{head}(caption) \"text\" is {text!r}, not caption text: "
            "a caption step with no text captions nothing"
        )
    start = s.get("start", 0.0)
    end = s.get("end", 0.0)
    if (
        isinstance(start, (int, float)) and not isinstance(start, bool)
        and isinstance(end, (int, float)) and not isinstance(end, bool)
        and end > 0 and end <= start
    ):
        return (
            f"{head}(caption) \"end\" is {end!r}, not after its "
            f"\"start\" {start!r}: the caption can never display "
            "(end 0 means to the end of the clip)"
        )
    return ""


def _text_field_error(d: dict, key: str, where: str) -> str:
    """A fragment's text field of the wrong type, or ''."""
    head = f"{where} " if where else ""
    if key in d and not isinstance(d[key], str):
        return f"{head}\"{key}\" is {d[key]!r}, not text"
    return ""


def _join_error(d: dict, where: str) -> str:
    """A "join" value outside track.JOINS, or ''.

    montage() hands the join to track.join_each, which looks it up in
    JOINS bare; an unknown value was silently ignored on the runs that
    never reached the lookup (a single segment) and a KeyError on the
    runs that did."""
    head = f"{where} " if where else ""
    if "join" in d and (not isinstance(d["join"], str) or d["join"] not in track.JOINS):
        return f"{head}\"join\" is {d['join']!r}, not one of {', '.join(track.JOINS)}"
    return ""


def _trim_error(seg: dict, where: str) -> str:
    """Validate (and normalize) a segment's trim pair, or ''.

    montage() unpacks trim as two floats; the load accepts an
    [in, out] pair of numbers (numeric strings read as the numbers
    they name, rewritten in place the way _number_field_error does)
    and refuses anything else — a bare string was iterated per
    character and died on float('s')."""
    if "trim" not in seg:
        return ""
    head = f"{where} " if where else ""
    v = seg["trim"]
    refusal = f"{head}\"trim\" is {v!r}, not an [in, out] pair of numbers"
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        return refusal
    pair = []
    for entry in v:
        if isinstance(entry, bool):
            return refusal
        try:
            pair.append(float(entry))
        except (TypeError, ValueError):
            return refusal
    seg["trim"] = pair
    return ""


_SEGMENT_TEXT_FIELDS = ("title", "sub", "movie")


def _segment_error(m, where: str) -> str:
    """The first wrong-shaped field of one montage segment, or ''.

    A segment is a clip path string or an object; montage() consumes
    the object's clip/title/sub/trim/join/callouts/box/movie bare, so
    each is checked here the way the steps surface checks its steps —
    a wrong type died mid-run as a traceback (an int title in the chip
    layout, an int clip in Path()) or was silently ignored under a
    PASS (an unknown join)."""
    if isinstance(m, str):
        return ""
    if not isinstance(m, dict):
        return f"{where} is {m!r}, not a clip path or an object"
    if "clip" not in m:
        return f"{where} has no \"clip\" key"
    if not isinstance(m["clip"], str):
        return f"{where} \"clip\" is {m['clip']!r}, not a path"
    for key in _SEGMENT_TEXT_FIELDS:
        err = _text_field_error(m, key, where)
        if err:
            return err
    err = (
        _number_field_error(m, "sub_size", where)
        or _trim_error(m, where)
        or _join_error(m, where)
    )
    if err:
        return err
    if "box" in m and not isinstance(m["box"], (str, list, tuple)):
        return f"{where} \"box\" is {m['box']!r}, not X,Y,W,H or a region name"
    if "comparison" in m and not isinstance(m["comparison"], dict):
        return f"{where} \"comparison\" is {m['comparison']!r}, not an object"
    if "callouts" in m:
        callouts = m["callouts"]
        if not isinstance(callouts, list) or any(not isinstance(s, dict) for s in callouts):
            return f"{where} \"callouts\" is not a list of objects"
        for s in callouts:
            err = (
                _step_presence_error(s, f"{where} callout")
                or _step_number_error(s, f"{where} callout")
                or _step_text_error(s, f"{where} callout")
                or _step_caption_error(s, f"{where} callout")
            )
            if err:
                return err
    return ""


def _montage_spec_error(d: dict) -> str:
    """The first wrong-shaped montage-level field of a spec, or ''.

    spec() hands titles/fade/end_card/join/title_style/font to
    montage() bare: a wrong type died mid-run (an int end_card in
    tuple(), a non-text title in the chip layout) or was silently
    ignored under a PASS (an unknown join, a string fade on a
    one-segment montage). The load refuses them here, at the steps
    surface's standard."""
    err = (
        _number_field_error(d, "fade", "")
        or _text_field_error(d, "font", "")
        or _join_error(d, "")
    )
    if err:
        return err
    if "fade" in d and d["fade"] <= 0 and _fade_spent(
            d.get("join", "fade"), d.get("montage", []), bool(d.get("end_card"))):
        # The fade reached the number check above, so it is a real
        # number (a numeric string was rewritten in place); a value
        # of 0 or less on a seam that would spend it drops every
        # clip after the first under a PASS (round-18 audit F1).
        # Seams that never spend it (all "cut", no end card) leave
        # the value dead, and dead values are not refused.
        return (
            f"\"fade\" is {d['fade']!r}, not a positive number of seconds: "
            "a crossfade of 0 or less drops every clip after the first "
            "(the \"cut\" join makes a hard cut)"
        )
    if "title_style" in d and d["title_style"] not in ("chip", "lower"):
        return f"\"title_style\" is {d['title_style']!r}, not one of chip, lower"
    if "titles" in d:
        titles = d["titles"]
        if not isinstance(titles, list) or any(not isinstance(t, str) for t in titles):
            return f"\"titles\" is {titles!r}, not a list of text"
    if d.get("end_card"):
        card = d["end_card"]
        if (not isinstance(card, (list, tuple)) or len(card) != 2
                or any(not isinstance(t, str) for t in card)):
            return f"\"end_card\" is {card!r}, not a [title, sub] pair of text"
    return ""


def _step_presence_error(s: dict, where: str) -> str:
    """The first load-bearing key a spec step is missing, or ''.

    _step reads these bare — s["op"] itself, a callout's s["text"], a
    hold's s["at"], a lower_third's s["title"], a ba's s["after"] — so
    a step without one died as a KeyError traceback mid-run; the load
    refuses it here instead. Keys the runner reads with .get (a
    caption's text, a punch's start/dur) stay optional."""
    head = f"{where} " if where else ""
    if "op" not in s:
        return f"{head}has no \"op\" key"
    for key in _STEP_REQUIRED_KEYS.get(s["op"], ()):
        if key not in s:
            return f"{head}({s['op']}) has no \"{key}\" key"
    return ""


def spec(path: Path, out: Path, root: Path | None = None) -> list[dict]:
    """Run a JSON edit list; returns one row per step (op, sec). Every
    path (clips, `after`, track .json files) is relative to the spec
    file's folder. Montage keys: join (fade|cut|dip|whip; a segment's
    own "join" overrides it at its seam), title_style (chip|lower),
    hold_end (s), and dict segments (title, sub, sub_size, trim, join,
    callouts, box). Final export {"for": "portrait", "fill":
    "track"|"focus"|"box", "size": "720x900"} crops per segment BEFORE
    callout/title chips, then draws a native end card. Comparison
    producers keep a .comparison.json clean-source recipe; legacy
    segments can supply comparison={before,after,labels,subs,hold,
    sweep,hold_b,zoom,zoom_in}. Paths are relative to the sidecar/spec.
    Both clean legs crop before identity chips; missing legs fail.
    Opaque legacy baked inputs need an explicit recipe, not guessed
    identity/timing. Non-montage annotation-only specs use the same
    crop-first path. The spec file is user-maintained: unreadable JSON,
    or a document of the wrong shape (not an object, no "in" and no
    "montage", "in" not a clip path, "steps"/"montage" not lists of the right entries, a
    numeric step field — start/end/at/dur/sub_size, hold_end, an
    export step's width — not a number, or an export step's width
    under 0; a numeric string is read as
    the number it names; a text step field — a caption's text, a
    lower-third's title/sub — not text; a caption step with no text,
    or a caption range whose end is not after its start; an export
    step's kind outside x/gif/portrait; a step
    missing a key its op reads bare — op itself, a callout's text, a
    hold's at, a lower_third's title, a ba's after — or a montage
    segment without a clip, a segment field of the wrong shape (clip
    not a path, title/sub/movie not text, trim not an [in, out] pair
    of numbers, join outside fade/cut/dip/whip, callouts not a list
    of step objects, box neither X,Y,W,H nor a region name), or a
    montage-level field of the wrong shape (fade not a number, or
    0 or less where an xfade seam would spend it, join
    or title_style outside their sets, titles not a list of text,
    end_card not a [title, sub] pair of text)), refuses with a
    ClipError naming the file instead of a traceback."""
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise ClipError(f"spec {path} is not valid JSON") from None
    if not isinstance(d, dict):
        raise ClipError(f"spec {path} is not usable: not a JSON object")
    if "steps" in d and (not isinstance(d["steps"], list)
                         or any(not isinstance(s, dict) for s in d["steps"])):
        raise ClipError(f"spec {path} is not usable: \"steps\" is not a list of objects")
    if "montage" in d and not isinstance(d["montage"], list):
        raise ClipError(f"spec {path} is not usable: \"montage\" is not a list")
    if "montage" not in d and "in" not in d:
        raise ClipError(f"spec {path} is not usable: no \"in\" clip and no \"montage\" list")
    if "in" in d and not isinstance(d["in"], str):
        raise ClipError(f"spec {path} is not usable: \"in\" is {d['in']!r}, not a clip path")
    # The fields the runner coerces bare (a step's start/end in
    # _step, hold's at/dur, a lower-third's sub_size, the montage's
    # hold_end/fade and every segment field montage() consumes) are
    # validated here, at the same load point: a wrong-shaped value
    # refuses instead of escaping _step/montage as a traceback or
    # being silently ignored, and a numeric string is normalized to
    # the float it names (see _number_field_error).
    for k, s in enumerate(d.get("steps", [])):
        err = (
            _step_presence_error(s, f"step {k}")
            or _step_number_error(s, f"step {k}")
            or _step_text_error(s, f"step {k}")
            or _step_caption_error(s, f"step {k}")
        )
        if err:
            raise ClipError(f"spec {path} is not usable: {err}")
    err = _number_field_error(d, "hold_end", "")
    if err:
        raise ClipError(f"spec {path} is not usable: {err}")
    if "montage" in d:
        err = _montage_spec_error(d)
        if err:
            raise ClipError(f"spec {path} is not usable: {err}")
    for m in d.get("montage", []):
        err = _segment_error(m, "a montage segment")
        if err:
            raise ClipError(f"spec {path} is not usable: {err}")
    if "montage" in d and len(d["montage"]) < 2:
        # A montage joins two or more clips: one named clip was a
        # plain re-encode under a PASS, and zero clips died inside
        # montage() as a raw IndexError (round-14 audit F2). The
        # count is checked after the field validation above, so a
        # short list with a wrong-shaped segment still names the
        # segment's own problem first. The single-segment montage()
        # call the native-portrait path makes internally does not
        # come through this load point.
        raise ClipError(
            f"spec {path} is not usable: \"montage\" names "
            f"{len(d['montage'])} clip(s); a montage joins two or more"
        )
    rel = lambda p: p if Path(p).is_absolute() else path.parent / p  # noqa: E731
    font = d.get("font", "")
    run = Run()
    rows, placed = [], []
    steps = list(d.get("steps", []))
    native = steps[-1] if steps and steps[-1].get("op") == "export" and steps[-1].get("for") == "portrait" and steps[-1].get("fill") in ("track", "focus", "box") else None
    native_size = size_of(native.get("size", "x-portrait")) if native else (0, 0)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        if "montage" in d:
            segs = [dict(m, clip=str(rel(m["clip"]))) if isinstance(m, dict) else rel(m) for m in d["montage"]]
            cur = montage(segs, T / "m.mp4", d.get("titles"), d.get("fade", 0.4), tuple(d["end_card"]) if d.get("end_card") else None, font,
                          d.get("join", "fade"), d.get("title_style", "chip"), float(d.get("hold_end", 0.0)), root, path.parent,
                          native_size, native["fill"] if native else "pad", native.get("box") if native else None, native.get("movie", "") if native else "",
                          run=run)
            rows.append({"op": "montage", "sec": info(cur)["sec"]})
        else:
            cur = rel(d["in"])
        if native and "montage" not in d and all(s["op"] in ("callout", "caption", "lower_third") for s in steps[:-1]):
            cur = montage([{"clip": cur, "callouts": steps[:-1], "title": native.get("title", ""), "sub": native.get("sub", "")}], T / "native.mp4", font=font, root=root, base=path.parent,
                          size=native_size, fill=native["fill"], box=native.get("box"), movie=native.get("movie", ""), run=run)
            steps = [native]
        for k, s in enumerate(steps):
            if native is s and ("montage" in d or cur == T / "native.mp4"):
                s = dict(s, fill="pad")  # already composed at native size; never crop the chips or card again

            try:
                cur = _step(s, cur, T / ("s%d.mp4" % k), T, root, font, path.parent, placed, run)
            except ClipError as e:
                raise ClipError("spec step %d: %s" % (k, e)) from None
            rows.append({"op": s["op"], "sec": info(cur)["sec"] if cur.suffix == ".mp4" else None})
        shutil.copy2(cur, out)
    return rows
