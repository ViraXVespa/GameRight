"""The orchestrator's wake surface (GR #1855): the
rows are the record, the NOTIFY is the wake.

The Author's question (2026-12-22): "And how would
you do that if nothing wakes you for a read when
something changes?" Main's job is orchestration via
triage, and the cure is the design's own principle
applied to its orchestrator — the writes themselves
wake main, through the chain's NOTIFY fabric, with
no timed poll added anywhere. The correction on the
card's face governs the form: the wake rows were
never the wake. They are the record — the
disposition ledger each wake ends in, acted or named
as no-act. **The wake is the NOTIFY**, on this
module's channel (:data:`WAKE_CHANNEL`), fired by
the occasioning write inside its own transaction —
delivered at commit, never before — and main's
consumption of it is a listener, not a detector: a
standing subscription that hands the event to main
on its arrival, the shape the relay (GR #1821)
already proves.

**The classes** — one row per event of the classes
main's job turns on, each row carrying what main
needs to act without a second read (the card or PR,
the surface that entered it, the instant it landed):

- ``blocker-card`` — a card entered carrying the
  board's priority vocabulary (``priority:high``,
  and ``priority:critical`` standing beside it in
  the layer's own vocabulary), or a native
  blocked-by entered against standing work. Signal
  lost is priority:high by the standing rule, so
  this class carries it. Written by the GitHub
  ingress (``domainwrite``).
- ``outside-pr`` — a pull request opened by an
  out-of-house worker, judged by the ingress from
  the delivery's own facts: the house's seats open
  from ``seat/`` branches in the base repository,
  and an opening standing outside that form is an
  outside surface's work, whose observation starts
  at its entry. Written by the GitHub ingress.
- ``worker-stopped`` — a worker standing stopped:
  a relay entry standing unanswered (written by
  the relay's ask, ``domainrelay``), a worker
  standing died (written by both writes that land
  the died standing — the launcher's terminal write
  and a surface's reported death, ``domainwrite``),
  a seat stopped on a flag (the flag stop's write).
  The classes whose cost compounds in silence.
- ``seat-unrefilled`` — a finish whose seat stands
  unrefilled, written by the refill loop's own
  outcome act (``domainconsume``, GR #1826) in the
  transaction that records its ``seat.unfilled``
  outcome. The class stands in its composed form,
  as the card states: the loop has closed the
  course, so its rows are the loop's unfilled
  outcomes announced to main — no second detector
  stands beside the loop, and a filled seat writes
  no row.
- ``grouping-discharged`` — a staged grouping's
  blocked-by discharged (GR #1890): a write that
  closes the card a grouping's member stands
  blocked by, or removes the relation outright,
  lands its row in that write's own transaction,
  naming the grouping by its umbrella (the row's
  issue) and the discharged relation in its refs.
  The class's consumer is the draw itself: the
  refill loop's next occasion at the grouping's
  desk reads the row and disposes it against that
  read's outcome — seated, or standing with its
  reason — through the in-transaction disposition
  form (:func:`dispose_wake_in`). A discharge with
  no staged grouping behind it lands no row.

**The listener, and its last hop, named.** This
module stands the listener's form
(:class:`WakeListener`): a standing LISTEN on the
wake channel that hands each arrival's row to its
caller, the PresentationRefresher's sibling shape.
The last hop into main's chat is an arrival, not a
cadence, and it stands in the house's own
event-hook form: a hook process standing on the
listener, whose write on an event is what fires
main's attention — the boot-recovery hook is the
standing specimen of an event waking a chat in this
house. Standing that hook over this listener is
main's side of the act, sequenced on this card's
landing as the card states; this build stands the
channel, the rows, and the listener form it hangs
on, and names the hop here rather than letting a
periodic check stand in for it.

**Disposition.** A row ends by its disposition —
acted, or named as no-act with the reason — written
through :func:`dispose_wake` in its own transaction.
A wake that fires and vanishes unrecorded is the
silent-stop defect in a new coat: the row stands
open until its disposition lands, and the read
layer's panel (``standing_wake_entries``) carries
it standing.
"""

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
    from .domainwrite import domain_payload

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


