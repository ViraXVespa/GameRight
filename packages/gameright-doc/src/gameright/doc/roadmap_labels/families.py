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
