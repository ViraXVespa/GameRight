from __future__ import annotations
from ..deliveries import deliver
from ..typedstore import TypedStore
from .planning import PlannedDelivery, plan_deliveries


def _row_key(delivery: PlannedDelivery) -> tuple:
    refs = delivery.refs
    return (delivery.kind, delivery.desk, refs.get("source_key", ""),
            refs.get("issue_ref", ""), refs.get("pr", ""))


def route_board_event(store: TypedStore, event: dict, *,
                      desk_map: dict[str, str], at: float,
                      claim_comment_keys=frozenset(),
                      dependents=None,
                      pr_refs=None) -> tuple[list[int], str]:
    """Plan one board event's deliveries and write them as
    rows in the typed store. Returns the written rows' ids
    and the plan's disposition. A delivery whose row
    already stands undelivered — the same kind, desk,
    source key, and issue or PR — is the same delivery
    fact and writes no second row."""
    planned, disposition = plan_deliveries(
        store, event, desk_map=desk_map,
        claim_comment_keys=claim_comment_keys,
        dependents=dependents, pr_refs=pr_refs)
    written: list[int] = []
    standing: dict[str, list[dict]] = {}
    for delivery in planned:
        if delivery.desk not in standing:
            standing[delivery.desk] = store.undelivered(delivery.desk)
        key = _row_key(delivery)
        if any(_row_key(PlannedDelivery(
                desk=row["desk"], kind=row["kind"], summary=row["summary"],
                refs=row["refs"])) == key
               for row in standing[delivery.desk]):
            continue
        row_id = deliver(store, desk=delivery.desk, kind=delivery.kind,
                         summary=delivery.summary, refs=delivery.refs, at=at)
        written.append(row_id)
        standing[delivery.desk].append(
            {"desk": delivery.desk, "kind": delivery.kind,
             "summary": delivery.summary, "refs": delivery.refs})
    return written, disposition
