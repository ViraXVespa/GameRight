from __future__ import annotations
from .families import FAMILIES, ItemLabels, STATE_BUILDABLE, STATE_GATED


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
