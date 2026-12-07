"""Shared lookup helpers: the ``Found`` result type and tree walking.

These began life inside ``wdbtools.look`` and were imported by every
other toolset module — the de-facto shared library. Step 4.0 of the
reorganization moves them here, into core, so no toolset ever imports
a sibling toolset for them: ``Found`` (the result every lookup-style
builder returns), the root/relative-path/walk helpers, the ``git``
runner, and the routes.yaml subset parser (consumers on both the
generic and the Godot side of the toolsets). The ``gameright look``
builders themselves stay with the look toolset; only the shared
machinery moved.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

# Directories no lookup ever descends into: VCS internals, generated or
# cached output, and run logs. The demo skipped its archives the same way.
PRUNE_DIRS = {
    ".git",
    ".godot",
    "__pycache__",
    "_cache",
    "_logs",
    "_out",
    ".archive_worktrees",
    "archives",
    "node_modules",
}

MAX_LINE_CHARS = 200


@dataclass
class Found:
    """One lookup's printable lines plus its result fields."""

    lines: list[str] = field(default_factory=list)
    status: str = "INFO"
    fields: dict = field(default_factory=dict)


def _clip(text: str, limit: int = MAX_LINE_CHARS) -> str:
    text = text.rstrip()
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def _root(ctx) -> Path:
    arg = getattr(ctx.args, "root", None)
    if arg:
        return Path(str(arg)).expanduser()
    # Default: the checkout holding this code — walk up from this file
    # to the nearest ancestor carrying a .git entry, instead of
    # counting parents (the count changed when these helpers moved out
    # of src/wdbtools; core's other modules walk up to a marker the
    # same way).
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return here.parents[2]


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _walk(root: Path):
    """(dirpath, filenames) under root, pruned and deterministically sorted."""
    import os

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in PRUNE_DIRS)
        yield Path(dirpath), sorted(filenames)


def _missing_root(root: Path, what: str) -> Found:
    return Found(
        lines=[
            f"Root not found: {root} is not a directory.",
            f"Nothing was searched for {what}. Pass --root with the tree to look in.",
        ],
        status="INFO",
        fields={"root": str(root), "found": 0},
    )


def _git(root: Path, *argv: str) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *argv],
            capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return 1, ""
    return proc.returncode, proc.stdout


# --------------------------------------------------------------------------
# routes.yaml — the subset parser the route cards need
# --------------------------------------------------------------------------


def _yaml_scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def parse_routes(text: str) -> dict:
    """Parse the routes.yaml subset the cards need: nested string maps.

    routes.yaml is written in a regular block style (two-space indents,
    scalar values, ``{}`` / ``[]`` for empties, no anchors), so a small
    indentation parser covers it without a YAML dependency. Inline maps
    like ``{a: 1}`` are kept as their literal text — the cards never
    need their insides.
    """
    root_node: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root_node)]
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if stripped.startswith("- "):
            continue  # block lists: not part of any card
        key, sep, value = stripped.partition(":")
        if not sep:
            continue
        key = _yaml_scalar(key)
        value = value.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if value in ("", "|", ">"):
            child: dict = {}
            parent[key] = child
            stack.append((indent, child))
        elif value == "{}":
            parent[key] = {}
        else:
            parent[key] = _yaml_scalar(value)
    return root_node
