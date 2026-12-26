from __future__ import annotations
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


class RootRefusal(Exception):
    """No --root was given and no project tree could be found from the
    working directory: a plain-words refusal, raised before anything
    is read or written.

    The CLI and MCP dispatch catch it and turn it into a FAIL result.
    It exists because the alternative — inventing a root — is worse:
    the old default walked up from the code's own file and fell back
    to a counted parent, which for a pip-installed package is the
    venv's site-packages, so commands read (and ``init`` even wrote)
    a phantom tree there, and one check PASSed over it (issue #137,
    found by the #131 verification). generate.repo_root got the same
    treatment in the round-19 audit (F6); this is that fix applied
    to the shared resolver."""


def _tree_root_from(start: Path) -> Path | None:
    """The nearest ancestor of ``start`` (itself included) carrying a
    project marker, or None when no ancestor does.

    The markers are what makes a directory a project tree for these
    tools — the sets the house's resolvers already walked for, now
    walked from the working directory instead of from the code: a
    ``.git`` entry (the tree is a checkout), a ``design/`` folder
    (the design system's home — roadmap, code-map, routes and
    tunables all live under it), a ``project.godot`` file (a Godot
    project, with or without git), or the changelog layout
    (``CHANGELOG.md`` beside a ``changelog/`` folder — the marker
    pair changelog's own resolver used).

    The F6 pattern (generate.repo_root): a marker walk with NO
    fallback. No markers found means no tree — the caller refuses
    plainly rather than inventing a root."""
    for parent in (start, *start.parents):
        if (
            (parent / ".git").exists()
            or (parent / "design").is_dir()
            or (parent / "documentation" / "design").is_dir()
            or (parent / "project.godot").is_file()
            or (
                (parent / "CHANGELOG.md").is_file()
                and (parent / "changelog").is_dir()
            )
        ):
            return parent
    return None


def _tree_root_or_refuse(start: Path) -> Path:
    """_tree_root_from, refusing plainly when there is no tree."""
    root = _tree_root_from(start)
    if root is None:
        raise RootRefusal(
            "No project root found: no --root was given, and no "
            f"ancestor of the working directory ({start}) carries a "
            "project marker (a .git entry, a design/ folder, a "
            "project.godot file, or a CHANGELOG.md beside a "
            "changelog/ folder). Run the command from inside your "
            "project tree, or pass --root with the tree's path. "
            "Nothing was read or written."
        )
    return root


def _root(ctx) -> Path:
    arg = getattr(ctx.args, "root", None)
    if arg:
        # Resolved to an absolute path: consumers hand the root to
        # subprocesses as both cwd and a path argument (the Godot
        # gates' --path), or join it onto paths derived from it
        # (ship notes' site) — an unresolved relative root is applied
        # twice by the first shape and doubled by the second, so a
        # relative --root must behave identically to the same root
        # given absolutely, everywhere.
        return Path(str(arg)).expanduser().resolve()
    # Default: the project tree the working directory stands in,
    # found by the marker walk. The walk used to start from this
    # file instead — the checkout holding the code — and fall back
    # to a counted parent when no .git ancestor existed; for a
    # pip-installed package that invented the venv's site-packages
    # as the root (issue #137). Where the code lives no longer
    # matters; where the caller stands does.
    return _tree_root_or_refuse(Path.cwd().resolve())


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


def _fail(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="FAIL", fields=fields)


def _pass(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="PASS", fields=fields)


def _action_result(ctx, build, names, aliases=None) -> tuple[str, dict]:
    """The registry-adapter shape the action handlers share: pull
    the named options off the parsed args, run the builder on the
    caller's root, mirror its lines to the output, and answer its
    status with the action name ahead of its fields. ``aliases``
    maps an option name to the differently named arg it is read
    from (roadmap's ``group`` option is the CLI's --subgroup)."""
    args = ctx.args
    opts = {name: getattr(args, name, None) for name in names}
    for opt, arg in (aliases or {}).items():
        opts[opt] = getattr(args, arg, None)
    action = str(getattr(args, "action", "") or "")
    found = build(_root(ctx), action, opts)
    ctx.out.extend(found.lines)
    return found.status, {"action": action, **found.fields}
