from __future__ import annotations
import tempfile
from pathlib import Path
from .. import promo, track
from ..clip import (
    H264, SIZES, ClipError, _font, _run, aspect_box, box_px, caption,
    change_box, export as _export, fit, info, size_of, sbs,
    wipe as _fx_wipe, zoom,
)
from .effects import Run, _union, callout, punch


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
