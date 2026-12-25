"""``gameright doc code-map``: the design/code-map.md table — check, row, patch, sweep.

The demo's ``docs.py code-map`` family (``tools/lib/docs/code_map.py`` +
``code_map_lib.py``), rebuilt on the registry. The phase-0 audit filed
code-map as a game-repo data format; Vira's ruling (2026-12-07) puts it
— and its docs load-graph tooling — in the tools system, so it lives
here beside the rest of the doc group.

The format, exactly as the demo defines it (do not invent a new one):

- A target tree carries ``design/code-map.md``: one markdown table,
  ``| System | Live files |``, one row per system. The Live files cell
  holds backtick-ticked paths mixed with prose notes.
- A bare basename tick (`` `bar.gd` ``) inherits the folder of the last
  full-path tick before it — that is how a facade's cluster helpers are
  listed. A tick ending in ``/`` is a folder: every file under it is
  covered by the row. Coverage is by exact resolved path — the same
  resolution the MISSING and DUPLICATE halves use — never by the
  basename/stem tolerance ``matches()`` gives row/patch lookups: on a
  package tree basenames repeat by design, and loose coverage made a
  dropped ``__init__.py`` or ``cli.py`` listing invisible to check
  (issue #147).
- ``check`` diffs the tree's live code files — ``.gd`` and ``.py``
  (the tree's code roots: ``scripts/`` and ``tools/data/``, the demo's
  live set, unless the tree declares its own in design/routes.yaml —
  see ``gameright.core.found.code_roots``) against the rows: a script
  no row covers is UNMAPPED, a listed file that does not exist is
  MISSING, a script in two rows is a DUPLICATE. A file lives in
  exactly one row; naming another row's file in prose (no backticks)
  is how rows refer to each other without duplicating. When the code
  roots hold no live code at all, check reports that in plain words
  as an INFO — a PASS over a universe that contains none of the
  project's scripts is a vacuous pass, and this check does not issue
  one (issue #64).
- **A stale map is not a defect** (issue #734): the map's tick
  coverage is derived content — a pure function of the tree — and
  derived content carries no decisions, so its freshness is the
  landing regeneration's office (``sync``, below, run at landing
  by the auto-render and the watcher's reconcile act). ``check``
  therefore names UNMAPPED and MISSING findings as **regeneration
  notes**, never failures: they are the landing sync's input.
  What ``check`` still fails is what regeneration cannot take:
  a DUPLICATE (which row owns a file is an authored decision the
  sync leaves standing), and the inputs regeneration stands on
  (a missing or unreadable map, an unreadable code-roots
  declaration) — a landing whose sync would refuse is a valid
  issue in authored content, named here, before it lands. The demo's live set was .gd alone; the .py half
  is GameRight's own extension (issue #93) — the map's rows have
  always accepted .py ticks (see FILE_SUFFIXES), and a Python
  codebase's modules are the same kind of mappable unit.
- **The second declared form** (issue #1473): a game tree may
  carry its map as ``design/codemap.md`` in the CM- grammar —
  one table, ``| ID | Area | Design doc | Code | Status |``,
  rows keyed by a stable ``CM-<area>-<name>`` ID that design
  docs cite instead of naming code paths, the Code column
  prose (the only column that may name code locations), and
  Status one of planned / active / retired. ``check`` judges
  that file in its own grammar when it stands and the
  carried form does not: the table's form — row shape, the
  CM- ID form, the status vocabulary, duplicate IDs — with
  a malformed row a named refusal, never silence. The Code
  column is prose by that grammar's own rule, so the tick
  diff does not translate and is not faked: the CM check
  reports the rows it read and judges their form. The
  mutation half (``patch``, ``sync``, ``sweep``) stays the
  carried grammar's; a CM tree's map is authored in its own
  tree.
- ``row`` prints the one row for a script path or a system name,
  instead of reading the whole map (the demo's map runs ~21 KB).
- ``patch`` mutates one row: add / remove / rename listed paths, with
  the demo's tick-placement rules (a new file in a folder the row
  already lists joins that folder's run as a bare basename; a second
  same-folder file is joined with `` + ``, later ones with ``, ``).
- ``sync`` (in ``codemapsync``, which builds on this module's
  core) is the map's landing regeneration: it reconciles the
  rows' ticks with the live tree mechanically — a MISSING tick
  is removed, an UNMAPPED file joins the one row that lists its
  folder's files — and leaves standing, named, what only a
  decision can settle (a DUPLICATE's owner, a file no row's
  folder claims or two rows claim). It verifies its own
  reconciliation before it reports: a derivable finding left
  behind is the sync's defect, reported as one.
- ``sweep`` prints a per-system coverage checklist: every listed path
  with exists yes/NO, the cluster members beside each listed file,
  and the system's design doc when one exists. Each tick is tested
  as what it names — a folder tick (trailing ``/``) with ``is_dir()``,
  a file tick with ``is_file()``. The port originally kept the demo's
  wart (every tick ``is_file()``, so a folder tick reported exists:
  NO and failed the sweep — the demo's Combat sweep FAILs on its two
  folder ticks); issue #299 fixed it as the deliberate change this
  record always said a fix would be. Consequence, named: sweep no
  longer reproduces the demo's verdict on a map that ticks folders —
  it passes when the folders exist. The frozen demo runs its own
  library and is unaffected.
- Sweep's cluster detection is per-language, by design (issue #106):
  ``CLUSTER_SHAPES`` maps a file suffix to one shape function with
  the contract ``(root, listed rel path) -> [cluster-member rel
  paths]``, and ``build_sweep`` consults that registry — it holds no
  per-language conditionals of its own. Two shapes are registered:
  GDScript (the demo's facade shape: the sibling ``<stem>/`` folder's
  ``*.gd`` helpers) and Python (the package is the cluster unit: a
  listed ``__init__.py`` anchor clusters its package's direct ``*.py``
  modules and its direct subpackages' ``__init__.py`` anchors; a
  listed module with a same-stem package directory clusters that
  package's direct ``*.py`` modules). Cluster lines never affect the
  sweep's verdict. Adding a language is one shape function, one
  registry entry, and tests; a suffix with no registered shape
  simply gets no cluster lines.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log/
gd_lib/md_format_lib stack; here everything is stdlib-only, the
row/tick core is ported function-for-function from ``code_map_lib``,
and the write path keeps the demo's discipline — parse on LF-normalized
text, rewrite only the one table-row line, write back through the doc
group's shared ``docio`` helpers so the file's own BOM and EOL survive.
CLI respelling, in the house style: the demo's repeatable ``--add`` /
``--remove`` / ``--rename`` flags become comma-separated options (live
paths never contain commas), and a missing ``--root`` degrades to a
plain-words INFO instead of the demo's hard failure — a missing map in
an existing tree still FAILs, as the demo's does.

Overlap, deliberately kept separate: ``gameright look context`` extracts
keyword-matching rows from a map to build its context packets (a read
for a different job), and ``gameright prove load-graph`` (prove batch 1)
checks that design docs are routed through routes.yaml doors — it
never opens the code map. This module is the code map's owner: the
only place rows are parsed for coverage or mutated.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from . import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from gameright.core.doclayout import tree_path

MAP_REL = "design/code-map.md"
CM_MAP_REL = "design/codemap.md"

# ---------------------------------------------------------------------------
# the format core — ported from the demo's code_map_lib / md_format_lib
# ---------------------------------------------------------------------------

TICK_RE = re.compile(r"`([^`]+)`")
FILE_SUFFIXES = (
    ".gd",
    ".tscn",
    ".json",
    ".py",
    ".html",
    ".cfg",
    ".yml",
    ".yaml",
)


class Row(NamedTuple):
    system: str
    live: str
    listed: list[str]
    index: int


def posix(rel: str) -> str:
    p = rel.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def tick_wrap(token: str) -> str:
    return f"`{posix(token)}`"


def _resolve_ticks(live: str, *, folder_ticks: bool = True):
    """Walk a live cell's ticks once, resolving each against the
    folder context the earlier ticks establish — the one tick
    resolver every reader below shares.

    Yields ``(match, token, resolved, inherited)`` per non-empty
    tick, left to right: ``resolved`` is the path the tick names —
    the token itself for a full tick, ``<folder>/<token>`` for a
    bare tick after a folder was seen, and the token again when no
    folder precedes it; ``inherited`` says the resolution used
    that folder. A folder tick (trailing ``/``) counts as a full
    tick: it names itself and sets the folder context. With
    ``folder_ticks=False`` a folder tick is passed over entirely —
    it neither yields nor sets the context — which is the
    listed-paths reading: only file ticks establish a folder there."""
    last_dir = ""
    for m in TICK_RE.finditer(live):
        token = posix(m.group(1).strip())
        if not token:
            continue
        if token.endswith("/") and not folder_ticks:
            continue
        if "/" in token:
            last_dir = token.rsplit("/", 1)[0]
            yield m, token, token, False
        elif last_dir:
            yield m, token, f"{last_dir}/{token}", True
        else:
            yield m, token, token, False


def row_paths(live_cell: str) -> list[str]:
    """Every path a cell names: full ticks, plus bare ticks resolved
    against the last folder seen (and the bare token itself)."""
    found: list[str] = []
    for _m, token, resolved, inherited in _resolve_ticks(live_cell):
        if inherited:
            found.append(resolved)
        found.append(token)
    return found


def matches(needle: str, listed: list[str]) -> bool:
    """Does ``needle`` name one of the listed paths? Full path, path
    suffix, basename, or bare stem (agents say "hub_bench"; the map
    lists "hub_bench.gd")."""
    n = posix(needle)
    base = n.rsplit("/", 1)[-1]
    for item in listed:
        if item == n or item.endswith("/" + n):
            return True
        if base and (item == base or item.rsplit("/", 1)[-1] == base):
            return True
        stem = base.rsplit(".", 1)[0] if "." in base else base
        item_base = item.rsplit("/", 1)[-1]
        item_stem = item_base.rsplit(".", 1)[0]
        if stem and (item_stem == stem or item_base == stem):
            return True
    return False


def parse_rows(text: str) -> list[Row]:
    """The table's rows, in file order. Only rows after the
    ``| System | ... Live ... |`` header count; separator rows and any
    other table are skipped. ``index`` is the line number in ``text``
    (splitlines numbering) so patch can rewrite exactly that line."""
    rows: list[Row] = []
    seen_header = False
    for index, line in enumerate(text.splitlines()):
        pair = docio.table_pair(line)
        if pair is None:
            continue
        left, right = pair
        if left.lower() == "system" and "live" in right.lower():
            seen_header = True
            continue
        if not seen_header:
            continue
        if set(left.replace("-", "")) == set() or left.startswith("-"):
            continue
        rows.append(Row(left, right, row_paths(right), index))
    return rows


class CmRow(NamedTuple):
    """One row of the CM- grammar (issue #1473): the stable
    ID design docs cite, its area, the design doc that owns
    the piece, the Code column's prose (the only column
    that may name code locations), and its status."""

    id: str
    area: str
    doc: str
    code: str
    status: str
    index: int


CM_ID_RE = re.compile(r"^CM-[a-z0-9]+(-[a-z0-9]+)*$")
CM_STATUSES = ("planned", "active", "retired")


def _cm_cells(line: str) -> list[str] | None:
    """A markdown table line's cells, or None when the line
    is no table line at all."""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    return [c.strip() for c in stripped.strip("|").split("|")]


def _is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(
        re.fullmatch(r":?-{3,}:?", c) for c in cells
    )


def parse_cm_rows(text: str) -> tuple[list[CmRow], list[str]]:
    """(rows, problems) for the CM- grammar's table: the
    table whose header is ``| ID | Area | Design doc |
    Code | Status |``. Every following table line is a row
    of the map and is judged in the grammar's own terms —
    five cells, the ``CM-`` ID form (lowercase with
    hyphens, as the grammar's format section states), a
    status from its vocabulary, no ID twice. A line that
    fails is a named problem carrying its line number,
    never a silent skip: the map other documents cite by
    ID does not get to lose a row quietly. ``index`` is
    the line number in ``text`` (splitlines numbering)."""
    rows: list[CmRow] = []
    problems: list[str] = []
    seen_header = False
    seen_ids: dict[str, int] = {}
    for index, line in enumerate(text.splitlines()):
        cells = _cm_cells(line)
        if not seen_header:
            if cells is None or len(cells) < 5:
                continue
            lowered = [c.lower() for c in cells]
            if (
                lowered[0] == "id"
                and lowered[1] == "area"
                and lowered[3] == "code"
                and lowered[4] == "status"
            ):
                seen_header = True
            continue
        if cells is None:
            break
        if _is_separator(cells):
            continue
        where = f"{CM_MAP_REL} line {index + 1}"
        if len(cells) != 5:
            problems.append(
                f"{where}: a CM row carries five cells "
                f"(| ID | Area | Design doc | Code | Status |), "
                f"this line carries {len(cells)} — correct the row"
            )
            continue
        row_id, area, doc, code, status = cells
        if not CM_ID_RE.match(row_id):
            problems.append(
                f"{where}: row ID {row_id!r} is not in the "
                "grammar's form — `CM-<area>-<name>`, lowercase "
                "with hyphens — correct the ID"
            )
            continue
        if status not in CM_STATUSES:
            problems.append(
                f"{where}: row {row_id}'s status {status!r} is "
                "not in the grammar's vocabulary (planned, "
                "active, retired) — correct the status"
            )
            continue
        if row_id in seen_ids:
            problems.append(
                f"{where}: row ID {row_id} stands twice (first "
                f"at line {seen_ids[row_id] + 1}) — IDs are the "
                "stable names design docs cite: keep one row"
            )
            continue
        seen_ids[row_id] = index
        rows.append(CmRow(row_id, area, doc, code, status, index))
    if not seen_header:
        problems.append(
            f"no CM table in {CM_MAP_REL}: no "
            "| ID | Area | Design doc | Code | Status | header "
            "stands in the file — the file is not a codemap in "
            "the CM- grammar"
        )
    return rows, problems


def find_system(rows: list[Row], needle: str) -> Row | None:
    """One row by name: exact match, else a unique prefix, else a
    unique substring. Anything ambiguous returns None."""
    n = needle.strip().lower()
    if not n:
        return None
    exact = [row for row in rows if row.system.lower() == n]
    if len(exact) == 1:
        return exact[0]
    prefixes = [row for row in rows if row.system.lower().startswith(n)]
    if len(prefixes) == 1:
        return prefixes[0]
    if len(exact) > 1:
        return None
    subs = [row for row in rows if n in row.system.lower()]
    if len(subs) == 1:
        return subs[0]
    return None


def system_choices(rows: list[Row], needle: str) -> list[str]:
    """System names to offer when a needle matched nothing: the names
    containing it, or every name when it matches none."""
    n = needle.strip().lower()
    names = [row.system for row in rows]
    if not n:
        return names
    hits = [row.system for row in rows if n in row.system.lower()]
    return hits or names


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


# ---------------------------------------------------------------------------
# the one-line rewrite — patch touches exactly one table row; docio
# (above) owns getting the text in and out with BOM/EOL preserved
# ---------------------------------------------------------------------------


def _rewrite_row_line(text: str, index: int, new_line: str) -> str:
    """Replace one line of LF text, keeping the file's trailing
    newline exactly as it was."""
    file_lines = text.splitlines(keepends=True)
    old = file_lines[index]
    ending = "\n" if old.endswith("\n") else ""
    file_lines[index] = new_line.rstrip("\r\n") + ending
    joined = "".join(file_lines)
    if text.endswith("\n") and not joined.endswith("\n"):
        joined += "\n"
    return joined


# ---------------------------------------------------------------------------
# the live set — the demo's gd_lib.live_gd, over the tree's code roots
# ---------------------------------------------------------------------------

LIVE_GD_DIRS = DEFAULT_CODE_ROOTS
SKIP_PARTS = ("archives", ".archive_worktrees")

# A tree's live code: GDScript and Python files. The demo's set was
# .gd alone; .py joined it in issue #93 (see the module docstring).
LIVE_SUFFIXES = (".gd", ".py")


def live_code(root: Path, roots: list[str] | None = None) -> list[str]:
    """Every live code file (.gd, .py) under the code roots,
    repo-relative posix, sorted. Archives and worktree checkouts are
    not live. ``roots`` defaults to the demo's live dirs; build_check
    passes the tree's effective roots (its design/routes.yaml
    declaration, read through core's code_roots)."""
    found: list[str] = []
    for sub in LIVE_GD_DIRS if roots is None else roots:
        base = root / sub
        if not base.is_dir():
            continue
        for suffix in LIVE_SUFFIXES:
            for path in base.rglob(f"*{suffix}"):
                if not path.is_file():
                    continue
                rel = path.relative_to(root)
                if rel.parts[0] in SKIP_PARTS:
                    continue
                found.append(rel.as_posix())
    return sorted(found)


# ---------------------------------------------------------------------------
# builders — tree in, Found out (pure; the handler below is a thin adapter)
# ---------------------------------------------------------------------------


def _missing_map(root: Path, action: str) -> Found:
    return Found(
        lines=[
            f"No code map at {MAP_REL} under {root}.",
            "The code map is the tree's system table: design/code-map.md, "
            "one row per system, live files as backtick-ticked paths.",
            "Nothing was read or changed. Pass --root with a tree that "
            "carries one (a game repo does).",
        ],
        status="FAIL",
        fields={"action": action, "found": 0, "error": "missing-code-map"},
    )


class _MapUnreadable(Exception):
    """The code map exists but is not readable UTF-8 text."""


def _unreadable_map(root: Path, action: str, detail: str) -> Found:
    return Found(
        lines=[
            f"The code map at {MAP_REL} under {root} is not readable UTF-8 text: {detail}",
            "The code map is a hand-authored markdown file; re-save it as UTF-8 and try again.",
            "Nothing was read or changed.",
        ],
        status="FAIL",
        fields={"action": action, "found": 0, "error": "unreadable-code-map"},
    )


def _load_rows(root: Path) -> tuple[list[Row], str] | None:
    path = tree_path(root, MAP_REL)
    if not path.is_file():
        return None
    try:
        text = docio.read_text(path).text
    except (OSError, UnicodeDecodeError) as exc:
        raise _MapUnreadable(str(exc)) from None
    return parse_rows(text), text


def _coverage(
    rows: list[Row], scripts: list[str], root: Path
) -> tuple[list[str], list[str], dict[str, list[str]]]:
    """The check's diff, computed once for every reader (check
    itself, and the landing sync in codemapsync): the live
    scripts no row covers, the listed paths that do not exist,
    and the scripts standing in two rows."""
    listed = listed_file_paths(rows)
    listed_set = set(listed)
    folders = _folder_ticks(rows)
    unmapped = [
        s for s in scripts if not _is_mapped(posix(s), listed_set, folders)
    ]
    missing = [p for p in listed if not (root / p).is_file()]
    return unmapped, missing, duplicate_rows(scripts, rows)


def unplaceable_scripts(
    rows: list[Row], unmapped: list[str], roots: list[str]
) -> list[str]:
    """The unmapped scripts the landing sync cannot place: no row
    lists a file in the script's folder, so that folder is claimed
    by no system and the script's place is authored, not derived —
    the sync leaves exactly these standing ("a new system's row
    is authored, not derived", codemapsync's own words). An
    unmapped script in a claimed folder is the sync's derivable
    input, and one sitting in a code root itself is upkeep among
    the rows that live beneath that root; one in an unclaimed
    folder below the roots never reconciles, so the check fails
    it (issue #1007), as it fails a duplicate."""
    per_row = {row.index: listed_file_paths([row]) for row in rows}
    out: list[str] = []
    for script in unmapped:
        parent = _parent(posix(script))
        if parent in roots:
            continue
        if not any(
            _parent(p) == parent
            for row in rows
            for p in per_row[row.index]
        ):
            out.append(script)
    return out


def build_cm_check(root: Path) -> Found:
    """Judge a tree's CM- codemap (issue #1473): the
    design/codemap.md table in its own grammar — row shape,
    the CM- ID form, the status vocabulary, duplicate IDs.
    The grammar's Code column is prose by its own rule, so
    there is no tick diff to run: the check reports the
    rows it read and refuses a malformed row by name."""
    if not root.is_dir():
        return _missing_root(root, "a code-map check")
    path = tree_path(root, CM_MAP_REL)
    try:
        text = docio.read_text(path).text
    except (OSError, UnicodeDecodeError) as exc:
        return Found(
            lines=[
                f"The codemap at {CM_MAP_REL} under {root} is not "
                f"readable UTF-8 text: {exc}",
                "The codemap is a hand-authored markdown file; "
                "re-save it as UTF-8 and try again.",
                "Nothing was read or changed.",
            ],
            status="FAIL",
            fields={
                "action": "check", "found": 0,
                "error": "unreadable-cm-codemap",
            },
        )
    rows, problems = parse_cm_rows(text)
    lines = [
        f"# code-map check: {CM_MAP_REL} (the CM- grammar)",
        f"root: {root}",
        "measure: the CM table's own form — five cells a row, "
        "the `CM-<area>-<name>` ID form, the status vocabulary "
        "(planned, active, retired), no ID twice; the Code "
        "column is prose by the grammar's own rule and is not "
        "tick-diffed",
    ]
    if problems:
        lines += problems
        lines.append(
            "the CM table is judged in its own grammar: a "
            "malformed row is a named refusal, not silence — "
            "correct the row and re-run"
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "action": "check", "found": 0, "rows": len(rows),
                "error": "malformed-cm-codemap",
            },
        )
    counts = {
        status: sum(1 for r in rows if r.status == status)
        for status in CM_STATUSES
    }
    lines.append(
        f"rows: {len(rows)} — planned {counts['planned']}, "
        f"active {counts['active']}, retired {counts['retired']}"
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "action": "check", "found": 1, "rows": len(rows),
            "grammar": "cm",
        },
    )


