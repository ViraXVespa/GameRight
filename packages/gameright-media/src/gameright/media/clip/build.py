from __future__ import annotations
import json
import os
import shutil
from pathlib import Path
from gameright.core.found import Found, _rel, _root
from .formats import ClipError, SIZES, _TWO_INPUT, _bad_clip_out
from .cues import _clip_failed, _end_card, _labels, _parse_cues
from .ops import box_px, crop, fit, join, trim, zoom
from .text import caption
from .output import export, sbs
from .probe import info, size_of
from .effects import mark, pip, wipe
from .regions import _region_ops
from .setup import _clip_setup


def build_clip(root: Path, op: str, inputs: list[Path], opts) -> Found:
    """Run one clip op. ``opts`` is the parsed-args namespace (duck-typed)."""
    setup = _clip_setup(root, op, inputs, opts)
    if isinstance(setup, Found):
        return setup
    get, opt, dest, out, _drop_stage = setup
    problems: list[str] = []
    extra_lines: list[str] = []
    extra_fields: dict = {}
    try:
        if op == "info":
            pass
        elif op == "spec":
            from .. import compose
            rows = compose.spec(inputs[0], out, root)
            extra_lines.append("spec: %s" % json.dumps(rows))
        elif op == "trim":
            start = float(opt("start", 0.0))
            end = float(get("end", 0.0))
            if start < 0 or end < 0:
                # ffmpeg clamps a negative -ss to 0, so --start -1
                # silently trimmed from the beginning instead of
                # refusing; negative times are refused like the other
                # negative numeric options.
                raise ClipError(
                    f"trim times must be 0 or more (start={start}, end={end}); "
                    "a negative time names no point in the clip"
                )
            if end > 0 and end <= start:
                # A reversed range reached ffmpeg, whose refusal is
                # its own raw wording; caption/zoom refuse the same
                # shape here in plain words (round-18 audit F2).
                raise ClipError(
                    f"trim ends at {end} but starts at {start}: "
                    "the trim's end must be after its start "
                    "(end 0 means to the end of the clip)"
                )
            trim(inputs[0], start, end, out)
        elif op == "join":
            join(inputs, float(get("fade", 0.5)), out, str(get("transition", "fade")))
        elif op == "caption":
            cues = _parse_cues(get("cue"))
            if cues:
                caption(inputs[0], "", out, font=str(get("font", "")), cues=cues)
            else:
                text = str(get("text", ""))
                start = float(opt("start", 0.0))
                end = float(get("end", 0.0))
                if not text.strip():
                    raise ClipError(
                        "caption has nothing to caption: pass --text or "
                        "--cue START,END,TEXT (an uncaptioned re-encode "
                        "is not a caption)"
                    )
                if end > 0 and end <= start:
                    raise ClipError(
                        f"caption ends at {end} but starts at {start}: "
                        "a caption whose end is not after its start can "
                        "never display (end 0 means to the end of the clip)"
                    )
                caption(inputs[0], text, out, start, end,
                        str(get("pos", "bottom")), str(get("font", "")))
        elif op == "sbs":
            sbs(inputs[0], inputs[1], out, _labels(str(opt("labels", "Before,After"))),
                str(get("font", "")), str(get("stack", "h")))
        elif op == "export":
            src = inputs[0]
            kind = str(get("kind", "x"))
            size_spec = str(get("size", "") or "")
            fill = str(get("fill", "pad"))
            tmp_fit: Path | None = None
            if fill in ("track", "focus", "box"):
                from .. import compose, track
                first = info(src)
                bx = [box_px(b, first["w"], first["h"], root, str(get("movie", "")))
                      for b in (get("box") or [])]
                if fill == "box" and not bx:
                    raise ClipError("export --fill box needs --box")
                reg = compose.focus_region([], first, root,
                                                 box=bx[0] if bx else None,
                                                 movie=str(get("movie", "")))
                size = size_of(size_spec) if size_spec else SIZES["x-portrait"]
                tmp_fit = out.with_suffix(".fit.mp4")
                track.portrait(src, reg, tmp_fit, size=size)
                src = tmp_fit
            elif kind == "portrait" or size_spec:
                size = size_of(size_spec) if size_spec else SIZES["x-portrait"]
                if kind == "portrait" and fill == "pad":
                    fill = "blur"  # the demo's portrait default
                tmp_fit = out.with_suffix(".fit.mp4")
                fit(src, size, tmp_fit, fill)
                src = tmp_fit
            _, problems = export(src, kind, out, int(get("width", 0)))
            if tmp_fit is not None and tmp_fit.is_file():
                tmp_fit.unlink()
        elif op in ("crop", "zoom", "fit", "wipe", "pip", "mark",
                    "ba", "punch", "callout", "montage"):
            _region_ops(root, op, inputs, out, get, opt, extra_lines, extra_fields)
    except ClipError as exc:
        _drop_stage()
        return _clip_failed(op, exc)

    target = out if out is not None else inputs[0]
    try:
        got = info(target)
    except ClipError as exc:
        _drop_stage()
        return _clip_failed(op, exc)
    if got["w"] <= 0 or got["h"] <= 0:
        # ffprobe invents a 0x0 "video" stream for some non-clips (a
        # text file named .png probes as one), and the probe is the
        # only proof a render is a real clip — a zero-dimension
        # stream is not one, for info or for any rendered output.
        _drop_stage()
        return Found(
            lines=[
                f"clip {op}: {target} has no real video stream: "
                f"ffprobe reports {got['w']}x{got['h']}.",
            ],
            status="FAIL",
            fields={"op": op, "problems": 1, "found": 0},
        )
    if dest is not None:
        # The render probed as a real clip: move it into place,
        # replacing any previous output in one rename.
        os.replace(out, dest)
        target = dest
        # Promo comparisons keep a recipe sidecar named after the
        # output (promo.recipe): it was written beside the staging
        # file, so move it beside the destination too.
        staged_sidecar = out.with_suffix(".comparison.json")
        if staged_sidecar.is_file():
            os.replace(staged_sidecar, dest.with_suffix(".comparison.json"))
    lines = [f"clip {op}", f"{_rel(root, target)} {json.dumps(got)}"]
    lines.extend(extra_lines)
    lines.extend(problems)
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={
            "op": op, "out": _rel(root, target), "w": got["w"], "h": got["h"],
            "sec": got["sec"], "mb": got["mb"], "problems": len(problems), "found": 1,
            **extra_fields,
        },
    )


def clip(ctx) -> tuple[str, dict]:
    found = build_clip(
        _root(ctx),
        str(getattr(ctx.args, "op", "") or ""),
        [Path(p) for p in (getattr(ctx.args, "inputs", None) or [])],
        ctx.args,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
