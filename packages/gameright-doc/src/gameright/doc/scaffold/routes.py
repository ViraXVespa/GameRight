from __future__ import annotations
from .names import ROUTES_REL, _Refused


# ---------------------------------------------------------------------------
# the routes edit — a block entry appended to the doors / gates section
# ---------------------------------------------------------------------------


def _section_insert_at(lines: list[str], key: str) -> int | None:
    """Where a new entry for the top-level ``key:`` block goes.

    The line index just past the block's last entry line, or
    None when the file has no such block. Entries are the
    block's indented, non-blank lines; trailing blanks and
    top-level comments belong to whatever follows, so the new
    entry lands before them. A ``key:`` carrying an inline
    value (``doors: {}``) is not a block the scaffold extends —
    that shape is the caller's to rewrite first."""
    head = None
    for i, line in enumerate(lines):
        if line.strip() == f"{key}:" and not line.startswith((" ", "\t")):
            head = i
            break
        if line.startswith(f"{key}:") and not line.startswith((" ", "\t")):
            return -1  # an inline value, not a block
    if head is None:
        return None
    at = head + 1
    for i in range(head + 1, len(lines)):
        line = lines[i]
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            at = i + 1
            continue
        break  # the next top-level entry or comment ends the block
    return at


def _routes_with_entry(text: str, key: str, entry_lines: list[str], rel: str) -> str:
    lines = text.split("\n")
    at = _section_insert_at(lines, key)
    if at is None:
        raise _Refused(
            f"{ROUTES_REL} has no {key}: section to add the entry to; "
            f"add one (the starter's skeleton carries one), or route "
            f"{rel} by hand."
        )
    if at < 0:
        raise _Refused(
            f"{ROUTES_REL} declares {key}: as an inline value, not a "
            "block; rewrite it as a block mapping (the starter's "
            "shape) before scaffolding into it."
        )
    return "\n".join(lines[:at] + entry_lines + lines[at:])
