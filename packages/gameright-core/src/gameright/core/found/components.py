from __future__ import annotations
from pathlib import Path
from typing import NamedTuple
from ..doclayout import tree_path
from .filetypes import _duplicate_section_names
from .routesdata import _routes_data


class FileComponent(NamedTuple):
    """One declared component for file-cap's component tier
    (issue #748): a named subsystem — a package or directory
    set — whose files' total size the size checks judge as a
    whole. ``patterns`` are fnmatch patterns over tree-relative
    paths; a cap-checked file whose path matches any of them
    counts toward the component's total. Components are
    independent totals: a file may stand in several, and each
    is judged against its own banked total."""

    name: str
    patterns: tuple[str, ...]


_COMPONENT_KEYS = ("paths",)


def file_components(root: Path) -> tuple[list[FileComponent], str]:
    """(components, problem) for a tree's declared file-cap
    components.

    A project declares the subsystems whose growth it wants
    judged as a whole with a top-level ``file_components``
    section in design/routes.yaml, beside ``file_types``:

        file_components:
          prove:
            paths: [packages/gameright-prove/*]

    Each component names the cap-checked files that are its
    subsystem, as fnmatch patterns over tree-relative paths
    (the docs-size tiers' matching, over the cap checks' own
    file set). A component carries no limit of its own: its
    budget is the total banked in the size baseline, under
    the baseline's own raise discipline (issue #748) — there
    is no absolute cap to declare, by design. Undeclared —
    no routes file, or no file_components key in it — the
    component tier simply does not engage, and the cap check
    behaves exactly as it did before the tier existed.

    A routes.yaml that is present but unreadable, or a
    file_components value that is malformed (a component that
    is not a mapping, unknown keys, a missing or empty or
    non-list paths, a duplicate component name), comes back
    as a problem in plain words, on the file_types rule: the
    declaration is an input the cap verdicts stand on, so a
    broken one is reported, never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "file_components" not in data:
        return [], ""
    try:
        text = (tree_path(root, 'design') / "routes.yaml").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return [], "design/routes.yaml cannot be read for its file_components"
    dupes = _duplicate_section_names(text, "file_components")
    if dupes:
        return [], (
            "design/routes.yaml file_components declares the "
            "component "
            + ", ".join(repr(name) for name in dupes)
            + " more than once; each component may be declared "
            "once (the later declaration would silently replace "
            "the first)"
        )
    raw = data["file_components"]
    if not isinstance(raw, dict) or not raw:
        return [], (
            "design/routes.yaml file_components must be a mapping "
            "of component name to its path patterns, e.g. "
            "file_components: {prove: {paths: "
            "[packages/gameright-prove/*]}} written in block style"
        )
    components: list[FileComponent] = []
    for name, spec in raw.items():
        if not isinstance(name, str) or not name.strip():
            return [], (
                "design/routes.yaml file_components declares a "
                f"component named {name!r} — write each "
                "component's name as a plain word (e.g. prove, "
                "core, docs)"
            )
        name = name.strip()
        if not isinstance(spec, dict):
            return [], (
                f"design/routes.yaml file_components component "
                f"{name!r} must be a mapping with paths, got {spec!r}"
            )
        unknown = [key for key in spec if key not in _COMPONENT_KEYS]
        if unknown:
            return [], (
                f"design/routes.yaml file_components component "
                f"{name!r} names unknown key(s): "
                f"{', '.join(unknown)} — a component declares "
                "only paths (its budget is the total banked in "
                "the size baseline, not a number declared here)"
            )
        paths_raw = spec.get("paths")
        if not isinstance(paths_raw, list) or not paths_raw:
            return [], (
                f"design/routes.yaml file_components component "
                f"{name!r} must declare paths as a list of one or "
                "more path patterns naming its files, e.g. "
                "paths: [packages/gameright-prove/*]; a component "
                "that names no paths totals no files"
            )
        patterns: list[str] = []
        for entry in paths_raw:
            if not isinstance(entry, str) or not entry.strip():
                return [], (
                    f"design/routes.yaml file_components component "
                    f"{name!r} path pattern {entry!r} is not a "
                    "pattern — write fnmatch patterns over "
                    "tree-relative paths, e.g. "
                    "paths: [packages/gameright-prove/*]"
                )
            pattern = entry.strip()
            if pattern not in patterns:
                patterns.append(pattern)
        components.append(FileComponent(name, tuple(patterns)))
    return components, ""