def build_check(root: Path) -> Found:
    """Diff the tree's live code files (.gd, .py) against the map's ticks."""
    if not root.is_dir():
        return _missing_root(root, "a code-map check")
    try:
        loaded = _load_rows(root)
    except _MapUnreadable as exc:
        return _unreadable_map(root, "check", str(exc))
    if loaded is None:
        if (tree_path(root, CM_MAP_REL)).is_file():
            return build_cm_check(root)
        return _missing_map(root, "check")
    rows, _text = loaded
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                f"# code-map check: {MAP_REL}",
                f"root: {root}",
                "design/routes.yaml declares the code roots this check "
                f"diffs against, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={"action": "check", "found": 0, "error": "code-roots-unreadable"},
        )
    scripts = live_code(root, roots)
    unmapped, missing, dupes = _coverage(rows, scripts, root)
    unplaceable = unplaceable_scripts(rows, unmapped, roots)
    mapped = len(scripts) - len(unmapped)
    roots_label = ", ".join(r + "/" for r in roots)
    lines = [
        f"# code-map check: {MAP_REL}",
        f"root: {root}",
        f"rows: {len(rows)}  scripts: {len(scripts)}  mapped: {mapped}",
        f"measure: live code .gd/.py ({roots_label}) vs code-map ticks; "
        "a script is covered by its exact listed path or a folder tick "
        "above it; a script in two rows is a duplicate",
    ]
    lines += [f"UNMAPPED {s}" for s in unmapped]
    lines += [f"MISSING {p}" for p in missing]
    lines += [f"DUPLICATE {s} rows={' | '.join(owners)}" for s, owners in dupes.items()]
    # UNMAPPED in a claimed folder and MISSING are derived from
    # the tree, so they are the landing regeneration's input,
    # named here as notes — never this check's failure (issue
    # #734). A DUPLICATE is a decision the sync cannot take, so
    # it still fails, with its remedy. An UNMAPPED script in a
    # folder no row claims is the same species — the sync leaves
    # it standing, its row authored, not derived — so it fails
    # too (issue #1007): a whole system the map does not name
    # must stand in a landing's way here, not pass as a note
    # forever.
    failed = bool(dupes) or bool(unplaceable)
    if (unmapped and len(unplaceable) < len(unmapped)) or missing:
        lines.append(
            "note: the UNMAPPED lines above whose folder a row "
            "claims, and the MISSING lines, are regeneration "
            "notes, not failures — the map's tick coverage "
            "derives from the tree, and the landing sync "
            "(`gameright doc code-map sync`, run at landing by the "
            "auto-render and the watcher's reconcile act) reconciles "
            "them mechanically; `code-map patch` by hand only to "
            "place a file in a different row than its folder's owner"
        )
    if unplaceable:
        folders = sorted({_parent(posix(s)) for s in unplaceable})
        lines.append(
            "next: UNMAPPED -> the "
            f"{len(unplaceable)} script(s) above in folders no row "
            f"claims ({', '.join(folders)}) cannot be placed by "
            "the landing sync — a new system's row is authored, "
            "not derived (the author-code-map-row skill) — so "
            "they are named here, before they land"
        )
    if dupes:
        lines.append(
            "next: DUPLICATE -> keep one row, `--remove` it from the "
            "others (name it there without backticks) — which row "
            "owns the file is a decision the landing sync leaves "
            "standing, so it is named here, before it lands"
        )
    fields = {
        "action": "check",
        "rows": len(rows),
        "scripts": len(scripts),
        "mapped": mapped,
        "unmapped": len(unmapped),
        "unplaceable": len(unplaceable),
        "missing": len(missing),
        "duplicate": len(dupes),
        "roots": ",".join(roots),
        "found": 1,
    }
    if not scripts and not failed:
        # The live half of the diff examined nothing: a PASS here
        # would be vacuous. Report it plainly instead (issue #64).
        lines += [
            f"no live code files (.gd or .py) under the code roots "
            f"({roots_label}): "
            "the UNMAPPED half of this check examined nothing, so this "
            "is not a PASS.",
            "If the project keeps its scripts elsewhere, declare "
            "code_roots in design/routes.yaml (a top-level list of "
            "tree-relative directories); without a declaration the "
            "roots are scripts/ and tools/data/.",
        ]
        return Found(lines=lines, status="INFO", fields=fields)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields=fields,
    )


