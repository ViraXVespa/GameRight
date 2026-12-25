from __future__ import annotations
from pathlib import Path
from .. import roadmap_labels
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .derive import Derivation
from .model import Item
from .derived_state import _counts


def _issue_suffix(it: Item) -> str:
    return f" — #{it.issue}" if it.issue else ""


def _status_word(d: Derivation, it: Item) -> str:
    """The state word a generation surface prints for an item:
    the label layer's triage state when the item was derived
    live with labels (#465 — a gated item reads gated), else
    the item's progress status. Counts and percentages never
    read this word; they stand on the progress state alone."""
    lab = d.labels.get(it.id)
    if lab is not None:
        return lab.triage_state
    return it.status


def _triage_key(d: Derivation, it: Item, family: str) -> str | None:
    """An item's grouping key under one triage axis: its
    triage state for `state`, its derived row slug for `row`,
    its derived door for `door` (the door its own evidence
    derives; failing that, the first door the declared join
    gives its row — the door its batch reads), its agreed
    label for an agreement family (`desk`) — None when the
    item carries no value there (no labels read, the family
    absent, or the family disputed: disputed items group
    under their own heading, printed by `_do_triage` after
    the families)."""
    if family == "state":
        return _status_word(d, it)
    if family == "row":
        row = d.rows.get(it.id)
        return row.slug if row is not None else None
    if family == "door":
        door = d.doors.get(it.id)
        if door is not None and door.name:
            return door.name
        row = d.rows.get(it.id)
        if row is not None and row.slug and d.join is not None:
            joined = d.join.doors_for(row.slug)
            if joined:
                return joined[0]
        return None
    lab = d.labels.get(it.id)
    if lab is None or family in lab.disputed:
        return None
    return lab.value(family)


def _resource_markers(d: Derivation, it: Item) -> list[str]:
    """An item's resource markers as `needs:<value>` names —
    the issues' `needs:` LABEL family (resource markers),
    unioned over the item's cited issues. Not the item's
    `needs:` FIELD: that one names the item's gate, in the
    source. The two share a word and nothing else; surfaces
    keep them apart by always naming the label family with
    its colon form and the field as the gate."""
    lab = d.labels.get(it.id)
    if lab is None:
        return []
    out: list[str] = []
    for family in roadmap_labels.RESOURCE_FAMILIES:
        out += [f"{family}:{v}" for v in lab.resources.get(family, ())]
    return out


def _batch_qualifier(d: Derivation, members: list[Item]) -> str:
    """A triage group's batch qualifier, derived from its
    member items' resource markers: a batch is GPU-serial —
    its work queues on the single GPU — iff any member item
    carries the `needs:gpu` label marker. Other resource
    markers name themselves."""
    seen: list[str] = []
    for it in members:
        for marker in _resource_markers(d, it):
            if marker not in seen:
                seen.append(marker)
    parts: list[str] = []
    for marker in seen:
        if marker == "needs:gpu":
            parts.append("GPU-serial (a member carries needs:gpu)")
        else:
            parts.append(f"carries {marker}")
    return " — " + "; ".join(parts) if parts else ""


def _row_join_clause(d: Derivation, slug: str) -> str:
    """A row triage header's door clause: the doors the
    declared join gives the row, or the plain statement that
    none governs it — declared doorless, or (a declared join
    standing) no decision yet. Empty when the tree declares
    no join machinery the clause could stand on (no routes
    read): the door axis's own note names that absence."""
    if d.join is None:
        return ""
    joined = d.join.doors_for(slug)
    if joined:
        return f" — door: {', '.join(joined)} (join)"
    if slug in d.join.doorless:
        return (
            " — no door governs this row (declared doorless "
            "in design/routes.yaml)"
        )
    if d.join.declared:
        return (
            " — no door governs this row (no join decision "
            "declared in design/routes.yaml)"
        )
    return " — door join not declared in design/routes.yaml"


