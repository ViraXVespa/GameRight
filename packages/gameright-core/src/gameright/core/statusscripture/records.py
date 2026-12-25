from __future__ import annotations
import re
from ..found import Found, _clip, _root
from .patterns import _DATE_RE, _GATE_HEADING_RE, _RECORD_START_RE


def _layout(text: str) -> str:
    """The layout form of a text: every whitespace
    run collapsed to one space. Wording characters —
    letters, punctuation, transmission marks — are
    untouched; this is the markdown line-wrap, and
    nothing else, taken out of the comparison."""
    return re.sub(r"\s+", " ", text).strip()


def _paragraphs(text: str) -> list[tuple[int, int, str]]:
    """The text's paragraphs as (first line, last
    line, layout form), 1-based: the units a quoted
    sentence stands in, in the daily notes and the
    registers alike."""
    out: list[tuple[int, int, str]] = []
    start: int | None = None
    buf: list[str] = []
    lines = text.splitlines()
    for lineno, line in enumerate(lines, 1):
        if line.strip():
            if start is None:
                start = lineno
                buf = []
            buf.append(line)
        elif start is not None:
            out.append((start, lineno - 1, _layout("\n".join(buf))))
            start = None
    if start is not None:
        out.append((start, len(lines), _layout("\n".join(buf))))
    return out


def _blocks(text: str) -> list[tuple[str, str]]:
    """The surface split at its ``## `` headings:
    (heading line, block text) pairs, the preamble
    first under an empty heading."""
    blocks: list[tuple[str, str]] = []
    heading = ""
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            blocks.append((heading, "\n".join(buf)))
            heading = line
            buf = [line]
        else:
            buf.append(line)
    blocks.append((heading, "\n".join(buf)))
    return blocks


def _record_name(first_line: str) -> str:
    """A record's name from its first line: its bold
    head when it carries one, else its opening words."""
    line = _RECORD_START_RE.sub("", first_line.strip())
    bold = re.match(r"\*\*(.+?)\*\*", line)
    if bold:
        return bold.group(1).strip().rstrip(".:")
    return _clip(_layout(line), 70)


def _split_records(block: str) -> list[str]:
    """A block's records: each opens on a top-level
    bullet or numbered line and carries its
    continuation lines. An italic parenthetical note
    (the registers' repair notes) closes the record
    it follows without joining it."""
    records: list[str] = []
    current: list[str] | None = None
    for line in block.splitlines()[1:]:
        if _RECORD_START_RE.match(line):
            if current:
                records.append("\n".join(current))
            current = [line]
        elif line.startswith("*(") or line.strip() == "---":
            if current:
                records.append("\n".join(current))
            current = None
        elif current is not None:
            current.append(line)
    if current:
        records.append("\n".join(current))
    return records


def parse_records(kind: str, text: str) -> list[dict]:
    """The surface's ruling records, in file order.
    Each: its name, its full text, and the date its
    section heading carries (the fallback citation
    for a record that carries none of its own). The
    grammars: a gates surface's records are its
    ``## G-N · title`` entries, plus the bold-led
    entries of its removed-gates section; a
    decisions surface's records are the entries of
    its ``## Decided`` sections; a memory surface's
    records are its top-level bullets; any other
    surface's records are its ``## `` sections."""
    records: list[dict] = []
    for heading, block in _blocks(text):
        if kind == "gates":
            gate = _GATE_HEADING_RE.match(heading)
            if gate:
                records.append(
                    {
                        "name": (
                            f"{gate.group(1)} · "
                            f"{gate.group(2).strip()}"
                        ),
                        "text": block,
                        "section_date": None,
                    }
                )
            elif "Removed" in heading:
                starts = list(
                    re.finditer(
                        r"(?m)^\*\*(G-[\w-]+)\s+—\s*(.*?)\*\*",
                        block,
                    )
                )
                for i, match in enumerate(starts):
                    end = (
                        starts[i + 1].start()
                        if i + 1 < len(starts)
                        else len(block)
                    )
                    records.append(
                        {
                            "name": (
                                f"{match.group(1)} · "
                                f"{match.group(2).strip().rstrip('.:')}"
                            ),
                            "text": block[match.start():end],
                            "section_date": None,
                        }
                    )
            continue
        if kind == "decisions":
            if not heading.lstrip("# ").startswith("Decided"):
                continue
            date = _DATE_RE.search(heading)
            for record_text in _split_records(block):
                records.append(
                    {
                        "name": _record_name(
                            record_text.splitlines()[0]
                        ),
                        "text": record_text,
                        "section_date": (
                            date.group(1) if date else None
                        ),
                    }
                )
            continue
        if kind == "memory":
            for record_text in _split_records(block):
                records.append(
                    {
                        "name": _record_name(
                            record_text.splitlines()[0]
                        ),
                        "text": record_text,
                        "section_date": None,
                    }
                )
            continue
        if heading:
            records.append(
                {
                    "name": heading.lstrip("# ").strip(),
                    "text": block,
                    "section_date": None,
                }
            )
    return records