def _row_hits(rows: list[Row], needle: str) -> tuple[list[Row], list[str]]:
    """Listed script paths win. Otherwise one system name, or the
    ambiguous system names."""
    hits = [r for r in rows if matches(needle, r.listed)]
    if hits:
        return hits, []
    one = find_system(rows, needle)
    if one is not None:
        return [one], []
    n = needle.strip().lower()
    amb = [r.system for r in rows if n and n in r.system.lower()]
    if len(amb) > 1:
        return [], amb
    return [], []


def build_row(root: Path, needle: str) -> Found:
    """The one row for a script path or a system name."""
    if not root.is_dir():
        return _missing_root(root, "a code-map row")
    needle = posix(needle)
    if not needle:
        return Found(
            lines=[
                "Name a script path or a system name: "
                "`gameright doc code-map row --path scripts/foo/bar.gd` (or --path Dungeon).",
            ],
            fields={"action": "row", "found": 0, "matches": 0},
        )
    try:
        loaded = _load_rows(root)
    except _MapUnreadable as exc:
        return _unreadable_map(root, "row", str(exc))
    if loaded is None:
        return _missing_map(root, "row")
    rows, _text = loaded
    hits, amb = _row_hits(rows, needle)
    lines = [
        f"# code-map row: {needle}",
        f"root: {root}",
        f"rows scanned: {len(rows)}  matches: {len(hits)}",
        "measure: parse the design/code-map.md table only; the rest of the map stays unread",
    ]
    if amb:
        lines += [
            "NO_ROW",
            f"{needle!r} matches more than one system: {', '.join(amb)}; "
            "pass a script path or an exact system name.",
            "systems: " + ", ".join(amb),
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"action": "row", "found": 0, "matches": 0},
        )
    if not hits:
        lines += [
            "NO_ROW",
            f"No code-map row lists {needle}. Pass a script path or a system "
            "name (`gameright doc code-map check` lists UNMAPPED scripts).",
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"action": "row", "found": 0, "matches": 0},
        )
    for r in hits:
        lines += [f"system: {r.system}", f"live: {r.live}"]
    if len(hits) > 1:
        lines.append(
            "note: more than one row lists this path — a file lives in exactly "
            "one row; `gameright doc code-map check` reports it as a duplicate."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={"action": "row", "found": 1, "matches": len(hits)},
    )