def dispose_wake_in(db, wake_id: int, disposition: str, *,
                    reason: str = "") -> None:
    """A wake row's disposition, written inside the
    caller's transaction — the form a consumer whose
    own act is already a transaction disposes by (the
    refill loop's cycle, GR #1890): the same checks
    and the same write as :func:`dispose_wake`,
    committing nothing, so the disposition stands or
    falls with the act that judged it."""
    disposition = str(disposition or "")
    reason = str(reason or "")
    if disposition not in DISPOSITIONS:
        raise WakeRefusal(
            f"a wake row ends acted or no-act — "
            f"{disposition!r} is neither")
    if disposition == "no-act" and not reason.strip():
        raise WakeRefusal(
            "a no-act disposition names its reason — "
            "the reason is the record the wake ends in")
    row = db.execute(
        "SELECT disposition FROM wake_entries WHERE id = %s",
        (int(wake_id),),
    ).fetchone()
    if row is None:
        raise WakeRefusal(
            f"no wake row stands with id {int(wake_id)} — "
            "the wake that names it has no row to end")
    if row[0] is not None:
        raise WakeRefusal(
            f"wake row {int(wake_id)} already stands "
            f"disposed ({row[0]}) — its record stands "
            "as it was ended")
    db.execute(
        "UPDATE wake_entries SET disposition = %s,"
        " disposition_reason = %s, disposed_at = now()"
        " WHERE id = %s",
        (disposition, reason, int(wake_id)),
    )


def dispose_wake(db, wake_id: int, disposition: str, *,
                 reason: str = "") -> dict:
    """A wake row's disposition, in its own
    transaction: acted, or no-act with its reason —
    the row's close, and the record main's retriage
    cites. A row already disposed refuses a second
    disposition: its record stands as it was ended.
    Returns the row as it stands after the write."""
    try:
        dispose_wake_in(db, wake_id, disposition, reason=reason)
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to
            # roll back; the original failure is the record
        raise
    return wake_entry(db, int(wake_id))


def wake_entry(db, wake_id: int) -> dict | None:
    """One wake row as it stands, or None where the
    table holds no such row — the read a woken
    listener makes on the key its notice carried."""
    from psycopg.rows import dict_row

    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT * FROM wake_entries WHERE id = %s",
            (int(wake_id),),
        )
        row = cur.fetchone()
    return dict(row) if row is not None else None


class WakeListener:
    """The wake's standing listener form: a LISTEN on
    the wake channel over its own connection, handing
    each arrival's row to its caller — the relay's
    proved shape, the PresentationRefresher's sibling.
    The cycle is the caller's to drive: poll for
    notices, then read the rows they name. Nothing
    here reads on a cadence of its own — the poll
    waits on the channel, and the channel is the
    writes' own act."""

    def __init__(self, db):
        db.autocommit = True
        self.db = db

    def listen(self) -> None:
        """Stand the listener on the wake channel."""
        self.db.execute(f"LISTEN {WAKE_CHANNEL}")

    def poll(self, timeout: float = 0.0) -> list[dict]:
        """Collect the arrivals standing on the
        channel, waiting up to ``timeout`` seconds for
        the first, and read back the row each names —
        the events as they stand, in arrival order. An
        arrival whose row no longer stands reads as
        its key alone, named as such.

        The keys are gathered whole before any row is
        read: a read issued inside the notice
        iteration would queue behind the connection's
        own suspended read of the channel — the relay's
        shape, which reads its rows on the far side of
        its wake, is the standing form here too."""
        payloads = [notice.payload
                    for notice in self.db.notifies(timeout=timeout)]
        arrived = []
        for payload in payloads:
            try:
                key = json.loads(payload)
                wake_id = int(key["id"])
            except Exception:
                arrived.append({"payload": payload})
                continue
            row = wake_entry(self.db, wake_id)
            arrived.append(
                row if row is not None
                else {"id": wake_id, "payload": payload})
        return arrived


__all__ = [
    "WAKE_CHANNEL",
    "KIND_BLOCKER_CARD",
    "KIND_OUTSIDE_PR",
    "KIND_WORKER_STOPPED",
    "KIND_SEAT_UNREFILLED",
    "KIND_GROUPING_DISCHARGED",
    "KINDS",
    "DISPOSITIONS",
    "WakeRefusal",
    "WakeListener",
    "wake_payload",
    "record_wake",
    "dispose_wake",
    "dispose_wake_in",
    "wake_entry",
]
