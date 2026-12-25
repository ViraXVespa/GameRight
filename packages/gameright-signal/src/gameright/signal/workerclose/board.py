from __future__ import annotations
from ..envelope import Event, make_event


#: The derivation's marks on the events it builds.
PROVENANCE = "derived"


INGRESS = "reconciler"


#: Board states that derive a closing, in the board's own
#: words (an issue's CLOSED, a pull request's MERGED or
#: CLOSED).
CLOSING_STATES = frozenset({"CLOSED", "MERGED"})


def open_candidates(record: dict) -> list[dict]:
    """The closing derivation's candidates in a standing
    state record (the fold's served form): one entry per
    open, item-keyed, non-job lifecycle of a desk worker,
    carrying the desk, the worker, the item's key, repo,
    number and kind, and the lifecycle's start moment."""
    items = record.get("items") or {}
    workers = record.get("workers") or {}
    if isinstance(workers, dict):
        workers = workers.values()
    candidates: list[dict] = []
    for worker in workers:
        if not worker.get("open") or worker.get("jobHolder"):
            continue
        for key, lifecycle in (worker.get("lifecycles") or {}).items():
            if not key or lifecycle.get("last") != "worker started":
                continue
            item = items.get(key)
            if item is None or item.get("kind") == "job":
                continue
            candidates.append({
                "desk": worker.get("desk") or "",
                "worker": worker.get("name") or "",
                "item": key,
                "repo": item.get("repo") or "",
                "number": item.get("number"),
                "kind": item.get("kind") or "",
                "started_at": lifecycle.get("startedAt"),
            })
    return candidates


def closing_event(candidate: dict, board_state: str, now: float) -> Event:
    """One derived ``worker.finished`` closing a candidate's
    lifecycle: the finish that was never emitted, derived
    from the board's own showing."""
    desk = candidate["desk"]
    worker = candidate["worker"]
    item = candidate["item"]
    return make_event(
        "worker.finished",
        occurred_at=now,
        observed_at=now,
        provenance=PROVENANCE,
        source_key=(f"worker-close:{desk}:{worker}:{item}:"
                    f"{candidate.get('started_at')}"),
        source_record={"worker": worker, "desk": desk,
                       "issue_ref": item,
                       "board_state": board_state,
                       "form": "closing derivation — the board "
                               "shows the work finished and no "
                               "finish was emitted (GR #1419)"},
        ingress=INGRESS,
        sub_contact=desk,
        worker=worker,
        refs={"issue_ref": item, "derivation": "worker-close",
              "board_state": board_state},
        summary=(f"Worker {worker} closed by derivation on "
                 f"{item}: the board shows the work finished "
                 f"({board_state.lower()}) and no finish was "
                 f"emitted."),
    )


def derive_closings(record: dict, state_of, now: float) -> list[Event]:
    """The cycle's closing events for a standing record:
    every candidate whose item ``state_of`` reads closed or
    merged on the board. ``state_of(repo, number, kind)``
    returns the board's state word, or None where the read
    cannot name one — an unnamed state derives nothing."""
    events: list[Event] = []
    for candidate in open_candidates(record):
        state = state_of(candidate["repo"], candidate["number"],
                         candidate["kind"])
        if state in CLOSING_STATES:
            events.append(closing_event(candidate, state, now))
    return events