def _parse_rename(raw: str) -> tuple[str, str] | None:
    old, _, new = raw.partition("=")
    old, new = old.strip(), new.strip()
    return (old, new) if old and new else None


def _listed_path_problem(raw: str) -> str:
    """Why a path may not be listed in the map, or '' when it may.

    The map lists tree-relative paths inside the tree. An absolute
    path, a path whose ``..`` steps climb out of the tree, or a path
    under ``.git`` names something the map must never list — doc
    patch refuses the same shapes for its write targets. The check
    runs on the raw text: posix() strips a leading '/', which would
    quietly rewrite /etc/passwd into a plausible in-tree path."""
    p = raw.strip().strip("`").strip()
    if not p:
        return "the path is empty"
    if p.startswith(("/", "\\")) or re.match(r"[A-Za-z]:[\\/]", p):
        return f"{raw!r} is an absolute path; the map lists tree-relative paths"
    parts = [seg for seg in p.replace("\\", "/").split("/") if seg not in ("", ".")]
    if not parts:
        return "the path is empty"
    depth = 0
    for seg in parts:
        if seg == "..":
            depth -= 1
            if depth < 0:
                return f"{raw!r} climbs out of the tree; the map lists paths inside it"
        else:
            depth += 1
    if ".git" in parts:
        return f"{raw!r} points under .git; the map never lists the VCS internals"
    return ""


