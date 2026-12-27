from __future__ import annotations
import re
from typing import NamedTuple
from .. import docio


MAP_REL = "design/code-map.md"


# The map's authored source (GR #2027, the publish form):
# the placement table — one row per system, its claims —
# standing committed, where MAP_REL is the map itself, the
# render of these rows against the live tree. A tree that
# carries the rows file carries the split: every codemap
# read stands on the rows, `sync` renders them into
# MAP_REL as a materialization (unversioned, published at
# the Pages publish), and `patch` authors the rows. A tree
# carrying none reads its map file as it always has — there
# the table is authored in place and sync maintains it in
# place.
ROWS_REL = "design/code-map-rows.md"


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
