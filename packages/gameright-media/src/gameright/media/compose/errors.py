from __future__ import annotations
from .. import promo, track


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