def _unlistable(lines: list[str], fields0: dict, problem: str) -> Found:
    """The patch refusal for a path the map may not list: the
    whole patch is refused and the file is left exactly as it
    was, whichever validation (an add, a rename target) named
    the problem."""
    lines.append(f"refused: {problem}. Nothing was written.")
    return Found(
        lines=lines,
        status="FAIL",
        fields={**fields0, "error": "unlistable-path"},
    )


def _no_rows_refusal(system: str, remedy: str) -> list[str]:
    """The unknown-system lines when the map carries no rows at
    all: the systems list would render empty, which reads as a
    rendering bug (issue #585) — name the state and the
    hand-authoring remedy instead (the first row is hand-authored
    and the tools cannot create it; issue #539)."""
    return [
        f"No system row matches {system!r}: the code map has no rows.",
        "Author the first row by hand in the map's table (one row "
        f"per system, its paths ticked); {remedy}",
    ]


def build_patch(
    root: Path,
    system: str,
    adds: list[str],
    removes: list[str],
    renames: list[str],
    *,
    dry_run: bool = False,
) -> Found:
    """Mutate one row: removes, then renames, then adds (the demo's
    order). Writes only when the row actually changed and this is not
    a dry run; the write restores the file's BOM and EOL."""
    fields0: dict = {
        "action": "patch",
        "changed": 0,
        "added": 0,
        "removed": 0,
        "renamed": 0,
        "skipped": 0,
        "failed": 0,
        "dry_run": dry_run,
    }
    if not root.is_dir():
        return _missing_root(root, "a code-map patch")
    if not (adds or removes or renames):
        return Found(
            lines=[
                "Nothing to do: pass at least one of --add, --remove, --rename.",
                "Example: `gameright doc code-map patch --system Debug --add scripts/x.gd`.",
            ],
            status="FAIL",
            fields={**fields0, "error": "no-ops"},
        )
    path = tree_path(root, MAP_REL)
    if not path.is_file():
        found = _missing_map(root, "patch")
        found.fields = {**fields0, "found": 0, "error": "missing-code-map"}
        return found
    try:
        doc = docio.read_text(path)
    except (OSError, UnicodeDecodeError) as exc:
        found = _unreadable_map(root, "patch", str(exc))
        found.fields = {**fields0, "found": 0, "error": "unreadable-code-map"}
        return found
    text = doc.text
    rows = parse_rows(text)
    row = find_system(rows, system)
    lines = [f"# code-map patch: {system}", f"root: {root}"]
    if row is None:
        if rows:
            choices = ", ".join(system_choices(rows, system))
            lines += [
                f"No system row matches {system!r}.",
                f"systems: {choices}",
            ]
        else:
            lines += _no_rows_refusal(
                system,
                "patch maintains existing rows and cannot create "
                "the first.",
            )
        return Found(
            lines=lines,
            status="FAIL",
            fields={**fields0, "error": "unknown-system"},
        )
    lines.append(f"matched: {row.system}")
    # Adds and rename targets are validated before anything mutates:
    # a path the map may not list refuses the whole patch, and the
    # file is left exactly as it was.
    for p in adds:
        problem = _listed_path_problem(p)
        if problem:
            return _unlistable(lines, fields0, problem)
    for spec in renames:
        parsed = _parse_rename(spec)
        if parsed is not None:
            problem = _listed_path_problem(parsed[1])
            if problem:
                return _unlistable(lines, fields0, problem)
    live = row.live
    added = removed = renamed = skipped = failed = 0
    for p in removes:
        live, resolved, action = remove_path(live, p)
        if action == "removed":
            removed += 1
            lines.append(f"removed: {resolved}")
        else:
            failed += 1
            lines.append(f"skip: {posix(p)} (not listed in this row)")
    for spec in renames:
        parsed = _parse_rename(spec)
        if parsed is None:
            failed += 1
            lines.append(f"skip: {spec} (bad rename: want old=new)")
            continue
        live, resolved, token, action = rename_path(live, *parsed)
        if action == "renamed":
            renamed += 1
            lines.append(f"renamed: {resolved} -> {token}")
        else:
            failed += 1
            lines.append(f"skip: {posix(parsed[0])} (not listed in this row)")
    for p in adds:
        live, token, action = add_path(live, p)
        if action == "added":
            added += 1
            lines.append(f"added: {posix(p)} as {token}")
        else:
            skipped += 1
            lines.append(f"skip: {posix(p)} (already listed)")
    changed = int(live != row.live)
    if changed and not dry_run:
        new_text = _rewrite_row_line(text, row.index, format_row(row.system, live))
        if not new_text.endswith("\n"):
            new_text += "\n"  # the demo's write ensured a trailing newline
        docio.write_text(path, new_text, eol=doc.eol, bom=doc.bom)
    lines.append(f"live: {live}")
    lines.append("measure: mutate one code-map row; the rest of the map stays unread")
    if dry_run and changed:
        lines.append("dry run: nothing was written")
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            **fields0,
            "system": row.system,
            "changed": changed,
            "added": added,
            "removed": removed,
            "renamed": renamed,
            "skipped": skipped,
            "failed": failed,
        },
    )


