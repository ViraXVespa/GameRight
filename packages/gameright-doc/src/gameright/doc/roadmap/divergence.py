from __future__ import annotations
from .derive import Derivation
from .model import Roadmap


def _stored_divergence(
    d: Derivation | None, stored_rm: Roadmap | None
) -> list[tuple[str, str, str]]:
    """The render's divergence ledger: (item id, stored status,
    derived status) for every item whose state the render is
    about to publish from the board while the source keeps
    storing the old one (#613). Empty when the derivation did
    not run or nothing diverged — the two cases the render's
    output already names through the derivation line."""
    if d is None or stored_rm is None or not d.live:
        return []
    out: list[tuple[str, str, str]] = []
    for iid in d.changed:
        stored_it = stored_rm.item_by_id(iid)
        derived_it = d.rm.item_by_id(iid)
        if stored_it is not None and derived_it is not None:
            out.append((iid, stored_it.status, derived_it.status))
    return out


def _derived_divergence(
    d: Derivation | None, stored_rm: Roadmap | None
) -> list[tuple[str, str, str, str]]:
    """The stated ledger (#757): (item id, stored status,
    the board's derived status, the stated evidence) for
    every item standing ahead of the board on its `ahead:`
    mark. The companion to `_stored_divergence`, and kept
    apart from it everywhere the two are reported: that
    ledger's divergence is a lag the sync bridge remedies,
    this one's is standing and named — the item's stored
    status IS its published state, resting on the evidence
    the mark names. Empty under the same conditions as the
    divergence ledger (no derivation, no read, none ahead)."""
    if d is None or stored_rm is None or not d.live:
        return []
    out: list[tuple[str, str, str, str]] = []
    for iid, board in d.derived:
        stored_it = stored_rm.item_by_id(iid)
        if stored_it is not None:
            out.append((iid, stored_it.status, board, stored_it.ahead))
    return out


def _derived_lines(
    entries: list[tuple[str, str, str, str]],
) -> list[str]:
    """One report line per stated item: both states and
    the stated evidence itself, so what the state
    rests on is printed wherever the class is named."""
    return [
        f"- item {iid}: stored '{old}' stands ahead of the "
        f"board's derived '{new}' on its stated evidence: {text}"
        for iid, old, new, text in entries
    ]
