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
from gameright.core.doclayout import tree_path, under
from .index import _DATE_RE, _NOT_STARTED_WORDS, _decided_rulings, _declared_vocabulary, _index_lifecycle_rows, _status_line_word


def _status_truth_fails(root: Path) -> list[str]:
    """The status-truthfulness fails: docs declared not-started
    (by an index row, or a protocol doc's own Status line) whose
    bodies carry settled-decision records. No declared
    not-started word, no judgement — an empty list, silently."""
    declarations: dict[str, list[tuple[str, str]]] = {}

    def declare(rel: str, word: str, source: str) -> None:
        declarations.setdefault(rel, []).append((word, source))

    vocabularies: dict[str, set[str]] = {}
    for folder in ("design", "protocol"):
        index = root / folder / "README.md"
        if not index.is_file():
            continue
        text = index.read_text(encoding="utf-8-sig", errors="replace")
        vocabulary = _declared_vocabulary(text)
        vocabularies[folder] = vocabulary
        not_started = vocabulary & _NOT_STARTED_WORDS
        if not not_started:
            continue
        for doc, word in _index_lifecycle_rows(text).items():
            if word in not_started and doc.endswith(".md"):
                declare(doc, word, f"{folder}/README.md index row")

    protocol_vocab = vocabularies.get("protocol") or vocabularies.get("design") or set()
    not_started = protocol_vocab & _NOT_STARTED_WORDS
    protocol_dir = tree_path(root, 'protocol')
    if not_started and protocol_dir.is_dir():
        for path in sorted(protocol_dir.rglob("*.md")):
            rel = _rel(root, path)
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            word = _status_line_word(text, protocol_vocab)
            if word in not_started:
                declare(rel, word, "its Status line")

    fails: list[str] = []
    for rel in sorted(declarations):
        path = root / rel
        if not path.is_file():
            continue  # a dangling row is the index checks' finding, not this one's
        rulings = _decided_rulings(
            path.read_text(encoding="utf-8-sig", errors="replace")
        )
        if not rulings:
            continue
        word, source = declarations[rel][0]
        first = rulings[0]
        date = _DATE_RE.search(first)
        fails.append(
            f"status truthfulness: {rel} is declared {word} "
            f"({source}) but its Decided record carries a settled "
            f"decision dated {date.group(0) if date else ''}: "
            f"{first[:120]} — a doc resting on a ruling is not "
            f"{word}; move its lifecycle on, or the record does "
            "not belong in it"
        )
    return fails


# The two folder indexes the design system prescribes (docs/doc.md):
# design/README.md and protocol/README.md. The routes half of their
# agreement has been checked since the beginning (above); the tables
# themselves were not — a renamed or deleted doc left a dangling row
# every check passed, and a doc added without a row was invisible to
# the index's readers (audit #140, "what neither got right" #2).
# load-graph owns this half because it already reads the routes and
# index surface of the same system.
_INDEX_FOLDERS = ("design", "protocol")


# The exempt buckets, shared with the routes rule above (and with
# the starter's corpus rule): task files belong to the task command,
# refs are per-task evidence, changelog notes belong to the
# changelog scheme — none of them is the folder index's business,
# so no second exemption list is invented here.
_INDEX_EXEMPT_BUCKETS = ("changelog", "code-map-rows.d", "refs", "tasks")


# A path named in an index cell: a foldered path to a file, a bare
# doc filename, or a folder path ending in a slash.
_INDEX_REF_RE = re.compile(
    r"(?:[\w.\-]+/)+[\w.\-]+\.[\w]+"
    r"|[\w.\-]+\.(?:md|yaml|yml)"
    r"|(?:[\w.\-]+/)+"
)


_INDEX_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


def _index_tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    """The markdown tables in a file: (headers, rows) per table."""
    tables: list[list[str]] = []
    block: list[str] = []
    for line in text.splitlines() + [""]:
        if line.lstrip().startswith("|"):
            block.append(line.strip())
        elif block:
            tables.append(block)
            block = []
    out: list[tuple[list[str], list[list[str]]]] = []
    for block in tables:
        rows = [
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in block
        ]
        if len(rows) < 2:
            continue
        headers, body = rows[0], rows[1:]
        if body and all(
            cell and set(cell) <= set("-: ") and "-" in cell for cell in body[0]
        ):
            body = body[1:]
        out.append((headers, body))
    return out


def _index_ref(cell: str) -> str | None:
    """The tree path an index cell names, or None when the cell
    names no single file: prose names nothing, and a wildcard
    (``protocol/*.md``) or placeholder (``design/tasks/<id>.md``)
    is a pattern, not one row's claim on one doc."""
    if "<" in cell or "*" in cell:
        return None
    link = _INDEX_LINK_RE.search(cell)
    if link:
        return link.group(1).strip("` ")
    match = _INDEX_REF_RE.search(cell.replace("`", " "))
    return match.group(0) if match else None


def _index_ref_column(headers: list[str]) -> int | None:
    """Which column of a table names the docs it governs, or None
    when the table is not an index table. The Doc tables (``Doc |
    What it is``, ``Doc | Covers | Status``) govern; the design
    index's topic lookup (``When … | File``) names its docs too, so
    it counts for agreement. The index's other tables — a status
    key, the protocol index's authored/generated classification —
    name vocabulary and provenance, not the folder's docs, and are
    not this check's business."""
    lowered = [header.strip().lower() for header in headers]
    if "doc" in lowered:
        return lowered.index("doc")
    if len(lowered) == 2 and lowered[1] == "file":
        return 1
    return None


def _resolve_index_ref(root: Path, folder: str, ref: str) -> str | None:
    """Resolve an index cell's path to a tree-relative path, or
    None when nothing it names is in the tree. A cell may spell
    its path from the tree root (``design/overview.md``; the
    protocol index's ``AGENTS.md`` row) or from its own folder (a
    bare ``overview.md``); both spellings are tried, root first."""
    candidates = [ref]
    if "/" not in ref.rstrip("/"):
        candidates.append(f"{folder}/{ref}")
    for candidate in candidates:
        target = root / candidate
        if ref.endswith("/"):
            if target.is_dir():
                return candidate.rstrip("/")
        elif target.is_file():
            return candidate
    return None
