"""Classify one probed shot flag: when it is present, and the shape of its value.

The probe (protocol_probe) decides which ``ShotConfig`` field moves a
flag. This module reads those observations and names the shape —
int with a floor, a path, a constant, a nonempty string — or refuses
when the observations fit none of them.
"""
from __future__ import annotations


class ProtocolGenError(RuntimeError):
    """A probed flag does not match a shape this generator can record."""


_ABSENT = object()


def _sig(value: object) -> tuple:
    if value is _ABSENT:
        return ("absent",)
    return ("val", value)


def _num(value: int | float) -> int | float:
    if isinstance(value, float) and value == int(value):
        return int(value)
    return value


def _affected(pairs: dict) -> list[str]:
    found = []
    for name, samples in pairs.items():
        if len({_sig(value) for _, value in samples}) > 1:
            found.append(name)
    return found


def _presence(field: str, pairs: list) -> tuple[str, dict | None]:
    absent = [item for item, value in pairs if value is _ABSENT]
    present = [item for item, value in pairs if value is not _ABSENT]
    if not absent:
        return "always", None
    if not present:
        raise ProtocolGenError(f"{field} never emits the flag")
    if all(isinstance(item, bool) for item, _ in pairs):
        if all(item is False for item in absent) and all(item is True for item in present):
            return "when", {"source": field, "is": True}
        if all(item is True for item in absent) and all(item is False for item in present):
            return "when", {"source": field, "is": False}
        raise ProtocolGenError(f"{field}: presence does not follow the bool")
    if all(isinstance(item, str) for item, _ in pairs):
        if all(item == "" for item in absent) and all(item != "" for item in present):
            return "when", {"source": field, "nonempty": True}
        raise ProtocolGenError(f"{field}: presence does not follow an empty string")
    if all(isinstance(item, (int, float)) and not isinstance(item, bool) for item, _ in pairs):
        limit = max(absent)
        if all(item <= limit for item in absent) and all(item > limit for item in present):
            return "when", {"source": field, "gt": _num(limit)}
        raise ProtocolGenError(f"{field}: presence has no threshold")
    raise ProtocolGenError(f"{field}: presence is unexplained")


def _tracks(item: object, value: str) -> bool:
    from pathlib import Path

    if isinstance(item, Path):
        return value == str(item) or value == str(Path(item).resolve())
    if isinstance(item, str) and value == str(Path(item).resolve()) and value != item:
        return True
    if isinstance(item, bool):
        return False
    if isinstance(item, (int, float)):
        return True
    return value == item


def _value_shape(flag: str, pairs: list) -> dict:
    present = [(item, value) for item, value in pairs if value is not _ABSENT]
    if not present:
        raise ProtocolGenError(f"{flag}: no emitted value")
    if any(value is None for _, value in present):
        raise ProtocolGenError(f"{flag}: a bare flag also took a value")
    values = [value for _, value in present]
    if all(value == values[0] for value in values):
        if not all(_tracks(item, value) for item, value in present):
            return {"shape": "const", "const": values[0]}
    return _tracked_shape(flag, present)


def _tracked_shape(flag: str, present: list) -> dict:
    from pathlib import Path

    first = present[0][0]
    if isinstance(first, Path):
        if all(value == str(Path(item).resolve()) and value != str(item) for item, value in present):
            return {"shape": "path", "resolved": True}
        if all(value == str(item) for item, value in present):
            return {"shape": "path"}
        raise ProtocolGenError(f"{flag}: path value is unexplained")
    if isinstance(first, str):
        if all(value == str(Path(item).resolve()) and value != item for item, value in present):
            return {"shape": "path", "resolved": True}
        if all(value == item for item, value in present):
            return {"shape": "str"}
        raise ProtocolGenError(f"{flag}: string value is unexplained")
    if isinstance(first, int) and not isinstance(first, bool):
        ins = [item for item, _ in present]
        outs = [int(value) for _, value in present]
        if all(out == (1 if item else 0) for item, out in zip(ins, outs)) and any(item not in (0, 1) for item in ins):
            return {"shape": "int", "map": "nonzero-to-1"}
        if all(out == item for item, out in zip(ins, outs)):
            return {"shape": "int"}
        for clamp in sorted(set(outs)):
            if all(out == max(clamp, item) for item, out in zip(ins, outs)):
                return {"shape": "int", "clamp_min": clamp}
        raise ProtocolGenError(f"{flag}: int value is unexplained")
    if isinstance(first, float):
        if all(value == ("%g" % item) for item, value in present) and any(value != str(item) for item, value in present):
            return {"shape": "float", "format": "%g"}
        if all(value == str(item) for item, value in present):
            return {"shape": "float"}
        raise ProtocolGenError(f"{flag}: float value is unexplained")
    raise ProtocolGenError(f"{flag}: value is unexplained")
