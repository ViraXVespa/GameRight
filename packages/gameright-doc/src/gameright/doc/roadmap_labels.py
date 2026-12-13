"""The label layer of ``gameright doc roadmap`` (#465).

The board derivation (#260) reads a cited item's progress off
its issues' open/closed states. DepthDriver's issue organization
adds a second, orthogonal read: the taxonomy labels the issues
themselves carry — the agreement families ``desk:<name>`` (who
owns the work; the label is the SOURCE of ownership, rendered
never derived) and ``state:<name>`` (buildable / gated /
in-flight / standing), plus the resource family
``needs:<name>`` (below). The area axis is NOT a label family
any more: ``lane:`` retired under Vira's adoption ruling
(2026-12-13) in favour of the derived row (see
``roadmap_rows``), and this module does not read it. This
module is the pure half of the label read: given one item's
cited issues' label sets, its board-derived state and its
``needs:`` field, it computes the item's labels, its resource
markers, its triage state and the reconciliation lines the
drift read reports. It does no I/O and imports nothing from
the roadmap module, so the rules can be tested — and read —
on their own.

**Resource markers.** The ``needs:`` LABEL family on issues
(today only ``needs:gpu``) is a different object from the
item's ``needs:`` FIELD in the roadmap source (which names
the item's gate): the field lives in the yaml, the labels
live on GitHub, and the two share only the word — code and
docs keep them apart by always saying which is meant.
Resource families do not follow the agreement rule: a marker
is a UNION over the item's cited issues — if any part of the
work needs the GPU, the item's work queues on the GPU — so
there is no dispute and no missing-family report for them;
partial marking is not a conflict.

**Agreement.** A family speaks for an item when the cited issues
that carry the family agree on one value; that value is the
item's. Cited issues that carry two different values make the
family DISPUTED: the item carries no value for it, and the
disagreement is reported — never silently resolved by picking
one. A cited issue that lacks a family its siblings carry does
not block the agreement; the gap is reported by the drift read
instead (a partially labelled citation is a labelling debt, not
a contradiction).

**Precedence — the display (triage) state of a cited item.**
First match wins, and the order is deliberate:

1. **done** — every cited issue closed. The board outranks
   every label: work that has finished is finished, and a
   ``state:`` label still standing on it is drift (the gate
   label outlived the work), reported by the drift read.
2. **gated** — the agreed ``state:`` is ``gated``. The gate
   outranks the open-board states below it: a gated item whose
   issues all stand open is gated, not merely planned. The
   gate is named by the item's ``needs:``.
3. **standing** — the agreed ``state:`` is ``standing``:
   ongoing work that does not march toward done.
4. **in-progress** — the agreed ``state:`` is ``in-flight``
   (work has started, even if no cited issue has closed yet),
   or the board derives in-progress (some cited issue closed).
5. **buildable** — the agreed ``state:`` is ``buildable``:
   planned, unblocked, ready to pick up.
6. The board's own word — **planned** (or the stored
   ``pending-verification``, which the board never derives).

Only the triage/display word follows this precedence. The
item's progress state — the one counts, percentages and the
badge stand on — still derives from the board alone (#260),
so the status packet's mirrored reader and this module cannot
disagree about progress.
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field

# The agreement families the derivation reads off cited
# issues, in the order surfaces name them. This tuple is the
# ONE declaration of the family set — the derivation, the
# triage renderer, the drift read and the CLI's --triage
# choices all read it from here, so a family joins or leaves
# by editing this line alone (plus the regenerated catalog
# surfaces). (`lane:` stood here until the adoption ruling
# retired it for the derived row; the machinery did not
# change — the declaration did, which is the point of it.)
FAMILIES = ("desk", "state")

# The resource families: `needs:` labels on issues are
# resource markers, unioned over an item's cited issues (see
# the module docstring). Declared apart from FAMILIES because
# their semantics differ — no agreement, no dispute — but
# data-driven the same way: a second resource family joins
# by naming it here. NOT the item's `needs:` field (the
# gate's name, in the source): label family and field share
# a word, never a meaning.
RESOURCE_FAMILIES = ("needs",)

# DD's state vocabulary. Other `state:` values are read as
# labels like any other (they agree or dispute), but only these
# steer the triage state.
STATE_GATED = "gated"
STATE_STANDING = "standing"
STATE_IN_FLIGHT = "in-flight"
STATE_BUILDABLE = "buildable"

# The order a triage reader works the state family in: what
# blocks, what can start, what is moving, what stands, what
# waits, what is finished.
TRIAGE_STATE_ORDER = (
    "gated", "buildable", "in-progress", "standing", "planned",
    "pending-verification", "done",
)


@dataclass
class ItemLabels:
    """One cited item's label layer, derived live: the agreed
    value per family, keyed by family name (absent when the
    family is absent or disputed), the disputed families with
    their rival values, the cited issues missing a family
    their siblings carry, the resource markers (per resource
    family, the union of values over the cited issues), the
    item's triage state, and its gate (the item's ``needs:``
    FIELD when gated).

    The values live in a dict keyed by the names in FAMILIES,
    deliberately not one field per family: a new family joins
    by naming it in FAMILIES alone — the machinery below is
    written against the dict and needs no per-family code."""

    values: dict[str, str] = dc_field(default_factory=dict)
    disputed: dict[str, tuple[str, ...]] = dc_field(default_factory=dict)
    missing: dict[str, tuple[int, ...]] = dc_field(default_factory=dict)
    resources: dict[str, tuple[str, ...]] = dc_field(default_factory=dict)
    triage_state: str = "planned"
    gate: str = ""

    def value(self, family: str) -> str | None:
        return self.values.get(family)


def family_values(label_sets: list[set[str]], family: str) -> set[str]:
    """The distinct values one family takes across a citation's
    label sets."""
    prefix = f"{family}:"
    out: set[str] = set()
    for labels in label_sets:
        for name in labels:
            if name.startswith(prefix) and len(name) > len(prefix):
                out.add(name[len(prefix):])
    return out


def taxonomy_labels(labels: set[str]) -> list[tuple[str, str]]:
    """An issue's taxonomy labels as (family, value) pairs —
    the agreement families in FAMILIES order, then the
    resource families, values sorted within each."""
    out: list[tuple[str, str]] = []
    for family in FAMILIES + RESOURCE_FAMILIES:
        prefix = f"{family}:"
        for name in sorted(labels):
            if name.startswith(prefix) and len(name) > len(prefix):
                out.append((family, name[len(prefix):]))
    return out


def triage_state(board_state: str, state_label: str | None) -> str:
    """A cited item's display state, by the precedence in this
    module's docstring: done (the board) first, then the agreed
    `state:` label's claim, then the board's open states."""
    if board_state == "done":
        return "done"
    if state_label == STATE_GATED:
        return "gated"
    if state_label == STATE_STANDING:
        return "standing"
    if state_label == STATE_IN_FLIGHT or board_state == "in-progress":
        return "in-progress"
    if state_label == STATE_BUILDABLE:
        return "buildable"
    return board_state


def item_labels(
    label_sets: list[set[str]],
    cited: list[int],
    board_state: str,
    needs: str,
) -> ItemLabels:
    """One item's label layer from its cited issues' label sets
    (aligned with ``cited``), its board-derived state and its
    ``needs:`` FIELD. Agreement, dispute and missing are
    computed per agreement family; resource markers are
    unioned per resource family; the triage state follows the
    precedence."""
    out = ItemLabels()
    for family in FAMILIES:
        values = family_values(label_sets, family)
        if len(values) > 1:
            out.disputed[family] = tuple(sorted(values))
            continue
        lacking = tuple(
            num for num, labels in zip(cited, label_sets)
            if not any(name.startswith(f"{family}:") for name in labels)
        )
        if values and lacking:
            out.missing[family] = lacking
        if values:
            out.values[family] = next(iter(values))
    for family in RESOURCE_FAMILIES:
        union = family_values(label_sets, family)
        if union:
            out.resources[family] = tuple(sorted(union))
    out.triage_state = triage_state(board_state, out.value("state"))
    if out.value("state") == STATE_GATED:
        out.gate = needs
    return out


def reconciliation_lines(
    item_id: str,
    cited: list[int],
    label_sets: list[set[str]],
    board_state: str,
    labels: ItemLabels,
) -> list[str]:
    """The drift lines one item's label layer earns: families
    its cited issues disagree on, cited issues missing a family
    their siblings carry, and `state:` labels the board's own
    derivation contradicts. Plain words, one line per fact,
    each naming the remedy the way the drift read's lines do."""
    out: list[str] = []
    by_num = dict(zip(cited, label_sets))
    for family in FAMILIES:
        if family in labels.disputed:
            holders = [
                f"#{num} carries {family}:{value}"
                for num in cited
                for value in sorted(
                    v for v in labels.disputed[family]
                    if f"{family}:{v}" in by_num[num]
                )
            ]
            out.append(
                f"item {item_id}'s cited issues disagree on "
                f"{family}: — {' and '.join(holders)}; the item "
                f"carries no {family} until its issues agree — "
                "relabel the issues so they name one "
                f"{family}, or accept the dispute"
            )
        elif family in labels.missing:
            agreed = labels.value(family)
            names = ", ".join(f"#{n}" for n in labels.missing[family])
            out.append(
                f"issue {names} carries no {family}: label, but "
                f"item {item_id}'s other cited issues carry "
                f"{family}:{agreed} — label the issue so the "
                f"item's {family} reads whole, or drop "
                f"{family}:{agreed} from the others"
            )
    state_label = labels.value("state")
    if state_label and board_state == "done":
        out.append(
            f"item {item_id} derives done from its cited issues, "
            f"but they carry state:{state_label} — the state "
            "label outlived the work; drop the label, or reopen "
            "the work"
        )
    if state_label == STATE_GATED and not labels.gate:
        out.append(
            f"item {item_id} is gated — its cited issues carry "
            "state:gated — but the item names no gate: add a "
            "`needs:` saying what it waits on"
        )
    if state_label == STATE_BUILDABLE and board_state == "in-progress":
        out.append(
            f"item {item_id} derives in-progress, but its cited "
            "issues carry state:buildable — the work has "
            "started; relabel state:in-flight, or drop the label"
        )
    return out
