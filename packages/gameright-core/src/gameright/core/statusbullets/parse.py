from __future__ import annotations
import re


_COMPLETED_HEADING_PREFIX = "## Completed Work (machine-lifted"


_ENTRY_RE = re.compile(r"^- (\S+) (?:—|-) (.+)$")


def parse_completed_work(text: str) -> tuple[list[tuple[str, str]], str]:
    """(entries, problem) for the checkpoint's machine-lifted
    Completed Work block: the lines under the ``## Completed
    Work (machine-lifted ...`` heading, up to the next
    heading, each ``- <Repo> - <work>`` (an em dash may stand
    for the second separator). Nothing outside the block is
    read — the checkpoint's prose is the driver's, and the
    gather no more scrapes it for completions than the
    report scrapes it for active work."""
    lines = text.splitlines()
    start = None
    for i, raw in enumerate(lines):
        if raw.strip().startswith(_COMPLETED_HEADING_PREFIX):
            start = i
            break
    if start is None:
        return [], (
            "the checkpoint carries no Completed Work block: "
            f"no line begins {_COMPLETED_HEADING_PREFIX!r}. The "
            "block is the gather's only checkpoint source for "
            "completed work — the driver writes it in the "
            "agreed shape, and the gather never scrapes the "
            "checkpoint's prose instead"
        )
    entries: list[tuple[str, str]] = []
    for raw in lines[start + 1:]:
        stripped = raw.strip()
        if stripped.startswith("#"):
            break
        if not stripped:
            continue
        match = _ENTRY_RE.match(stripped)
        if match is None:
            return [], (
                "the checkpoint's Completed Work block carries "
                f"a line that is not an entry: {stripped!r}. An "
                "entry is '- <Repo> - <the work that landed>'"
            )
        entries.append((match.group(1), match.group(2).strip()))
    if not entries:
        return [], (
            "the checkpoint's Completed Work block names no "
            "entries: it stands empty, and the gather does not "
            "present an empty block as a completed-work record"
        )
    return entries, ""


def parse_receipts(text: str) -> list[str]:
    """One batch file's receipts: its paragraphs (blank-line
    separated blocks), each collapsed to one line of plain
    text for the brief. A block that is only a markdown
    heading is the file's furniture, not a receipt, and is
    passed over; everything else stands, whole — the brief
    is raw material, and trimming a receipt would lose
    material silently."""
    items: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        stripped = block.strip()
        if not stripped:
            continue
        if "\n" not in stripped and stripped.startswith("#"):
            continue
        items.append(" ".join(stripped.split()))
    return items