def _triage_suffix(d: Derivation, it: Item, family: str) -> str:
    """The qualifiers a triage line carries past its status
    word: the gate (the item's `needs:` FIELD) when gated,
    the derived row with its kind named when the grouping is
    not itself by row, the kind alone when it is, the derived
    door (its kind named) or the row's join door(s), the
    named exception class when the item has neither row nor
    door, and the item's resource markers (the issues'
    `needs:` LABELS)."""
    out = ""
    lab = d.labels.get(it.id)
    if lab is not None and lab.triage_state == "gated":
        out += f" — gate: {lab.gate}" if lab.gate else " — gate: (unnamed)"
    row = d.rows.get(it.id)
    if row is not None:
        if family == "row":
            if row.slug:
                out += f" — {row.kind_name()}"
        elif row.slug:
            out += f" — row: {row.slug} ({row.kind_name()})"
        else:
            out += " — row: (none)"
    door = d.doors.get(it.id)
    if family == "door":
        if door is not None and door.name:
            out += f" — {door.kind_name()} door"
        elif row is not None and row.slug:
            out += " — via the row join"
    else:
        if door is not None and door.name:
            out += f" — door: {door.name} ({door.kind_name()})"
        elif (
            row is not None and row.slug and d.join is not None
            and d.join.doors_for(row.slug)
        ):
            out += (
                f" — door: {', '.join(d.join.doors_for(row.slug))}"
                " (join)"
            )
    if (
        door is not None and door.exception and not door.name
        and not (row is not None and row.slug)
    ):
        out += f" — area: none — {door.exception}"
    markers = _resource_markers(d, it)
    if markers:
        out += " — " + ", ".join(markers)
    return out


def _do_triage(root: Path, d: Derivation, family: str) -> Found:
    """`list --triage <axis>`: every item grouped by one axis
    read off its cited issues (#465) — an agreement label
    family, the triage state, or the derived row — the view
    HQ's backfill and distribution work consumes. Items with
    no value on the axis group under (none); items whose
    family is disputed list separately, with the rival values,
    so a triage reader sees the disagreement instead of a
    silently picked side. Every line names its item's gate,
    row (with its kind — measured or predicted) and resource
    markers, and every group header carries the batch
    qualifier its members' markers derive. When the board was
    not read the layers are empty — every cited item falls
    under (none) — and the derivation note the dispatcher
    appends names the output source-state, UNMEASURED."""
    rm = d.rm
    groups: dict[str, list[Item]] = {}
    disputed: list[Item] = []
    for it in rm.items:
        lab = d.labels.get(it.id)
        if lab is not None and family in lab.disputed:
            disputed.append(it)
            continue
        key = _triage_key(d, it, family)
        groups.setdefault(key or "(none)", []).append(it)
    if family == "state":
        order = {
            name: i
            for i, name in enumerate(roadmap_labels.TRIAGE_STATE_ORDER)
        }
        keys = sorted(groups, key=lambda k: (order.get(k, 99), k))
    else:
        keys = sorted(groups, key=lambda k: (k == "(none)", k))
    done, total = _counts(rm.counted_items())
    lines = [
        f"# roadmap triage by {family} under {root} "
        f"({total} items, {done} done)"
    ]
    for key in keys:
        members = groups[key]
        extra = ""
        if family == "row" and key != "(none)":
            extra = _row_join_clause(d, key)
        lines.append(
            f"{family}: {key} ({len(members)}){extra}"
            f"{_batch_qualifier(d, members)}"
        )
        for it in members:
            lines.append(
                f"  {it.id} — {it.title} ({_status_word(d, it)})"
                f"{_issue_suffix(it)}{_triage_suffix(d, it, family)}"
            )
    if disputed:
        lines.append(f"disputed {family} ({len(disputed)})")
        for it in disputed:
            lab = d.labels[it.id]
            rivals = ", ".join(lab.disputed[family])
            lines.append(
                f"  {it.id} — {it.title} ({_status_word(d, it)})"
                f"{_issue_suffix(it)} — cited issues disagree: {rivals}"
                f"{_triage_suffix(d, it, family)}"
            )
    return _pass(
        lines, items=total, done=done, pen=0, pen_done=0,
    )
