"""The animatic's cue sheet: parsing and anchor validation.

Extracted from gameright.media.animatic_plan along the seam the
file cap marks: the plan loads the inputs and lays out the
timeline; this module takes the loaded cue sheet and the laid-out
panels and returns the cue list the render consumes. A cue anchors
one of three ways: to a panel (``panel``, plus an optional
``offset``), to a film time (``at``, plus an optional ``offset``),
or across a span of panels (``span: [first, last]``) — the music
window, a track laid under the named span at its gain, faded at
both ends, silent outside it (issue #394). Every refusal is a
ClipError in plain words, raised before anything renders: a cue
with no file, a cue anchored two ways or none, an unknown panel
(at an anchor or in a span), a span that is not exactly two panels
or that runs backwards, an anchor beyond the film's end, a
negative gain or fade.
"""
from __future__ import annotations

from pathlib import Path

from .clip import ClipError
from .track import _is_number


def _span_anchor(cue: dict, panels_by_id: dict, order: list) -> tuple[dict, float, float]:
    """A span cue's window: from the first named panel's start to
    the last named panel's end, both read off the laid-out
    timeline — the assembler computes the span, the sheet only
    names its panels."""
    if "offset" in cue:
        raise ClipError(f"cue {cue.get('file')!r} names a span and an offset: "
                        "a span is placed by its panels, not shifted. "
                        "Nothing was written.")
    span = cue["span"]
    if not isinstance(span, list) or len(span) != 2:
        raise ClipError(f"cue {cue.get('file')!r} has span {span!r}: a span is "
                        "exactly two panel ids, [start panel, end panel]. "
                        "Nothing was written.")
    first, last = str(span[0]), str(span[1])
    for pid in (first, last):
        if pid not in panels_by_id:
            raise ClipError(f"cue {cue.get('file')!r} names span panel {pid}, "
                            "which the manifest does not name. "
                            "Nothing was written.")
    if order.index(first) > order.index(last):
        raise ClipError(f"cue {cue.get('file')!r} has span [{first}, {last}], "
                        f"which runs backwards: panel {last} comes before "
                        f"panel {first} in the film. Nothing was written.")
    return ({"span": [first, last]}, panels_by_id[first]["start"],
            panels_by_id[last]["end"])


def _cue_anchor(cue: dict, panels_by_id: dict, order: list,
                total: float) -> tuple[dict, float, float | None]:
    """Validate one cue's anchor; return (the anchor as recorded,
    the film time it starts, and — for a span cue only — the film
    time its window ends)."""
    kinds = [k for k in ("panel", "at", "span") if k in cue]
    if len(kinds) != 1:
        raise ClipError(f"cue {cue.get('file')!r} must anchor by exactly one of "
                        "\"panel\", \"at\" or \"span\". Nothing was written.")
    if kinds == ["span"]:
        return _span_anchor(cue, panels_by_id, order)
    offset = cue.get("offset", 0)
    if not _is_number(offset) or offset < 0:
        raise ClipError(f"cue {cue.get('file')!r} has offset {offset!r}: an offset "
                        "is a non-negative number of seconds. Nothing was written.")
    if kinds == ["panel"]:
        pid = str(cue["panel"])
        if pid not in panels_by_id:
            raise ClipError(f"cue {cue.get('file')!r} is anchored to panel {pid}, "
                            "which the manifest does not name. Nothing was written.")
        anchor, start = {"panel": pid, "offset": offset}, panels_by_id[pid]["start"] + offset
    else:
        if not _is_number(cue["at"]) or cue["at"] < 0:
            raise ClipError(f"cue {cue.get('file')!r} has \"at\" {cue['at']!r}: a "
                            "film time is a non-negative number. Nothing was written.")
        anchor, start = {"at": cue["at"], "offset": offset}, cue["at"] + offset
    if start >= total:
        raise ClipError(f"cue {cue.get('file')!r} starts at {start:.2f}s, beyond "
                        f"the film's {total:.2f}s. Nothing was written.")
    return anchor, start, None


def parse_cues(sheet, base: Path, panels: list, total: float) -> list[dict]:
    """Validate the loaded cue sheet against the laid-out panels.
    ``base`` is the folder cue file paths resolve against (the cue
    sheet's own). Returns the cue list in sheet order."""
    if isinstance(sheet, dict):
        sheet = sheet.get("cues")
    if not isinstance(sheet, list):
        raise ClipError("the cue sheet is not a list of cues (or an object "
                        "holding one under \"cues\"). Nothing was written.")
    by_id = {p["id"]: p for p in panels}
    order = [p["id"] for p in panels]
    cues = []
    for cue in sheet:
        if not isinstance(cue, dict) or not isinstance(cue.get("file"), str) \
                or not cue["file"]:
            raise ClipError(f"cue {cue!r} names no audio file. Nothing was written.")
        anchor, start, span_end = _cue_anchor(cue, by_id, order, total)
        for key, fallback in (("gain", 1), ("fade_in", 0), ("fade_out", 0)):
            value = cue.get(key, fallback)
            if not _is_number(value) or value < 0:
                raise ClipError(f"cue {cue['file']!r} has {key} {value!r}: a "
                                "non-negative number is required. "
                                "Nothing was written.")
        ref = Path(cue["file"]).expanduser()
        cues.append({
            "name": cue.get("name") or ref.stem,
            "file": ref if ref.is_absolute() else base / ref,
            "anchor": anchor, "start": start, "span_end": span_end,
            "gain": float(cue.get("gain", 1)),
            "fade_in": float(cue.get("fade_in", 0)),
            "fade_out": float(cue.get("fade_out", 0)),
        })
    return cues
