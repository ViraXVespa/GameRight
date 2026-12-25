from __future__ import annotations
from gameright.core.found import Found, _rel, _root
from .formats import ClipError


def _parse_cues(raw: list[str] | None) -> list[tuple[float, float, str]]:
    cues = []
    for item in raw or []:
        parts = item.split(",", 2)
        if len(parts) != 3:
            raise ClipError(f"cue {item!r} is not START,END,TEXT")
        try:
            start, end = float(parts[0]), float(parts[1])
        except ValueError:
            raise ClipError(f"cue {item!r} has non-numeric START/END") from None
        if not parts[2].strip():
            raise ClipError(f"cue {item!r} has no text: a caption cue captions nothing")
        if end > 0 and end <= start:
            # End 0 is the sanctioned to-the-end sentinel (caption()
            # draws such a cue with no end bound); a positive end at
            # or before the start can never display.
            raise ClipError(
                f"cue {item!r} ends at {end} but starts at {start}: "
                "a cue whose end is not after its start can never display "
                "(end 0 means to the end of the clip)"
            )
        cues.append((start, end, parts[2]))
    return cues


def _labels(text: str) -> tuple[str, str]:
    parts = text.split(",") + ["", ""]
    return parts[0], parts[1]


def _end_card(text: str) -> tuple[str, str] | None:
    if not text:
        return None
    parts = text.split("|") + [""]
    return parts[0], parts[1]


def _clip_failed(op: str, exc: ClipError) -> Found:
    """The clip command's failure shape: the operation named with
    the error's own words, one problem, nothing found — the
    return both failure points in build_clip (the compose
    dispatch and the probe of its output) share."""
    return Found(
        lines=[f"clip {op}: {exc}"],
        status="FAIL",
        fields={"op": op, "problems": 1, "found": 0},
    )
