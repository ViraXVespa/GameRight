from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    boot_budgets,
    boot_max,
    conflicts_with,
    fetch_ban,
    read_routes,
    routes_jobs,
)
from .status import _BACKTICK_RE, _HEADING_RE, _status_key_span
from .bucket import _boot_bucket_fails, _fetch_bucket_fails
from .ref import _conflict_bucket_fails
from .statusproblems import _status_table_rows


def _bucket_fails(root: Path, data: dict) -> tuple[list[str], int]:
    """(fails, declared bucket count) for the routes buckets.

    Each accessor reports a broken declaration as a problem; a
    problem is a fail here — the declaration is the input the
    verdict stands on, so it is never silently defaulted past.
    """
    fails: list[str] = []
    declared = 0
    conflicts, problem = conflicts_with(root)
    if problem:
        fails.append(problem)
    elif conflicts is not None:
        declared += 1
        fails.extend(_conflict_bucket_fails(data, conflicts))
    boot_entries, problem = boot_max(root)
    if problem:
        fails.append(problem)
    budgets, problem = boot_budgets(root)
    if problem:
        fails.append(problem)
    if boot_entries is not None:
        declared += 1
    if budgets is not None:
        declared += 1
    if boot_entries is not None or budgets is not None:
        fails.extend(_boot_bucket_fails(root, data, boot_entries, budgets))
    bans, problem = fetch_ban(root)
    if problem:
        fails.append(problem)
    elif bans is not None:
        declared += 1
        fails.extend(_fetch_bucket_fails(root, bans))
    return fails, declared


# The closed lexicon of not-started spellings: a declared
# lifecycle word in this set is the vocabulary's not-started
# state. Deliberately tight — words that can mean merely
# unfinished-but-underway (draft, wip) are not in it, because a
# doc in build may honestly carry rulings; these cannot.
_NOT_STARTED_WORDS = frozenset(
    {"open", "not started", "not-started", "unstarted", "queued"}
)


_DECIDED_HEADING_RE = re.compile(r"^(#{1,6})\s+Decided\b", re.I)


_STATUS_LINE_RE = re.compile(r"^Status:\s*(.+?)\s*$")


_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


_PLACEHOLDER_RE = re.compile(r"<[^>]+>")


_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")


def _norm_word(text: str) -> str:
    """A lifecycle word normalised for comparison: lowercased,
    punctuation at the edges stripped, whitespace collapsed."""
    word = re.sub(r"\s+", " ", text.strip().lower())
    return word.strip("`'\".,;:()[]")


def _status_key_section(text: str) -> str:
    """The index's Status key section: from its heading to the
    next heading of the same or higher level. An index with no
    such heading declares no vocabulary this check can find.
    The section is located by _status_key_span, the locator the
    vocabulary check's paragraph reader also uses (issue #322)."""
    span = _status_key_span(text)
    if span is None:
        return ""
    start, end = span
    return "\n".join(text.splitlines()[start:end])


def _declared_vocabulary(index_text: str) -> set[str]:
    """The closed lifecycle vocabulary an index declares: the
    backticked words of its Status key. The key also names the
    kind axis's words; they are collected too and simply never
    intersect the not-started lexicon or a Status column value
    this check judges — the axes stay separate by construction,
    since only a lifecycle column / protocol Status line is ever
    compared against the set."""
    section = _status_key_section(index_text)
    return {_norm_word(word) for word in _BACKTICK_RE.findall(section)} - {""}


def _index_lifecycle_rows(index_text: str) -> dict[str, str]:
    """Doc -> lifecycle word from an index's Doc | ... | Status
    tables. Only rows whose Status cell is a single declared
    shape are returned; the caller intersects with the declared
    vocabulary, so a drifted cell is never judged here. The rows
    come from _status_table_rows, the scan the vocabulary check's
    row reader also uses (issue #322). The governing header is
    the last one that named a Doc column beside its Status
    column: a header-shaped row inside a table's body (a body
    row whose Status cell reads "status", say) re-aims the scan
    but does not re-aim this reading, and the scan's None marker
    ends the table in force."""
    rows: dict[str, str] = {}
    governing: tuple[int, int] | None = None
    for event in _status_table_rows(index_text):
        if event is None:
            governing = None
            continue
        header, cells, status_col = event
        lowered = [cell.lower() for cell in header]
        if "doc" in lowered:
            governing = (lowered.index("doc"), status_col)
        if cells is None or governing is None:
            continue
        doc_col, status_col = governing
        if len(cells) > max(doc_col, status_col) and not set(cells[doc_col]) <= set("-: "):
            doc = cells[doc_col].strip("`").strip()
            rows[doc] = _norm_word(cells[status_col])
    return rows


def _status_line_word(text: str, vocabulary: set[str]) -> str | None:
    """The lifecycle word a protocol doc's own Status line
    carries, or None: the longest declared word the line's value
    starts with (``open — decided by …``), searched in the doc's
    head where the prescribed shape puts the line."""
    for line in text.splitlines()[:12]:
        match = _STATUS_LINE_RE.match(line)
        if not match:
            continue
        value = _norm_word(match.group(1))
        best = None
        for word in vocabulary:
            if value == word or value.startswith(word + " ") or value.startswith(word + "—") or value.startswith(word + ","):
                if best is None or len(word) > len(best):
                    best = word
        return best
    return None


def _decided_rulings(text: str) -> list[str]:
    """The settled-decision records a doc carries: dated,
    placeholder-free list entries under a ``## Decided``
    heading, as the entry texts (the date included)."""
    lines = text.splitlines()
    rulings: list[str] = []
    i = 0
    while i < len(lines):
        heading = _DECIDED_HEADING_RE.match(lines[i])
        if not heading:
            i += 1
            continue
        level = len(heading.group(1))
        i += 1
        while i < len(lines):
            inner = _HEADING_RE.match(lines[i])
            if inner and len(inner.group(1)) <= level:
                break
            item = _LIST_ITEM_RE.match(lines[i])
            if item:
                entry = item.group(1)
                if _DATE_RE.search(entry) and not _PLACEHOLDER_RE.search(entry):
                    rulings.append(entry)
            i += 1
    return rulings
