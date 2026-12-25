from __future__ import annotations
import json
from .records import DISPOSITIONS, WAKE_CHANNEL, WakeRefusal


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
