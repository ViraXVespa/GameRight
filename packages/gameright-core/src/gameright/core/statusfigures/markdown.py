from __future__ import annotations
import re
from .jsonread import _number


_NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


_LABELLED_RE = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?"
    r"([A-Za-z][A-Za-z0-9 .\-/&]*?)"
    r"(?:\*\*)?\s*:\s*(-?\d[\d,]*(?:\.\d+)?)"
    r"(?:\s*\(([^)]*)\))?\s*$"
)


_SEPARATOR_CELL_RE = re.compile(r":?-{3,}:?")


def _cells(line: str) -> list[str]:
    """One pipe row's cells, trimmed: the framing pipes
    are not cells."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def _is_separator(line: str) -> bool:
    if "|" not in line:
        return False
    cells = _cells(line)
    return bool(cells) and all(
        _SEPARATOR_CELL_RE.fullmatch(cell) for cell in cells
    )


def extract_markdown(text: str) -> tuple[list[dict], list[dict]]:
    """(figures, self-disagreements) in one markdown
    source's text: each pipe table's row count and
    numeric column sums, and each stated verdict
    line's count — a headline whose parenthesized
    components do not sum to it standing as a
    self-disagreement beside the figures."""
    figures: list[dict] = []
    disagreements: list[dict] = []
    lines = text.splitlines()
    in_table: set[int] = set()
    table_no = 0
    index = 0
    while index < len(lines):
        if (
            "|" in lines[index]
            and index + 1 < len(lines)
            and _is_separator(lines[index + 1])
        ):
            header = _cells(lines[index])
            rows: list[list[str]] = []
            cursor = index + 2
            while cursor < len(lines) and "|" in lines[cursor]:
                if lines[cursor].strip():
                    rows.append(_cells(lines[cursor]))
                cursor += 1
            if header:
                table_no += 1
                where = f"line {index + 1}"
                figures.append(
                    {
                        "name": f"table {table_no} rows",
                        "value": len(rows),
                        "where": where,
                    }
                )
                for column, title in enumerate(header):
                    cells = [
                        row[column]
                        for row in rows
                        if column < len(row)
                    ]
                    if not cells or not all(
                        _NUMBER_RE.fullmatch(cell) for cell in cells
                    ):
                        continue
                    total: int | float = 0
                    for cell in cells:
                        total += _number(cell)
                    figures.append(
                        {
                            "name": (
                                f"table {table_no} sum of "
                                f"{title or f'column {column + 1}'}"
                            ),
                            "value": total,
                            "where": where,
                        }
                    )
                in_table.update(range(index, cursor))
                index = cursor
                continue
        index += 1
    for lineno, line in enumerate(lines, start=1):
        if lineno - 1 in in_table:
            continue
        match = _LABELLED_RE.match(line)
        if not match:
            continue
        label = match.group(1).strip()
        headline = _number(match.group(2))
        tail = match.group(3)
        components: list[int | float] | None = None
        if tail is not None:
            parts = [part.strip() for part in tail.split("+")]
            if not all(_NUMBER_RE.fullmatch(part) for part in parts):
                # A parenthesized tail that is not a sum
                # of numbers is not a stated form:
                # the line yields no figure.
                continue
            components = [_number(part) for part in parts]
        figures.append(
            {
                "name": label,
                "value": headline,
                "where": f"line {lineno}",
            }
        )
        if components is not None:
            total = sum(components)
            if total != headline:
                disagreements.append(
                    {
                        "kind": "self-disagreement",
                        "detail": (
                            f"line {lineno}: {label} reads "
                            f"{headline}, but its components "
                            f"({' + '.join(str(c) for c in components)}) "
                            f"sum to {total}"
                        ),
                    }
                )
    return figures, disagreements
