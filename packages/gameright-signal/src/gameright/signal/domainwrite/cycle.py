from __future__ import annotations

"""**The deployment cycle's own write** (GR #2255):
the cycle's completion act stamps its standing
record — the moment it completed, its result word,
the head it carried, and (GR #2345) the moment its
standing run of failures began — in one upsert
against the single row of
``deployment_cycle_standings``. The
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
#: a completion that stood whole. The failure run's
#: clock (GR #2345) rides the same write: a failed
#: completion opens the run at its own moment, a
#: failed completion inside a standing run keeps
#: the run's opening moment, and a completion that
#: does not fail clears it — so the row names how
#: long the cycle has stood failing, a fact the
#: completion's own moment can never carry while
#: the failing cycle keeps refreshing it.
_CYCLE_STANDING_WRITE = (
    "INSERT INTO deployment_cycle_standings"
    " (id, completed_at, result, head, failed_since)"
    " VALUES (1, clock_timestamp(), %s, %s,"
    " CASE WHEN %s = 'failed'"
    " THEN clock_timestamp() END)"
    " ON CONFLICT (id) DO UPDATE SET"
    " completed_at = EXCLUDED.completed_at,"
    " result = EXCLUDED.result,"
    " head = EXCLUDED.head,"
    " failed_since = CASE"
    " WHEN EXCLUDED.result = 'failed'"
    " AND deployment_cycle_standings.result = 'failed'"
    " THEN deployment_cycle_standings.failed_since"
    " ELSE EXCLUDED.failed_since END"
)


def stamp_deployment_cycle(db, result: str, head: str | None):
    """Write one completion onto the standing
    record and read the row back as the act's
    evidence: (completed_at, result, head,
    failed_since). The caller owns the transaction
    — the write stands or falls with the caller's
    commit, in the write side's standing form."""
    db.execute(_CYCLE_STANDING_WRITE,
               (result, head or None, result))
    return db.execute(
        "SELECT completed_at, result, head, failed_since"
        " FROM deployment_cycle_standings WHERE id = 1"
    ).fetchone()
