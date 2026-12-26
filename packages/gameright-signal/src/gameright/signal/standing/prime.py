from __future__ import annotations
import json
import time
from ..envelope import Event, UnknownSchema
from .vocabulary import PRIME_CHUNK, _DB
from .projection import project


def primed(db, *, postgres: bool) -> bool:
    """Whether a completed prime's record stands (GR #1690).

    The record is the prime's only word: written in the
    completing chunk's commit, it says the standing rows
    were derived from the log whole, through the seq it
    names. Its absence over a standing log is the unprimed
    state, whatever rows happen to stand.
    """
    row = _DB(db, postgres).one(
        "SELECT id FROM standing_prime WHERE id = 1"
    )
    return row is not None


def needs_prime(db, *, postgres: bool) -> bool:
    """Whether the open owes this journal its prime: a log
    standing (the census head past zero) with no completed
    prime's record. A journal born empty owes none — its
    rows accrue from birth, and its open writes the record
    at zero instead (see :func:`prime`)."""
    if primed(db, postgres=postgres):
        return False
    census = _DB(db, postgres).one(
        "SELECT head_seq FROM journal_census WHERE id = 1"
    )
    return bool(census and int(census[0]) > 0)


def prime(db, *, postgres: bool) -> dict:
    """Derive the standing rows from the log, once (GR #1690).

    The replay is the append path's own derivation —
    :func:`project`, in seq order, over the whole log — so
    a primed journal's rows are the rows its appends would
    have built, by construction, not a second fold's. The
    derived tables clear first; the census row's totals are
    the trigger's and are not touched (its last-type and
    last-at reset, and the replay rewrites them per event,
    ending at the head's). Commits land per chunk, so an
    interrupted prime leaves a self-consistent prefix; the
    completion record writes only in the final chunk's
    commit, so an interrupted prime's next open re-derives
    whole rather than trusting the prefix. Envelopes the
    journal's own reads dead-letter are skipped on the
    same terms and counted. A journal born empty primes
    trivially: no replay, the record at zero.
    """
    c = _DB(db, postgres)
    for tbl in (
        "standing_workers", "standing_items", "standing_triggers",
        "standing_kinds", "standing_samples",
        "standing_figure_hits", "standing_gpu",
        "standing_flag_stops", "standing_claims",
        "standing_worktrees",
    ):
        c.exec(f"DELETE FROM {tbl}")
    c.exec("UPDATE standing_desks SET last_at = NULL")
    c.exec(
        "UPDATE journal_census SET last_type = '', last_at = NULL"
        " WHERE id = 1"
    )
    db.commit()
    dead = 0
    done = 0
    last = 0
    while True:
        rows = c.all(
            "SELECT seq, envelope FROM events"
            " WHERE seq > ? AND seq <= ? ORDER BY seq",
            (last, last + PRIME_CHUNK),
        )
        if not rows:
            break
        for seq, envelope_text in rows:
            last = int(seq)
            try:
                ev = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError):
                dead += 1
                continue
            project(db, ev, int(seq), postgres=postgres)
            done += 1
        db.commit()
    c.exec(
        "INSERT INTO standing_prime (id, primed_through, primed_at)"
        " VALUES (1, ?, ?)"
        " ON CONFLICT (id) DO UPDATE SET"
        " primed_through = excluded.primed_through,"
        " primed_at = excluded.primed_at",
        (last, time.time()),
    )
    db.commit()
    return {"events": done, "dead": dead, "primed_through": last}
