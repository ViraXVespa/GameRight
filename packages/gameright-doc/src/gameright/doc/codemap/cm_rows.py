from __future__ import annotations
import re
from typing import NamedTuple
from .format import CM_MAP_REL, Row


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