def _sweep_resolved(live_cell: str) -> list[str]:
    """Sweep's resolution: full ticks, and bare ticks resolved against
    the last folder (a bare tick before any full path resolves to
    nothing here — unlike row_paths, which also keeps the bare name
    for matching). Deduped, order kept."""
    seen: set[str] = set()
    uniq: list[str] = []
    for _m, token, resolved, inherited in _resolve_ticks(live_cell):
        if "/" not in token and not inherited:
            continue
        if resolved not in seen:
            seen.add(resolved)
            uniq.append(resolved)
    return uniq


# ---------------------------------------------------------------------------
# cluster shapes — one per language, registered by file suffix (issue #106)
#
# A shape function takes the tree root and one listed path (repo-relative
# posix) and returns the cluster-member paths (repo-relative posix) that
# belong with it — the files a reader navigates to from the listed one.
# build_sweep consults CLUSTER_SHAPES by suffix and holds no per-language
# conditionals; a suffix with no registered shape gets no cluster lines.
# Cluster lines are a coverage aid only: they never affect the verdict.
# To add a language: write one shape function, register it here, add
# tests. A shape never returns the listed path itself (the sweep already
# prints it as a path line).
# ---------------------------------------------------------------------------


def _gdscript_cluster(root: Path, listed: str) -> list[str]:
    """The GDScript facade shape (the demo's): the helpers in the
    sibling folder named after the listed file's stem."""
    folder = root / Path(listed).parent / Path(listed).stem
    if not folder.is_dir():
        return []
    return [h.relative_to(root).as_posix() for h in sorted(folder.glob("*.gd"))]


