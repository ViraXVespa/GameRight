"""The design index's composition: headers in, the block out.

An entry is (file name, Status value, Read when value), read
from the doc's own head — the first lines, where the scaffold's
prescribed header stands. A doc carrying no Status or no Read
when header is a named problem, never a silent skip: the header
is the doc's index entry, and a doc without one is not indexed
by being omitted quietly.
"""
from __future__ import annotations

import re
from pathlib import Path


BEGIN = "<!-- design-index:begin -->"
END = "<!-- design-index:end -->"

#: The index file itself: an index does not row itself.
INDEX_FILE = "README.md"

_HEADER_WINDOW = 12
_STATUS_RE = re.compile(r"^Status:\s*(.+?)\s*$")
_READ_WHEN_RE = re.compile(r"^Read when:\s*(.+?)\s*$")


def parse_header(text: str) -> tuple[str, str]:
    """(status, read_when) from a design doc's head; either
    is "" when its header does not stand in the head's first
    lines."""
    status = ""
    read_when = ""
    for line in text.splitlines()[:_HEADER_WINDOW]:
        if not status:
            match = _STATUS_RE.match(line)
            if match:
                status = match.group(1).strip()
        if not read_when:
            match = _READ_WHEN_RE.match(line)
            if match:
                read_when = match.group(1).strip()
        if status and read_when:
            break
    return status, read_when


def read_entries(
    design_dir: Path,
) -> tuple[list[tuple[str, str, str]], list[str]]:
    """(entries, problems) over a tree's design folder: one
    entry per design doc in file-name order, the index file
    itself excepted. A doc that does not read, or whose head
    carries no Status or no Read when, is a named problem."""
    entries: list[tuple[str, str, str]] = []
    problems: list[str] = []
    for path in sorted(design_dir.glob("*.md")):
        if path.name == INDEX_FILE:
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(
                f"design/{path.name} is not readable UTF-8 "
                f"text: {exc}"
            )
            continue
        status, read_when = parse_header(text)
        if not status or not read_when:
            missing = [
                name
                for name, value in (
                    ("Status", status),
                    ("Read when", read_when),
                )
                if not value
            ]
            problems.append(
                f"design/{path.name} carries no "
                f"{' or '.join(missing)} header in its head — "
                "the header is the doc's index entry; add it "
                "there and the index renders it"
            )
            continue
        entries.append((path.name, status, read_when))
    return entries, problems


def compose_block(entries: list[tuple[str, str, str]]) -> str:
    """The rendered block, markers included: one table, one
    row per entry, the doc's own Status and Read when words.
    The Status value rides under the head Kind — an index
    table's Status column carries a lifecycle everywhere else
    in the corpus, and the load-graph judges it so; the kind
    is what the doc's Status header names (the README's own
    status key says so)."""
    lines = [
        BEGIN,
        "| Doc | Kind | Read when |",
        "| --- | --- | --- |",
    ]
    lines += [
        f"| `{name}` | {status} | {read_when} |"
        for name, status, read_when in entries
    ]
    lines.append(END)
    return "\n".join(lines)


def splice_block(text: str, block: str) -> tuple[str, str]:
    """(text, problem): the block standing between the
    markers is replaced by the given block. Markers absent
    or doubled refuse in plain words — the splice never
    guesses where the rendered span stands."""
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        return text, (
            "the design index carries no single pair of "
            "design-index markers — the rendered block's span "
            "is not stood; lay the markers down around the "
            "index tables first"
        )
    start = text.index(BEGIN)
    end = text.index(END) + len(END)
    if end <= start:
        return text, (
            "the design index's end marker stands before its "
            "begin marker — the rendered block's span is not "
            "stood; mend the markers first"
        )
    return text[:start] + block + text[end:], ""


def render_index_text(
    readme_text: str, entries: list[tuple[str, str, str]]
) -> tuple[str, str]:
    """(text, problem): the README with its index block
    re-rendered from the given entries."""
    return splice_block(readme_text, compose_block(entries))
