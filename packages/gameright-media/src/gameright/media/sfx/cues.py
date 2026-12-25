from __future__ import annotations
import json
from pathlib import Path
from ..track import _is_number
from .synth import SR


def _graph_error(node, prefix: str = "") -> str | None:
    """The first plain-words problem in one cue graph, or None.

    The loader validates what render() consumes bare — node kinds,
    arities, and the numeric fields inside the nodes — so a
    hand-authored typo refuses at load, in the same words the sibling
    scale check uses, instead of surfacing at render time as a raw
    Python error ("can't multiply sequence by non-int of type
    'float'", "list index out of range"). render() keeps its own
    guards for direct callers.
    """
    if not isinstance(node, list) or not node:
        return (
            f"{prefix}the node is {node!r}, not a node "
            "(a list starting with a node kind)"
        )
    kind = node[0]
    if kind in ("mix", "cat"):
        for child in node[1:]:
            err = _graph_error(child, f"{prefix}in a {kind} node, ")
            if err:
                return err
        return None
    if kind == "sine":
        if len(node) < 6:
            return (
                f"{prefix}a sine node has {len(node)} field(s), not the "
                "6 a sine node takes ([sine, freq, duration, volume, "
                "decay, power])"
            )
        for label, value in (
            ("freq", node[1]), ("duration", node[2]),
            ("volume", node[3]), ("power", node[5]),
        ):
            if not _is_number(value):
                return (
                    f"{prefix}a sine node's {label} is {value!r}, "
                    "which is not a number"
                )
        if node[2] <= 0:
            return (
                f"{prefix}a sine node's duration is {node[2]!r}, "
                "not a positive number of seconds"
            )
        if not 0 < node[1] <= SR / 2:
            return (
                f"{prefix}a sine node's freq is {node[1]!r}, not a "
                f"frequency in (0, {SR // 2}] Hz: the render rate is "
                f"{SR} Hz, so a tone above half of it (or at no "
                "frequency at all) cannot be in the wav"
            )
        if not isinstance(node[4], (bool, int, float)):
            return (
                f"{prefix}a sine node's decay is {node[4]!r}, "
                "which is not true or false"
            )
        return None
    if kind == "noise":
        if len(node) < 4:
            return (
                f"{prefix}a noise node has {len(node)} field(s), not "
                "the 4 a noise node takes ([noise, duration, volume, "
                "seed])"
            )
        for label, value in (
            ("duration", node[1]), ("volume", node[2]), ("seed", node[3]),
        ):
            if not _is_number(value):
                return (
                    f"{prefix}a noise node's {label} is {value!r}, "
                    "which is not a number"
                )
        if node[1] <= 0:
            return (
                f"{prefix}a noise node's duration is {node[1]!r}, "
                "not a positive number of seconds"
            )
        return None
    return f"{prefix}the node kind is {kind!r}, not one of sine, noise, mix, cat"


def load_cues(spec_path: Path) -> list[dict]:
    """The spec's cue list; raises ValueError in plain words when unusable."""
    try:
        text = spec_path.read_text(encoding="utf-8-sig")
    except OSError:
        raise ValueError(f"no cue spec at {spec_path}") from None
    try:
        spec = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"cue spec {spec_path} is not valid JSON: {exc}") from None
    cues = spec.get("cues") if isinstance(spec, dict) else None
    if not isinstance(cues, list):
        raise ValueError(f"cue spec {spec_path} has no \"cues\" list")
    seen_names: dict[str, int] = {}
    for i, cue in enumerate(cues):
        if not isinstance(cue, dict) or not all(k in cue for k in ("name", "graph", "scale")):
            raise ValueError(f"cue #{i + 1} in {spec_path} lacks a name, graph, or scale")
        name = cue["name"]
        if (
            not isinstance(name, str)
            or not name
            or name in (".", "..")
            or "/" in name
            or "\\" in name
        ):
            raise ValueError(
                f"cue #{i + 1} in {spec_path} has the name {name!r}, which is not "
                "a plain file name: a cue name becomes <name>.wav inside the "
                "output folder, so it cannot be empty or hold path separators"
            )
        if name in seen_names:
            raise ValueError(
                f"cue #{i + 1} in {spec_path} is also named {name!r} "
                f"(cue #{seen_names[name] + 1} uses it first): cue names "
                "become file names, so the later render would silently "
                "overwrite the earlier one"
            )
        seen_names[name] = i
        scale = cue["scale"]
        if isinstance(scale, bool) or not isinstance(scale, (int, float)):
            raise ValueError(
                f"cue #{i + 1} in {spec_path} has a scale of {scale!r}, "
                "which is not a number"
            )
        graph_err = _graph_error(cue["graph"])
        if graph_err:
            raise ValueError(
                f"cue #{i + 1} in {spec_path} has an unusable graph: "
                f"{graph_err}"
            )
    return cues


def split_names(text: str | None) -> list[str]:
    """Comma- or space-separated names, the house style for list options."""
    if not text:
        return []
    return [name for name in text.replace(",", " ").split() if name]


def select_cues(cues: list[dict], only: list[str], prefix: str) -> list[dict]:
    wanted = set(only)
    return [
        cue
        for cue in cues
        if (not wanted or cue["name"] in wanted) and cue["name"].startswith(prefix)
    ]
