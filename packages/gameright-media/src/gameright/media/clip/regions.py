from __future__ import annotations
import json
from pathlib import Path
from .formats import ClipError, SIZES
from .cues import _end_card, _labels
from .ops import box_px, crop, fit, zoom
from .probe import info, size_of
from .effects import mark, pip, wipe


def _region_ops(
    root: Path,
    op: str,
    inputs: list[Path],
    out: Path,
    get,
    opt,
    extra_lines: list[str],
    extra_fields: dict,
) -> None:
    """The region ops: crop, zoom, fit, wipe, pip, mark, ba, punch, callout and montage."""
    first = info(inputs[0])
    boxes = [box_px(b, first["w"], first["h"], root, str(get("movie", "")))
             for b in (get("box") or [])]
    size = size_of(str(get("size"))) if get("size") else (0, 0)
    if op in ("crop", "zoom", "mark", "punch", "callout") and not boxes:
        raise ClipError(f"clip {op} needs --box")
    if op == "crop":
        crop(inputs[0], boxes[0], out, size)
    elif op == "zoom":
        to_spec = str(get("to", "") or "")
        box_b = (box_px(to_spec, first["w"], first["h"], root, str(get("movie", "")))
                 if to_spec else boxes[0])
        start = float(opt("start", 0.0))
        end = float(get("end", 0.0))
        if end > 0 and end <= start:
            # max(0.0, end - start) clamped a reversed range
            # to a zero duration, which zoom() reads as "the
            # whole clip" — a different command than asked.
            raise ClipError(
                f"zoom ends at {end} but starts at {start}: "
                "the zoom's end must be after its start "
                "(end 0 means to the end of the clip)"
            )
        zoom(inputs[0], boxes[0], box_b, out, size, start,
             max(0.0, end - start))
    elif op == "fit":
        fill = str(get("fill", "pad"))
        if fill in ("track", "focus", "box"):
            from .. import compose, track
            if fill == "box" and not boxes:
                raise ClipError("fit --fill box needs --box")
            reg = compose.focus_region([], first, root,
                                             box=boxes[0] if boxes else None)
            track.portrait(inputs[0], reg, out,
                                 size=size if size[0] else SIZES["x-portrait"])
        else:
            fit(inputs[0], size if size[0] else SIZES["x"], out, fill)
    elif op == "wipe":
        if str(get("style", "plain")) == "promo":
            from .. import promo
            timings = promo.wipe(
                inputs[0], inputs[1], out,
                _labels(str(opt("labels", "Before,After"))),
                _labels(str(get("subs", ""))),
                max(float(opt("hold", 0.6)), 1.2), float(opt("sweep", 1.6)),
                end=_end_card(str(get("end_card", ""))),
                font=str(get("font", "")))
            notice = timings.pop("notice", None)
            if notice:
                extra_lines.append(notice)
            extra_lines.append("promo: %s" % json.dumps(timings))
        else:
            wipe(inputs[0], inputs[1], out, _labels(str(opt("labels", "Before,After"))),
                 float(opt("hold", 0.6)), float(opt("sweep", 1.6)),
                 not bool(get("once", False)), font=str(get("font", "")))
    elif op == "pip":
        pip(inputs[0], inputs[1], out, str(get("corner", "tr")),
            float(get("scale", 0.33)), float(opt("start", 0.0)),
            float(get("end", 0.0)))
    elif op == "mark":
        mark(inputs[0], boxes, out, not bool(get("no_arrows", False)),
             float(opt("start", 0.0)), float(get("end", 0.0)),
             str(get("color", "#ffd23f")))
    elif op == "ba":
        from .. import compose
        pick = compose.ba(
            inputs[0], inputs[1], out, boxes[0] if boxes else None,
            str(get("layout", "auto")),
            _labels(str(opt("labels", "Before,After"))),
            font=str(get("font", "")),
            style=str(get("style", "plain")),
            subs=_labels(str(get("subs", ""))),
            end=_end_card(str(get("end_card", ""))))
        extra_lines.append("ba pick: %s" % json.dumps(pick))
        extra_fields.update({"layout": pick["layout"], "share": pick["share"],
                             "strength": pick["strength"]})
    elif op == "punch":
        from .. import compose
        # punch's own defaults (compose.punch: start 0.5,
        # dur 0.4, hold 1.2 — the same defaults the spec
        # path uses) differ from the shared flags' wipe
        # defaults, and the sentinel keeps the two apart:
        # "not passed" resolves to punch's defaults, while
        # an explicitly passed value — even the wipe
        # default itself — is honoured exactly. The old
        # code compared against the wipe defaults and
        # substituted punch's, silently overriding an
        # explicit --sweep 1.6 / --hold 0.6 / --start 0
        # (issue #292).
        compose.punch(
            inputs[0], boxes[0], out,
            float(opt("start", 0.5)),
            float(opt("sweep", 0.4)),
            float(opt("hold", 1.2)))
    elif op == "callout":
        from .. import compose
        compose.callout(
            inputs[0], boxes[0], str(get("text", "")), out,
            float(opt("start", 0.0)), float(get("end", 0.0)),
            str(get("color", "#ffd23f")), str(get("font", "")),
            str(get("shape", "box")), bool(get("leader", False)))
    elif op == "montage":
        from .. import compose
        labels = opt("labels", None)
        compose.montage(
            inputs, out,
            labels.split(",") if labels is not None else None,
            float(get("fade", 0.5)),
            _end_card(str(get("end_card", ""))),
            str(get("font", "")),
            root=root, size=size, fill=str(get("fill", "pad")),
            box=boxes[0] if boxes else None, movie=str(get("movie", "")))
