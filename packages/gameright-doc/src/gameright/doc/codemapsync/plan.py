from __future__ import annotations
from ..codemap import (
    MAP_REL,
    Row,
    _coverage,
    _missing_map,
    _parent,
    _rewrite_row_line,
    _unreadable_map,
    add_path,
    format_row,
    listed_file_paths,
    live_code,
    parse_rows,
    posix,
    remove_path,
)


def _plan(
    rows: list[Row], unmapped: list[str], missing: list[str]
) -> tuple[list[tuple[Row, str]], list[tuple[Row, str]], list[tuple[str, str]]]:
    """The reconciliation plan: (removals, additions, standing).
    Pure — the caller applies the plan to the rows' cells."""
    per_row = {row.index: listed_file_paths([row]) for row in rows}
    removals = [
        (row, p) for p in missing for row in rows if p in per_row[row.index]
    ]
    additions: list[tuple[Row, str]] = []
    standing: list[tuple[str, str]] = []
    for script in unmapped:
        parent = _parent(posix(script))
        candidates = [
            row
            for row in rows
            if any(_parent(p) == parent for p in per_row[row.index])
        ]
        if len(candidates) == 1:
            additions.append((candidates[0], script))
        elif not rows:
            standing.append((
                script,
                "the map has no rows — the first row is hand-authored, "
                "and sync maintains rows that exist",
            ))
        elif not candidates:
            standing.append((
                script,
                f"no row lists a file in {parent}/ — a new "
                "system's row is authored, not derived",
            ))
        else:
            names = ", ".join(r.system for r in candidates)
            standing.append((
                script,
                f"rows {names} all list files in {parent}/ — "
                "the owner is a decision",
            ))
    return removals, additions, standing
