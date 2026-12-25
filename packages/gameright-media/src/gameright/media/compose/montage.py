from __future__ import annotations
import shutil
import tempfile
from pathlib import Path
from .. import promo, track
from ..clip import (
    H264, SIZES, ClipError, _font, _run, aspect_box, box_px, caption,
    change_box, export as _export, fit, info, size_of, sbs,
    wipe as _fx_wipe, zoom,
)
from .effects import Run, _fade_spent, focus_region, portrait_step
from .compare import _step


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
