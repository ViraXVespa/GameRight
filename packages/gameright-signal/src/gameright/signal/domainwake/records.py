from __future__ import annotations
import json


#: The wake channel: the occasioning writes fire it
#: in their own transactions, and the listener stands
#: on it — the chain's one channel for this surface,
#: beside the state channel and the claims channel.
WAKE_CHANNEL = "gameright_wake"


#: The classes, as the schema's CHECK names them.
KIND_BLOCKER_CARD = "blocker-card"


KIND_OUTSIDE_PR = "outside-pr"


KIND_WORKER_STOPPED = "worker-stopped"


KIND_SEAT_UNREFILLED = "seat-unrefilled"


KIND_GROUPING_DISCHARGED = "grouping-discharged"


KIND_STANDING_CONDITION = "standing-condition"


KINDS = (
    KIND_BLOCKER_CARD,
    KIND_OUTSIDE_PR,
    KIND_WORKER_STOPPED,
    KIND_SEAT_UNREFILLED,
    KIND_GROUPING_DISCHARGED,
    KIND_STANDING_CONDITION,
)


#: The dispositions a row can end in.
DISPOSITIONS = ("acted", "no-act")


#: The board's priority vocabulary the blocker class
#: carries: the card names ``priority:high`` — signal
#: lost stands there by the standing rule — and
#: ``priority:critical`` stands beside it in the
#: layer's own vocabulary (the refill's
#: PRIORITY_LABELS in domainconsume names the pair
#: for its draw; the pair is the board's, and each
#: surface states it where it judges by it).
PRIORITY_LABELS = ("priority:high", "priority:critical")


class WakeRefusal(ValueError):
    """A wake act that cannot stand, in plain words:
    a disposition over a row that stands disposed
    already, a no-act carrying no reason, a row the
    table does not hold. The act names what it cannot
    do rather than half-doing it."""


def wake_payload(wake_id: int, key: str) -> str:
    """The wake channel's NOTIFY payload: the domain
    layer's key form — the table, the row's id, and
    the row's natural name. A key, never the record:
    a woken listener re-reads the row."""
    from ..domainwrite import domain_payload

    return domain_payload("wake_entries", wake_id, key)


def record_wake(db, kind: str, subject: str, *,
                issue_id: int | None = None,
                pull_request_id: int | None = None,
                worker_id: int | None = None,
                relay_id: int | None = None,
                refs: dict | None = None) -> int:
    """One wake row, written inside the caller's
    transaction — the occasioning write's own act, so
    the row and the write that occasioned it stand or
    fall together. Commits nothing and fires nothing
    itself: the caller fires :func:`wake_payload` on
    :data:`WAKE_CHANNEL` through its own notice
    discipline, inside the same transaction, so the
    wake is delivered at the commit that lands the
    row — never before it, and never for a write that
    rolled back. Returns the row's id."""
    row = db.execute(
        "INSERT INTO wake_entries"
        " (kind, subject, issue_id, pull_request_id,"
        " worker_id, relay_id, refs)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (str(kind), str(subject),
         issue_id, pull_request_id, worker_id, relay_id,
         json.dumps(refs or {}, sort_keys=True)),
    ).fetchone()
    return int(row[0])
