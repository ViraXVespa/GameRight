from __future__ import annotations
from .errors import _STEP_REQUIRED_KEYS, _join_error, _number_field_error, _step_caption_error, _step_number_error, _step_text_error, _text_field_error, _trim_error
from .effects import _fade_spent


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