def _python_cluster(root: Path, listed: str) -> list[str]:
    """The Python shape: the package is the cluster unit.

    A listed package anchor (``<pkg>/__init__.py``) clusters the
    package's own modules — the ``*.py`` files directly in ``<pkg>/`` —
    plus the ``__init__.py`` of each direct subpackage. A listed module
    with a sibling package directory of the same stem (containing
    ``__init__.py``) clusters that package's direct ``*.py`` modules,
    the mirror of the GDScript facade shape. A plain module with
    neither has no cluster.
    """
    path = Path(listed)
    if path.name == "__init__.py":
        pkg = root / path.parent
        if not pkg.is_dir():
            return []
        members = [
            m.relative_to(root).as_posix()
            for m in sorted(pkg.glob("*.py"))
            if m.relative_to(root).as_posix() != listed
        ]
        for sub in sorted(d for d in pkg.iterdir() if d.is_dir()):
            anchor = sub / "__init__.py"
            if anchor.is_file():
                members.append(anchor.relative_to(root).as_posix())
        return members
    sibling = root / path.parent / path.stem
    if sibling.is_dir() and (sibling / "__init__.py").is_file():
        return [m.relative_to(root).as_posix() for m in sorted(sibling.glob("*.py"))]
    return []


CLUSTER_SHAPES: dict[str, Callable[[Path, str], list[str]]] = {
    ".gd": _gdscript_cluster,
    ".py": _python_cluster,
}


