from __future__ import annotations
import re
from .. import docio
from .names import DESIGN, INDEX_REL, _Refused


# ---------------------------------------------------------------------------
# the index edit — one row appended to the table the doc belongs in
# ---------------------------------------------------------------------------


def _tables(lines: list[str]) -> list[tuple[int, int, list[str]]]:
    """(first, last, header cells) per markdown table in the lines.

    first/last are the line indexes of the header and the final
    row; a table is a run of ``|`` lines whose second line is a
    separator row."""
    out: list[tuple[int, int, list[str]]] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(
            r"^\|[\s:|-]+\|$", lines[i + 1].strip()
        ):
            j = i + 1
            while j + 1 < len(lines) and lines[j + 1].startswith("|"):
                j += 1
            cells = docio.table_cells(lines[i])
            out.append((i, j, cells))
            i = j + 1
        else:
            i += 1
    return out


def _pick_table(text: str, folder: str, rel: str) -> tuple[list[str], int, str]:
    """(index lines, last-row line index, table kind) for the
    table the new doc's row belongs in.

    A design doc's row belongs in the index's Topics table (the
    When → File table the starter lays down); a design index
    kept in the prescription's per-area shape (Doc | Covers |
    Status) takes the row in a table of that shape instead. A
    protocol doc's row belongs in its index's Doc | Covers |
    Status table. No such table, no scaffold — the refusal
    names what was looked for."""
    lines = text.split("\n")
    tables = _tables(lines)
    index_rel = INDEX_REL[folder]
    if folder == DESIGN:
        # The Topics table: the one under a Topics heading, else
        # any table whose last header cell is File.
        heading_at = None
        for i, line in enumerate(lines):
            if line.startswith("## ") and "topic" in line.lower():
                heading_at = i
                break
        if heading_at is not None:
            for first, last, _cells in tables:
                if first > heading_at:
                    return lines, last, "topics"
        for first, last, cells in tables:
            if cells and cells[-1].lower() == "file":
                return lines, last, "topics"
    for first, last, cells in tables:
        if [c.lower() for c in cells] == ["doc", "covers", "status"]:
            return lines, last, "status"
    wanted = (
        "a Topics table (When → File) or a Doc | Covers | Status table"
        if folder == DESIGN
        else "a Doc | Covers | Status table"
    )
    raise _Refused(
        f"{index_rel} has no {wanted} to add {rel}'s row to; "
        "the index is the folder's front door, so mend it first "
        "(the starter lays the tables down)."
    )


def _index_names(index_text: str, rel: str) -> bool:
    """Whether any table row in the index already names ``rel``."""
    for line in index_text.split("\n"):
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if rel in cells:
            return True
    return False
