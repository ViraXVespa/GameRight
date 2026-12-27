from __future__ import annotations

"""**The deployment cycle's own write** (GR #2255):
the cycle's completion act stamps its standing
record — the moment it completed, its result word,
the head it carried — in one upsert against the
single row of ``deployment_cycle_standings``. The
write is the cycle's, fired by the cycle itself at
every completion (the deployment update's cycle
step), never by a reader reconstructing the cycle's
health from its log: what is derived at read is only
ever as current as the last reader, and the cycle's
log had no reader for a day at a time (GR #2210).
The read layer's conditions hold the row against
its bound; this module holds only the write."""


#: The standing record's write: the completion's
#: moment by the database's own clock, the result
#: word and head as the cycle states them, the row
#: updated in place — the record can only ever name
#: a completion that stood whole.
_CYCLE_STANDING_WRITE = (
    "INSERT INTO deployment_cycle_standings"
    " (id, completed_at, result, head)"
    " VALUES (1, clock_timestamp(), %s, %s)"
    " ON CONFLICT (id) DO UPDATE SET"
    " completed_at = EXCLUDED.completed_at,"
    " result = EXCLUDED.result,"
    " head = EXCLUDED.head"
)


def stamp_deployment_cycle(db, result: str, head: str | None):
    """Write one completion onto the standing
    record and read the row back as the act's
    evidence: (completed_at, result, head). The
    caller owns the transaction — the write stands
    or falls with the caller's commit, in the write
    side's standing form."""
    db.execute(_CYCLE_STANDING_WRITE, (result, head or None))
    return db.execute(
        "SELECT completed_at, result, head"
        " FROM deployment_cycle_standings WHERE id = 1"
    ).fetchone()
