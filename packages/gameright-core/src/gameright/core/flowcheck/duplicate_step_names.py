from __future__ import annotations
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from .doc_1 import ARTEFACTS


def _duplicate_step_names(text: str) -> list[str]:
    """Step names declared twice under ``steps:``, or [].

    parse_routes builds a mapping, so a repeated step name
    silently overwrites its first declaration — the one shape
    the parser cannot report (found._duplicate_file_type_names
    is the same scan for routes' file_types). The step names
    are the keys at the section's shallowest indent."""
    names: list[str] = []
    in_section = False
    section_indent = 0
    step_indent: int | None = None
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if stripped == "-" or stripped.startswith("- "):
            continue
        key, sep, _value = stripped.partition(":")
        if not sep:
            continue
        if not in_section:
            if indent == 0 and _yaml_scalar(key) == "steps":
                in_section = True
                section_indent = indent
            continue
        if indent <= section_indent:
            break
        if step_indent is None:
            step_indent = indent
        if indent == step_indent:
            names.append(_yaml_scalar(key))
    seen: set[str] = set()
    dupes: list[str] = []
    for name in names:
        if name in seen and name not in dupes:
            dupes.append(name)
        seen.add(name)
    return dupes


def _artefact_list(
    name: str, key: str, spec: dict, problems: list[str]
) -> tuple[str, ...]:
    """One step's needs/produces list, validated against the
    closed artefact vocabulary; problems appended in words."""
    if key not in spec:
        return ()
    raw = spec[key]
    if not isinstance(raw, list) or not all(
        isinstance(item, str) and item.strip() for item in raw
    ):
        problems.append(
            f"step {name!r} sets {key} to {raw!r} — write a list "
            f"of artefact names (any of: {', '.join(ARTEFACTS)}), "
            f"e.g. {key}: [task]"
        )
        return ()
    items: list[str] = []
    for item in raw:
        word = item.strip()
        if word not in ARTEFACTS:
            problems.append(
                f"step {name!r} names artefact {word!r} in its "
                f"{key}, which is not one of the artefacts "
                f"({', '.join(ARTEFACTS)})"
            )
        elif word in items:
            problems.append(
                f"step {name!r} names artefact {word!r} twice "
                f"in its {key} — name each artefact once"
            )
        else:
            items.append(word)
    return tuple(items)
