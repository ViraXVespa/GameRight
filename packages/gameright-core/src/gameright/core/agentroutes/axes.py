from __future__ import annotations


AXES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("reach", ("local", "hosted", "none")),
    ("code", ("write", "propose", "emit", "none")),
    ("execution", ("full", "host-mediated", "none")),
    ("persistence", ("workspace", "session")),
)


AXIS_NAMES: tuple[str, ...] = tuple(axis for axis, _ in AXES)


PRESETS: dict[str, dict[str, str]] = {
    "local": {"reach": "local", "code": "write",
              "execution": "full", "persistence": "workspace"},
    "cloud": {"reach": "hosted", "code": "propose",
              "execution": "full", "persistence": "workspace"},
    "web": {"reach": "none", "code": "emit",
            "execution": "host-mediated", "persistence": "session"},
}


PRESET_BLURBS: dict[str, str] = {
    "local": "runs in your own environment, edits the checkout itself, "
             "runs the project's tools, and keeps its workspace between "
             "sessions (Grok Build, Claude Code)",
    "cloud": "runs in a hosted workspace with repo access — it branches "
             "and opens pull requests but does not land them itself "
             "(Muse, Grok Bot)",
    "web": "a chat surface with no environment of its own — it emits "
           "artefacts for a human or another agent to apply, and "
           "remembers only the conversation",
}


class RouteError(ValueError):
    """A route declaration or classification the model refuses."""


def vector_text(vector: dict[str, str]) -> str:
    """A vector as one plain-words line, axes in model order."""
    return ", ".join(f"{axis} {vector[axis]}" for axis in AXIS_NAMES)


def validate_vector(raw: dict, where: str) -> dict[str, str]:
    """A capability set checked against the closed vocabularies
    — all four axes, no others, each value in its set — or a
    RouteError naming the problem in plain words."""
    for key in raw:
        if key not in AXIS_NAMES:
            raise RouteError(
                f"{where} carries {key!r}, which is not one of the "
                f"four capabilities ({', '.join(AXIS_NAMES)})"
            )
    missing = [axis for axis in AXIS_NAMES if axis not in raw]
    if missing:
        vocab = "; ".join(
            f"{axis} is one of {', '.join(values)}" for axis, values in AXES
        )
        raise RouteError(
            f"{where} does not declare {', '.join(missing)} — a custom "
            f"route declares all four capabilities: {vocab}"
        )
    vector: dict[str, str] = {}
    for axis, values in AXES:
        value = raw[axis]
        if value not in values:
            raise RouteError(
                f"{where}: {axis} is {value!r}, which is not one of "
                f"its values ({', '.join(values)})"
            )
        vector[axis] = value
    return vector


def classify(
    vector: dict[str, str],
) -> tuple[str | None, list[tuple[str, tuple[str, ...]]]]:
    """(the preset the vector is exactly, or None) and the
    nearest presets: (name, the axes it differs on) — every
    preset at the smallest distance, in preset order."""
    for name, preset in PRESETS.items():
        if preset == vector:
            return name, []
    distances = [
        (name, tuple(a for a in AXIS_NAMES if preset[a] != vector[a]))
        for name, preset in PRESETS.items()
    ]
    nearest = min(len(diff) for _, diff in distances)
    return None, [(n, d) for n, d in distances if len(d) == nearest]


def nearest_text(vector: dict[str, str]) -> str:
    """'nearest preset X (differs on a, b)' for a custom vector."""
    _exact, nearest = classify(vector)
    parts = [
        f"{name.capitalize()} (differs on {', '.join(diff)})"
        for name, diff in nearest
    ]
    noun = "preset" if len(parts) == 1 else "presets"
    return f"nearest {noun} " + " and ".join(parts)
