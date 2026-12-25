from __future__ import annotations
import re
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)


# The citation grammar's narrow slice, read here
# because gameright-core carries no gameright-doc
# dependency (the statusrows precedent): an item
# covers an issue when its `issue:` field names it,
# or its title/want prose cites it in an "also
# cites #N" clause — the two forms gameright-doc's
# roadmap derivation reads (Item.cited_issues). Any
# other number in prose is a mention, not a
# citation, and is neither collected nor flagged.
_ALSO_CITES_RE = re.compile(r"also\s+(?:cites?|citing)\b", re.IGNORECASE)


_CITE_STEP_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#(\d+)")


_CITE_BROKEN_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#")


_PROSE_FIELDS = ("title", "want")


_BLOCK_INDICATORS = (">", ">-", ">+", "|", "|-", "|+")


def _consume_cites(rest: str) -> list[int]:
    """The #N list an "also cites" clause names,
    consumed from the start of `rest`. A clause whose
    numbers cannot be consumed — none at all, or a
    '#' with no digits once the list ends —
    contributes nothing: naming it is doc roadmap
    check's job (prose_citation_problems), not this
    read's, exactly as the derivation's own collector
    stands."""
    nums: list[int] = []
    pos = 0
    while True:
        m = _CITE_STEP_RE.match(rest, pos)
        if m is None:
            break
        nums.append(int(m.group(1)))
        pos = m.end()
    if not nums or _CITE_BROKEN_RE.match(rest, pos) is not None:
        return []
    return nums


def _prose_citations(text: str) -> list[int]:
    """One prose field's "also cites" numbers, in
    order, each once."""
    out: list[int] = []
    for m in _ALSO_CITES_RE.finditer(text):
        for num in _consume_cites(text[m.end():]):
            if num not in out:
                out.append(num)
    return out


def _field_issues(value: str) -> list[int]:
    """An `issue:` field's numbers: one number or a
    comma-separated list. Malformed parts are
    skipped — naming them is doc roadmap check's
    job, not the reader's, as with the prose
    collector."""
    out: list[int] = []
    for part in value.split(","):
        part = part.strip()
        if part.isdigit() and int(part) >= 1:
            out.append(int(part))
    return out


def _roadmap_items(text: str) -> tuple[list[dict], str]:
    """(items, problem) for one roadmap file's text:
    the items: section's entries as {field: value}
    dicts in file order, values squished to one line
    — folded continuations joined with a space, the
    way the file's own prose folds. The scan is a
    line scan in the subset spirit, like
    _workflow_jobs: the first entry line under
    items: sets the entry level, the entry's fields
    stand one level deeper (the first field may ride
    the entry line), and deeper lines are the current
    field's folded value. A line at no level the scan
    can take is a problem in plain words and no items
    are taken from the file — a drifted shape is
    named, never guessed at."""
    items: list[dict] = []
    in_items = False
    item_indent: int | None = None
    field_indent: int | None = None
    current: dict | None = None
    field: str | None = None

    def take_field(raw_field: str) -> str:
        """Record one `key: value` line on the current
        entry; a problem in plain words, or ""."""
        nonlocal field
        key, sep, value = raw_field.partition(":")
        if not sep or not _yaml_scalar(key):
            return (
                f"the line {raw_field!r} stands inside "
                "an item but is not a field"
            )
        field = _yaml_scalar(key)
        value = value.strip()
        if value in _BLOCK_INDICATORS:
            value = ""
        assert current is not None
        current[field] = value
        return ""

    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if not in_items:
            if indent != 0:
                continue
            key, sep, value = stripped.partition(":")
            if not sep or _yaml_scalar(key) != "items":
                continue
            if value.strip() == "[]":
                return [], ""
            if value.strip():
                return [], (
                    "its items: section does not stand "
                    "as a list of item entries"
                )
            in_items = True
            continue
        if indent == 0:
            break
        if item_indent is None:
            if stripped != "-" and not stripped.startswith("- "):
                return [], (
                    f"the line {stripped!r} stands under "
                    "items: but is not an item entry"
                )
            item_indent = indent
            field_indent = indent + 2
        if indent == item_indent:
            if stripped != "-" and not stripped.startswith("- "):
                return [], (
                    f"the line {stripped!r} stands under "
                    "items: but is not an item entry"
                )
            current = {}
            items.append(current)
            field = None
            rest = stripped[1:].strip()
            if rest:
                problem = take_field(rest)
                if problem:
                    return [], problem
            continue
        if indent == field_indent:
            problem = take_field(stripped)
            if problem:
                return [], problem
            continue
        if indent > field_indent:
            if current is None or field is None:
                return [], (
                    f"the line {stripped!r} stands inside "
                    "the items: section but inside no field"
                )
            current[field] = (
                current[field] + " " + stripped
            ).strip()
            continue
        return [], (
            f"the line {stripped!r} stands inside the "
            "items: section at no level the read can take"
        )
    if not in_items:
        return [], "the file declares no items: section"
    for item in items:
        for key in item:
            item[key] = _yaml_scalar(" ".join(item[key].split()))
    return items, ""
