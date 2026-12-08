"""Small parsing helpers for the shot group: registry arguments
arrive as text, and these turn that text into values with
plain-words errors instead of exceptions."""
from __future__ import annotations

def _float(text: object, default: float) -> tuple[float, str]:
    """Parse a float arg; (value, "") or (default, plain-words error)."""
    if text in (None, ""):
        return default, ""
    try:
        return float(str(text)), ""
    except ValueError:
        return default, f"{text!r} is not a number"


def _int(text: object, default: int) -> tuple[int, str]:
    """Parse a whole number; (value, "") or (default, plain-words error).

    Accepts what int() itself accepts — whole floats truncate,
    numeric strings ("720") parse — except a bool, which is never
    a whole number for these purposes. None and "" mean "absent"
    and yield the default, like _float.
    """
    if text in (None, ""):
        return default, ""
    if isinstance(text, bool):
        return default, f"{text!r} is not a whole number"
    try:
        return int(text), ""
    except (TypeError, ValueError):
        return default, f"{text!r} is not a whole number"


def _box(text: object) -> tuple[tuple[int, int, int, int] | None, str]:
    """Parse "X,Y,W,H"; (box, "") or (None, plain-words error)."""
    try:
        parts = [int(v) for v in str(text).replace(" ", "").split(",")]
    except ValueError:
        parts = []
    if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
        return None, f"{text!r} is not a box: want X,Y,W,H with W,H > 0 (example 40,20,200,48)"
    return (parts[0], parts[1], parts[2], parts[3]), ""


def _masks(text: object) -> tuple[list[tuple[int, int, int, int]], str]:
    """Parse "X,Y,W,H;X,Y,W,H" ignore rectangles (1920x1080 reference px)."""
    if not text:
        return [], ""
    out = []
    for piece in str(text).split(";"):
        box, err = _box(piece)
        if err:
            return [], f"bad --mask: {err}"
        out.append(box)  # type: ignore[arg-type]
    return out, ""


def _floats(text: str, n: int, what: str) -> tuple[list[float], str]:
    try:
        values = [float(v) for v in str(text).replace("x", ",").split(",")]
    except ValueError:
        values = []
    if len(values) != n:
        return [], f"{what} needs {n} comma numbers, got {text!r}"
    return values, ""
