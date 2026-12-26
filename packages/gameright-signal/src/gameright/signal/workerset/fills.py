from __future__ import annotations
from dataclasses import dataclass, field
from .vocabulary import Divergence, GRACE_SECONDS, OUT_OF_ORDER_FILL
from .reported import _fingerprint


@dataclass
class DeclaredOrder:
    """One desk's declared standing order, in GR #1325's
    queue-data shape as staged for this comparison: the
    desk, and its next items in declared order, head first.
    (The queue data's own standing form is #1325/#1187's
    build; this is the shape the comparison reads, staged
    until that data stands.)"""

    desk: str
    items: list[str] = field(default_factory=list)


@dataclass
class Fill:
    """One seat fill: the desk whose seat was filled, the
    item the fill took, the reason standing on the record
    for it (empty where none stands), and its moment."""

    desk: str
    item: str
    reason: str = ""
    at: float = 0.0

    def record_dict(self) -> dict:
        return {
            "desk": self.desk, "item": self.item,
            "reason": self.reason, "at": self.at,
        }


def compare_fills(orders: list[DeclaredOrder], fills: list[Fill],
                  now: float, grace: float = GRACE_SECONDS
                  ) -> list[Divergence]:
    """The fill comparison, pure, over staged inputs: each
    desk's fills in their moment's order, read against its
    declared order as the fills consume it. A fill of the
    standing head is in order and consumes it. A fill of
    anything else deviates: with its reason on the record it
    stands explained and consumes its item without flagging;
    without one it flags, and consumes its item all the same
    — the seat did take it, and the order's remainder is
    what it is. A fill of an item the order never declared
    deviates by construction. The grace is the family's own:
    a fill younger than it may still be acquiring its reason
    on the record, and does not flag yet."""
    remaining: dict[str, list[str]] = {
        order.desk: list(order.items) for order in orders}
    divergences: list[Divergence] = []
    for fill in sorted(fills, key=lambda f: f.at):
        queue = remaining.setdefault(fill.desk, [])
        expected = queue[0] if queue else ""
        if fill.item == expected and expected:
            queue.pop(0)
            continue
        if fill.item in queue:
            queue.remove(fill.item)
        if fill.reason:
            continue  # the deviation stands explained on the record
        if fill.at and now - fill.at < grace:
            continue  # its reason may still be landing
        evidence = {
            "fill": fill.record_dict(),
            "expected": expected or None,
            "declared_remaining": list(queue),
        }
        divergences.append(Divergence(
            form=OUT_OF_ORDER_FILL, canonical=fill.item, desk=fill.desk,
            detail=(f"seat fill at desk {fill.desk} took {fill.item} "
                    f"out of order — the declared head stood "
                    f"{expected or 'nothing (the declared order is spent)'}"
                    f" — with no reason on the record"),
            evidence=evidence,
            fingerprint=_fingerprint(OUT_OF_ORDER_FILL, evidence),
            by_fill=True,
        ))
    return divergences


def flag_key(divergence: Divergence) -> str:
    """One flag episode's identity in the latch record: the
    seat's canonical id and the divergence's class — or, for
    a desk-scale divergence, the desk's name; for a fill,
    the desk and the filled item."""
    if divergence.by_fill:
        return f"fill:{divergence.desk}:{divergence.canonical}:" \
               f"{divergence.form}"
    if divergence.by_desk:
        return f"desk:{divergence.canonical}:{divergence.form}"
    if divergence.by_reported:
        return f"reported:{divergence.desk}:{divergence.canonical}:" \
               f"{divergence.form}"
    return f"worker:{divergence.canonical}:{divergence.form}"