def build_sweep(root: Path, system: str = "") -> Found:
    """A coverage checklist for one system, or every system."""
    if not root.is_dir():
        return _missing_root(root, "a code-map sweep")
    try:
        loaded = _load_rows(root)
    except _MapUnreadable as exc:
        return _unreadable_map(root, "sweep", str(exc))
    if loaded is None:
        return _missing_map(root, "sweep")
    rows, _text = loaded
    targets = [r for r in rows if not system or find_system([r], system)]
    lines = [
        f"# code-map sweep: {system or 'all systems'}",
        f"root: {root}",
    ]
    if system and not targets:
        if rows:
            lines += [
                f"No system row matches {system!r}.",
                "systems: " + ", ".join(system_choices(rows, system)),
            ]
        else:
            lines += _no_rows_refusal(system, "then run the sweep again.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"action": "sweep", "found": 0, "systems": 0, "error": "unknown-system"},
        )
    missing_total = 0
    for r in targets:
        lines.append(f"system: {r.system}")
        uniq = _sweep_resolved(r.live)
        for p in uniq:
            # A tick is tested as what it names — folder tick
            # (trailing /) by is_dir(), file tick by is_file()
            # (issue #299; the demo used is_file() for both).
            target = root / p
            exists = target.is_dir() if p.endswith("/") else target.is_file()
            lines.append(f"  path: {p} exists: {'yes' if exists else 'NO'}")
            if not exists:
                missing_total += 1
        for p in uniq:
            shape = CLUSTER_SHAPES.get(Path(p).suffix)
            if shape is None:
                continue
            for rel in shape(root, p):
                if rel != p:
                    lines.append(f"  cluster: {rel}")
        design = tree_path(root, 'design') / f"{r.system.lower().replace(' ', '-')}.md"
        if design.is_file():
            lines.append(f"  design: {design.relative_to(root).as_posix()}")
        lines.append("")
    return Found(
        lines=lines,
        status="FAIL" if missing_total else "PASS",
        fields={
            "action": "sweep",
            "found": 1,
            "systems": len(targets),
            "missing": missing_total,
        },
    )


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def _split_list(value: object) -> list[str]:
    """A comma-separated option value -> its non-empty items."""
    if not value:
        return []
    return [item.strip() for item in str(value).split(",") if item.strip()]


def code_map(ctx) -> tuple[str, dict]:
    action = str(getattr(ctx.args, "action", "") or "")
    root = _root(ctx)
    if action == "check":
        found = build_check(root)
    elif action == "sync":
        # codemapsync builds on this module's core, so the import
        # is lazy — the same shape cisetup's autorender dispatch
        # uses for the CLI.
        from .codemapsync import build_sync

        found = build_sync(
            root, dry_run=bool(getattr(ctx.args, "dry_run", False))
        )
    elif action == "row":
        found = build_row(root, str(getattr(ctx.args, "path", "") or ""))
    elif action == "patch":
        found = build_patch(
            root,
            str(getattr(ctx.args, "system", "") or ""),
            _split_list(getattr(ctx.args, "add", None)),
            _split_list(getattr(ctx.args, "remove", None)),
            _split_list(getattr(ctx.args, "rename", None)),
            dry_run=bool(getattr(ctx.args, "dry_run", False)),
        )
    elif action == "sweep":
        found = build_sweep(root, str(getattr(ctx.args, "system", "") or ""))
    else:  # argparse choices make this unreachable; stay plain-words anyway
        ctx.out.line(f"Unknown code-map action {action!r}: use check, row, patch, sync, or sweep.")
        return "FAIL", {"action": action}
    ctx.out.extend(found.lines)
    return found.status, found.fields
