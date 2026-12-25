from __future__ import annotations
import re
from collections.abc import Iterator
from pathlib import Path
from gameright.core.doclayout import tree_path, under
from .status import _index_vocabulary, _status_header


def _status_table_rows(
    text: str,
) -> Iterator[tuple[list[str], list[str] | None, int] | None]:
    """The one scan of an index's tables both Status readers
    share (issue #322). Each event is (header cells, row cells,
    Status column): a header row — one whose cells name a Status
    column — yields its cells with row cells None, a body row
    yields under the header in force, and a non-table line
    closes the table in force with a None event, so a reader
    tracking its own governing header sees the block boundary.
    The |---|---| separator row is skipped."""
    header: list[str] | None = None
    status_col: int | None = None
    in_table = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                yield None
                in_table = False
            header = None
            status_col = None
            continue
        in_table = True
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-: ") for cell in cells):
            continue  # the |---|---| separator row
        found = [i for i, cell in enumerate(cells) if cell.casefold() == "status"]
        if found:
            header = cells
            status_col = found[0]
            yield header, None, status_col
            continue
        if header is not None and status_col is not None and len(cells) > status_col:
            yield header, cells, status_col


def _index_status_rows(text: str) -> list[tuple[str, str]]:
    """(doc, status) pairs from an index's tables that carry a
    Status column: every body row's Status cell, verbatim."""
    rows: list[tuple[str, str]] = []
    for event in _status_table_rows(text):
        if event is None:
            continue
        _header, cells, status_col = event
        if cells is not None:
            rows.append((cells[0], cells[status_col].strip("` ")))
    return rows


def _status_vocabulary_problems(
    root: Path, docs: list[str], referenced: set[str]
) -> tuple[list[str], list[str]]:
    """(problems, notes): the routed docs' Status headers and the
    indexes' Status columns against the vocabularies the indexes
    declare (issue #178). An axis with surfaces but no declaration
    earns a note, not a judgement. The protocol index itself is
    not Status-line-checked: it is the declaring document, and
    its own standing is its table."""
    problems: list[str] = []
    notes: list[str] = []
    kinds, design_lifecycle = _index_vocabulary(tree_path(root, 'design') / "README.md")
    _, protocol_lifecycle = _index_vocabulary(tree_path(root, 'protocol') / "README.md")

    def read(rel: str) -> str:
        return (root / rel).read_text(encoding="utf-8-sig", errors="replace")

    if kinds:
        for rel in docs:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status header — design/README.md declares "
                    f"the kind vocabulary ({', '.join(kinds)}), and a "
                    "routed design doc names its kind in its Status header"
                )
            elif value not in kinds:
                problems.append(
                    f"{rel}: Status header names kind '{value}', which "
                    "design/README.md does not declare (declared kinds: "
                    f"{', '.join(kinds)})"
                )
    elif docs:
        notes.append(
            "load-graph: design/README.md declares no kind vocabulary "
            "in a status key — the design docs' Status headers are "
            "not judged"
        )

    for index_rel, lifecycle in (
        ("design/README.md", design_lifecycle),
        ("protocol/README.md", protocol_lifecycle),
    ):
        if not (root / index_rel).is_file():
            continue
        rows = _index_status_rows(read(index_rel))
        if lifecycle:
            for doc, value in rows:
                if not value:
                    problems.append(
                        f"{index_rel}: the row for {doc} names no lifecycle "
                        "status (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
                elif value not in lifecycle:
                    problems.append(
                        f"{index_rel}: the row for {doc} carries lifecycle "
                        f"status '{value}', which the index's status key "
                        "does not declare (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
        elif rows:
            notes.append(
                f"load-graph: {index_rel} declares no lifecycle vocabulary "
                "in a status key — its Status column is not judged"
            )

    routed_protocol = sorted(
        rel
        for rel in referenced
        if rel.startswith("protocol/")
        and rel != "protocol/README.md"
        and (root / rel).is_file()
    )
    if protocol_lifecycle:
        for rel in routed_protocol:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status line — protocol/README.md declares "
                    f"the lifecycle vocabulary "
                    f"({', '.join(protocol_lifecycle)}), and a routed "
                    "protocol doc repeats its lifecycle in its Status line"
                )
            elif value not in protocol_lifecycle:
                problems.append(
                    f"{rel}: Status line names lifecycle '{value}', which "
                    "protocol/README.md does not declare (declared "
                    f"lifecycle: {', '.join(protocol_lifecycle)})"
                )
    elif routed_protocol:
        notes.append(
            "load-graph: protocol/README.md declares no lifecycle "
            "vocabulary in a status key — the routed protocol docs' "
            "Status lines are not judged"
        )
    return problems, notes


# The trigger-phrase stop words: function words and routing
# boilerplate that carry no topic, so two phrases sharing only
# these do not share a trigger. (The demo's read_when stop set,
# carried over as semantics.)
_TRIGGER_STOP = frozenset(
    {
        "a", "an", "and", "as", "at", "changing", "deciding", "for",
        "from", "in", "into", "is", "not", "of", "on", "or", "the",
        "to", "touching", "vs", "when", "whether", "with", "writing",
        "something", "asked", "user", "named", "live", "rules",
        "notes", "text", "copy", "feature", "system", "internals",
        "chrome", "layout", "flow", "check", "gap", "missing", "bar",
        "scale",
    }
)


_TRIGGER_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)
