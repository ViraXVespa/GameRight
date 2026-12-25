from __future__ import annotations
from .model import Item


def _claimed_by_issue(named: list[Item]) -> dict[int, Item]:
    """Issue number → the item citing it, for every number the
    `issue:` fields name (an item citing several issues claims
    each of them). This is the exclusive tie: the label checks
    reason about the field citation, whose advice is about the
    `issue:` field itself."""
    claimed: dict[int, Item] = {}
    for it in named:
        for num in it.issues:
            claimed[num] = it
    return claimed


def _claimed_by_citation(items: list[Item]) -> dict[int, Item]:
    """Issue number → an item that cites it by ANY shape — the
    `issue:` field or an "also cites" clause. For the questions
    where a prose citation claims an issue exactly as a field
    does: whether a labelled issue is claimed at all (the drift
    read's unclaimed test, sync's import test). A number several
    items also-cite maps to the last of them; the map answers
    "claimed?", not "whose?"."""
    claimed: dict[int, Item] = {}
    for it in items:
        for num in it.cited_issues:
            claimed[num] = it
    return claimed


# ---------------------------------------------------------------------------
# derivation — item state read off the board (#260): a cited item's
# state is computed from its issues' live states at generation
# time; the stored `status:` is the offline fallback and the
# manual items' declared state, never the authority for a cited
# item. The read is the drift read's universe and discipline.
# ---------------------------------------------------------------------------


def _derived_status(states: list[str]) -> str:
    """One cited item's state from its issues' live states: done
    when every cited issue is closed, in-progress when some are
    closed, planned when none is."""
    if states and all(s == "CLOSED" for s in states):
        return "done"
    if any(s == "CLOSED" for s in states):
        return "in-progress"
    return "planned"


# The lifecycle's order, for the ahead comparison (#757): a
# stored status stands ahead of a derived one when it sits
# further along this order.
_STATUS_RANK = {
    "planned": 0,
    "in-progress": 1,
    "pending-verification": 2,
    "done": 3,
}


def _derived(it: Item, board: str) -> bool:
    """Whether a cited item's stored status stands ahead of
    the board's derivation on its `ahead:` stated evidence
    (#757): the item carries the mark with its evidence, the
    stored status sits further along the lifecycle than the
    state its issues derive, and the stored status is not
    `done` — done is the board's word alone, so a stored
    done over an open cited issue is never settled by the
    stated evidence (it stays the divergence, and the conflict
    the sync action names)."""
    if not it.ahead.strip() or it.status == "done":
        return False
    return _STATUS_RANK[it.status] > _STATUS_RANK[board]
