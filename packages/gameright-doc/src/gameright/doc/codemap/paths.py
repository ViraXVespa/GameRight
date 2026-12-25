from __future__ import annotations
import re
from .format import FILE_SUFFIXES, Row, TICK_RE, _resolve_ticks, matches, posix, row_paths, tick_wrap


def _parent(path: str) -> str:
    p = posix(path)
    if p.endswith("/"):
        return p.rstrip("/")
    if "/" not in p:
        return ""
    return p.rsplit("/", 1)[0]


def _iter_ticks(live: str) -> list[tuple[re.Match, str, str]]:
    """(match, token, resolved path) for each tick, left to right."""
    return [
        (m, token, resolved)
        for m, token, resolved, _inherited in _resolve_ticks(live)
    ]


def format_row(system: str, live: str) -> str:
    return f"| {system} | {live} |"


def add_path(live: str, path: str) -> tuple[str, str, str]:
    """Return (new_live, as_token, action) where action is added|skip.

    A path whose folder the row already lists is inserted after that
    folder's last tick as a bare basename (`` + `` after a lone tick,
    ``, `` after a run); any other path is appended as a full-path
    tick after ``; ``.
    """
    needle = posix(path)
    if not needle:
        return live, "", "skip"
    if matches(needle, row_paths(live)):
        return live, needle, "skip"
    base = needle.rsplit("/", 1)[-1]
    parent = _parent(needle)
    ticks = _iter_ticks(live)
    last_same: re.Match | None = None
    same_count = 0
    for m, _token, resolved in ticks:
        if parent and _parent(resolved) == parent:
            last_same = m
            same_count += 1
    if last_same is not None and parent:
        sep = " + " if same_count == 1 else ", "
        token = base
        insert = f"{sep}{tick_wrap(token)}"
        new_live = live[: last_same.end()] + insert + live[last_same.end() :]
        return new_live, token, "added"
    token = needle
    sep = "; " if live.strip() else ""
    new_live = live.rstrip() + f"{sep}{tick_wrap(token)}"
    return new_live, token, "added"


def _drop_tick(live: str, m: re.Match) -> str:
    pre = live[: m.start()]
    post = live[m.end() :]
    if pre.endswith(" + ") and post.startswith(", "):
        nxt = TICK_RE.match(post[2:])
        if nxt and "/" not in nxt.group(1).strip():
            return pre + post[2:]
        return pre[: -len(" + ")] + post
    for sep in (", ", " + ", "; "):
        if pre.endswith(sep):
            return pre[: -len(sep)] + post
    for sep in (" + ", ", ", "; "):
        if post.startswith(sep):
            return pre + post[len(sep) :]
    return pre + post


def remove_path(live: str, path: str) -> tuple[str, str, str]:
    """Return (new_live, resolved, action) where action is removed|skip."""
    needle = posix(path)
    ticks = _iter_ticks(live)
    for m, _token, resolved in ticks:
        if matches(needle, [_token, resolved]):
            return _drop_tick(live, m), resolved, "removed"
    return live, needle, "skip"


def _rename_token(old_token: str, old_resolved: str, new_path: str) -> str:
    new_p = posix(new_path)
    new_base = new_p.rsplit("/", 1)[-1]
    new_dir = _parent(new_p)
    old_dir = _parent(old_resolved)
    if new_dir and new_dir != old_dir:
        return new_p
    if "/" in old_token:
        return new_p if "/" in new_p else (
            f"{old_dir}/{new_base}" if old_dir else new_base
        )
    return new_base


def rename_path(live: str, old: str, new: str) -> tuple[str, str, str, str]:
    """Return (new_live, old_resolved, new_token, action). The renamed
    tick keeps its spelling shape: a bare basename stays bare (in the
    same folder), a full path stays a full path."""
    needle = posix(old)
    new_p = posix(new)
    ticks = _iter_ticks(live)
    for m, token, resolved in ticks:
        if matches(needle, [token, resolved]):
            new_token = _rename_token(token, resolved, new_p)
            new_live = live[: m.start()] + tick_wrap(new_token) + live[m.end() :]
            return new_live, resolved, new_token, "renamed"
    return live, needle, new_p, "skip"


def _folder_ticks(rows: list[Row]) -> list[str]:
    """The rows' folder ticks, posix, in row order: the prefixes a
    path is covered by when it lives under a listed folder."""
    out: list[str] = []
    for row in rows:
        for item in row.listed:
            p = posix(item)
            if p.endswith("/"):
                out.append(p)
    return out


def _is_mapped(n: str, listed: set[str], folders: list[str]) -> bool:
    """Coverage against a prebuilt path set and folder list: the
    check path builds both once and asks per script (#312)."""
    return n in listed or any(n.startswith(p) for p in folders)


def file_is_mapped(rel: str, rows: list[Row]) -> bool:
    """Covered by any row: listed by its exact resolved path — the
    same resolution the MISSING and DUPLICATE halves use
    (listed_file_paths) — or under a folder tick.

    Coverage is exact on purpose (issue #147). matches()' spelling
    tolerance (basename, bare stem) is for row/patch lookups, where
    an agent naming a file loosely should find its row; letting it
    decide coverage instead made one listed ``__init__.py`` "map"
    every package's ``__init__.py`` — and a listed ``store.py`` a
    live ``store.gd`` — so a dropped listing on a package tree
    passed check silently."""
    return _is_mapped(
        posix(rel), set(listed_file_paths(rows)), _folder_ticks(rows)
    )


def listed_file_paths(rows: list[Row]) -> list[str]:
    """Resolved file paths the rows list: full ticks and bare ticks
    that inherit a folder, with a known file suffix, deduped in row
    order. (A bare tick before any full path names nothing checkable.)"""
    seen: set[str] = set()
    out: list[str] = []
    for row in rows:
        for _m, token, resolved, inherited in _resolve_ticks(
            row.live, folder_ticks=False
        ):
            if "/" not in token and not inherited:
                continue
            if not any(resolved.endswith(suf) for suf in FILE_SUFFIXES):
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            out.append(resolved)
    return out


def _row_ticks(rows: list[Row]) -> list[tuple[str, set[str], list[str]]]:
    """Each row's tick data, parsed once: (system, its listed file
    paths as a set, its folder ticks). row_owners re-parsed every
    row's ticks for every path it was asked about, and the check
    path asks per script — so the parse happens once here and is
    shared by every answer (#312)."""
    out: list[tuple[str, set[str], list[str]]] = []
    for row in rows:
        dirs = [
            posix(raw.strip())
            for raw in TICK_RE.findall(row.live)
            if posix(raw.strip()).endswith("/")
        ]
        out.append((row.system, set(listed_file_paths([row])), dirs))
    return out


def _owners_of(
    data: list[tuple[str, set[str], list[str]]], n: str
) -> list[str]:
    return [
        system
        for system, paths, dirs in data
        if n in paths or any(n.startswith(d) for d in dirs)
    ]


def row_owners(rel: str, rows: list[Row]) -> list[str]:
    """Systems whose row lists rel: a file tick (full, or bare
    inheriting the last folder) or a folder tick above it."""
    return _owners_of(_row_ticks(rows), posix(rel))


def duplicate_rows(scripts: list[str], rows: list[Row]) -> dict[str, list[str]]:
    """Scripts listed in more than one row (a file lives in exactly
    one row). Mention another row's file without backticks."""
    data = _row_ticks(rows)
    dup: dict[str, list[str]] = {}
    for rel in scripts:
        owners = _owners_of(data, posix(rel))
        if len(owners) > 1:
            dup[posix(rel)] = owners
    return dup
