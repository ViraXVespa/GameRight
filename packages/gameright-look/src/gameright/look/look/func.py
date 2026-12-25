from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _git,
    _missing_root,
    _rel,
    _root,
    _routes_data,
    _walk,
    code_roots,
    git_stand_down,
    read_routes,
    routes_jobs,
)
from .xref import XREF_MAX_FILES
from .emit import _emit


FUNC_PREVIEW_LINES = 20


_GD_DECL = re.compile(
    r"^(?P<indent>\t*)(?:static\s+)?(?:func|const|var|signal|enum|class_name)\s+"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
)


_PY_DEF = re.compile(r"^(?P<indent>[ \t]*)(?:async\s+)?(?:def|class)\s+(?P<name>\w+)\s*[(:]")


def _trim_tail(lines: list[str], start: int, end: int, indent: str) -> int:
    """Drop trailing blanks and comments at or left of the declaration's indent."""
    while end > start + 1:
        line = lines[end - 1]
        if not line.strip():
            end -= 1
            continue
        stripped = line.lstrip("\t ")
        if stripped.startswith("#") and len(line) - len(stripped) <= len(indent):
            end -= 1
            continue
        break
    return end


def decl_span(lines: list[str], name: str, python: bool) -> tuple[int, int] | None:
    """[start, end) of the first declaration of ``name``, or None.

    A declaration runs until the next declaration at the same indent; a
    column-0 GDScript func also ends at column-0 code (an @export line,
    a signal, module-level statements in Python).
    """
    pattern = _PY_DEF if python else _GD_DECL
    for i, line in enumerate(lines):
        match = pattern.match(line)
        if not match or match.group("name") != name:
            continue
        indent = match.group("indent")
        end = len(lines)
        quote = ""
        for j in range(i + 1, len(lines)):
            other = lines[j]
            if quote:
                if quote in other:
                    quote = ""
                continue  # inside a Python docstring: not code, not a decl
            for mark in ('"""', "'''"):
                if other.count(mark) % 2:
                    quote = mark if not quote else ""
                    break
            if quote:
                continue
            nxt = pattern.match(other)
            if nxt and nxt.group("indent") == indent:
                end = j
                break
            if (
                not indent
                and other.strip()
                and not other[0].isspace()
                and not other.startswith("#")
            ):
                # Column-0 code (or a decorator of the next declaration)
                # ends a column-0 func/def; it is never this one's body.
                end = j
                break
        return i, _trim_tail(lines, i, end, indent)
    return None


def _decl_files(root: Path) -> list[Path]:
    files = []
    for dirpath, names in _walk(root):
        for name in names:
            if name.endswith((".gd", ".py")):
                files.append(dirpath / name)
    return files


def func_lookup(root: Path, name: str, *, path: str | None = None, full: bool = False) -> Found:
    """Show one declaration: the named file's, or the unique one in the tree."""
    if not root.is_dir():
        return _missing_root(root, f'"{name}"')
    candidates: list[Path] = []
    if path:
        target = root / path
        if not target.is_file():
            return Found(
                lines=[
                    f"No such file: {path} (under {root}).",
                    "Give a repo-relative .gd or .py path, or omit --path to search the tree.",
                ],
                status="FAIL",
                fields={"name": name, "found": 0},
            )
        candidates = [target]
    else:
        candidates = _decl_files(root)

    found_in: list[tuple[Path, int, int, list[str]]] = []
    for candidate in candidates:
        try:
            lines = candidate.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        span = decl_span(lines, name, candidate.suffix == ".py")
        if span is not None:
            found_in.append((candidate, span[0], span[1], lines))
            if path:
                break

    if not found_in:
        return Found(
            lines=[
                f'No declaration named "{name}" found'
                + (f" in {path}." if path else f" under {root}."),
                "Names are matched exactly, as func/const/var/signal/enum/class_name "
                "in .gd files and def/class in .py files.",
                "Try `gameright look scripts` for the function inventory, or check the spelling.",
            ],
            status="FAIL",
            fields={"name": name, "found": 0},
        )
    if len(found_in) > 1:
        lines = [f'"{name}" is declared in {len(found_in)} files; pick one with --path:']
        for candidate, start, _end, _lines in found_in[:XREF_MAX_FILES]:
            lines.append(f"  {_rel(root, candidate)} L{start + 1}")
        return Found(lines=lines, fields={"name": name, "found": len(found_in)})

    candidate, start, end, all_lines = found_in[0]
    body = all_lines[start:end]
    shown = body if full else body[:FUNC_PREVIEW_LINES]
    lines = [
        f"# {name} — {_rel(root, candidate)} L{start + 1}-{end} ({end - start} line(s))",
    ]
    lines.extend(shown)
    if len(shown) < len(body):
        lines.append(f"... {len(body) - len(shown)} more line(s); --full prints the whole declaration")
    return Found(
        lines=lines,
        status="PASS",
        fields={"name": name, "found": 1, "path": _rel(root, candidate)},
    )


def func(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        func_lookup(
            _root(ctx),
            str(getattr(ctx.args, "name", "") or ""),
            path=getattr(ctx.args, "path", None),
            full=bool(getattr(ctx.args, "full", False)),
        ),
    )
