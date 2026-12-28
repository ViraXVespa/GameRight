from __future__ import annotations

"""**The verification sweeps: the regression
record, the configuration, the due read** (GR
#1579, slice 3). Each pool is regression-swept by
door at configurable intervals: the sweep reads
the pool's standing members (`standing_
verification_pools`, slice 2's derivation),
groups them by the door their faces resolve to,
and reads the door's regression record — the
newest result recorded for that door at or after
the member's entry judges the member: `regressed`
records the outcome `failed`, `clean` records
`passed`, both through slice 1's outcome act with
the sweep named as the recorder. A member whose
door carries no record since its entry stands
unswept: no verdict is invented for it. The crank
itself — the act that sweeps a due pool — stands
in the sibling module `verification_crank`.

The regression record stood nowhere in the layer
before this slice — the GPU lane's record (the
DepthDriver proof bars, their packets and
weighings) stands in DepthDriver's own keeping,
and this layer's derivations read this layer. Its
home is the schema's `regression_records`, built
standing empty in slice 2's form: a result lands
there by the recording act below — a running
surface, a desk, a hand, programmatically where
the runner can — never by inference. The first
pool's working material lands there as the GPU
lane's runner adopts the act; until a door's
first record stands, its members stand unswept,
which is the truth the sweep should read.

The sweep's interval is a declaration, never a
constant: it stands in the triggers table — the
layer's named-machinery ledger whose config
standing machinery reads — as the row named
`verification-sweep`, its config's `intervals`
carrying each pool's seconds. The crank reads the
declaration at every cycle; no row, or no
interval declared for a pool, and that pool is
never due. A pool stands due when its newest
sweep row stands older than its declared
interval (or no sweep row stands): the due read
below is that derivation.

The acts stand in the write side's form: plain
functions over the caller's connection, the
caller owning the transaction, the row read back
as the act's evidence. The assignment — a sweep
outcome's platform consequence, the close on a
pass and the reassignment on a failure — is
slice 4's act, not this slice's: the sweep
records outcomes in the layer and nothing more.
"""

from . import verification_pools

#: The regression record's verdicts: a door's
#: regression material ran, and it found a
#: regression standing — or it stood clean.
VERDICTS = ("regressed", "clean")

#: The sweep configuration's row in the triggers
#: table: the layer's named-machinery ledger. The
#: wiring consumer's watches stand in other rows'
#: configs; this row carries no watch and stands
#: skipped by it, as any non-watch row does.
CONFIG_NAME = "verification-sweep"

#: The recorder the sweep's outcomes name: the
#: sweep is a deliberate act's actor in slice 1's
#: grain — its outcomes are the sweep's, and the
#: row says so.
RECORDER = "verification-sweep"

_REGRESSION_ROW = (
    "SELECT id, repository_id, door, verdict,"
    " recorded_by, recorded_at, note"
    " FROM regression_records"
)

_SWEEP_ROW = (
    "SELECT id, pool, swept_at, interval_seconds,"
    " members, passed, failed, standing, unread,"
    " doors FROM verification_sweeps"
)


def record_regression(db, repository_id: int,
                      door: str, verdict: str, *,
                      by: str,
                      note: str | None = None):
    """Record one regression result for a door and
    read the row back as the act's evidence: the
    regression record's deliberate act — a running
    surface's run, a desk's read, a hand — with a
    named recorder; an unowned record is a stamp,
    not a record, and refuses. No repository row
    standing returns None: the refusal is the
    caller's to name, and no row is written."""
    if verdict not in VERDICTS:
        raise ValueError(
            f"a regression verdict is one of"
            f" {', '.join(VERDICTS)}, and"
            f" {verdict!r} is neither")
    if not door or not door.strip():
        raise ValueError(
            "a regression record names its door:"
            " the door the run swept")
    if not by or not by.strip():
        raise ValueError(
            "a regression record names its recorder:"
            " an unowned record is a stamp, not"
            " a record")
    repo = db.execute(
        "SELECT id FROM repositories WHERE id = %s",
        (repository_id,)).fetchone()
    if repo is None:
        return None
    row = db.execute(
        "INSERT INTO regression_records"
        " (repository_id, door, verdict,"
        " recorded_by, note)"
        " VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (repository_id, door.strip(), verdict, by,
         note)).fetchone()
    return db.execute(
        _REGRESSION_ROW + " WHERE id = %s",
        (row[0],)).fetchone()


def sweep_configuration(db) -> dict:
    """The sweep configuration as declared: each
    pool's interval in seconds, read from the
    `verification-sweep` row's config in the
    triggers table. A pool with no interval
    declared stands absent from the return — never
    due, on no interval the build invented. A
    declared value that is not a positive whole
    number of seconds is no declaration the crank
    reads; the raw config stands on the triggers
    row for any reader to judge."""
    row = db.execute(
        "SELECT config FROM triggers WHERE name = %s",
        (CONFIG_NAME,)).fetchone()
    if row is None:
        return {}
    config = row[0] if isinstance(row[0], dict) else {}
    intervals = config.get("intervals")
    if not isinstance(intervals, dict):
        return {}
    declared = {}
    for pool in verification_pools.POOLS:
        value = intervals.get(pool)
        if isinstance(value, bool):
            continue
        if isinstance(value, int) and value > 0:
            declared[pool] = value
    return declared


def last_sweep(db, pool: str):
    """A pool's newest sweep row, or None where the
    pool stands never swept."""
    return db.execute(
        _SWEEP_ROW + " WHERE pool = %s"
        " ORDER BY swept_at DESC, id DESC LIMIT 1",
        (pool,)).fetchone()


def due_pools(db) -> list:
    """The pools standing due at the asking: an
    interval declared for the pool, and its newest
    sweep row older than the interval — or no
    sweep row standing at all. The due read is a
    derivation over the declaration and the sweep
    record; the crank is its act."""
    from datetime import timedelta

    declared = sweep_configuration(db)
    if not declared:
        return []
    now = db.execute(
        "SELECT clock_timestamp()").fetchone()[0]
    due = []
    for pool in verification_pools.POOLS:
        interval = declared.get(pool)
        if interval is None:
            continue
        row = last_sweep(db, pool)
        if row is None:
            due.append(pool)
            continue
        if row[2] + timedelta(seconds=interval) <= now:
            due.append(pool)
    return due


def sweeps(db, limit: int = 50) -> list:
    """The sweep record as it stands, newest first:
    every cranked pool's row, its interval and
    tallies and per-door summary standing on it."""
    return db.execute(
        _SWEEP_ROW + " ORDER BY swept_at DESC,"
        " id DESC LIMIT %s", (limit,)).fetchall()


def regression_standing(db,
                        repository_id: int | None = None):
    """The regression record's standing: per
    repository and door, its rows' count and its
    newest row's verdict and moment — the record
    the sweeps read, stated as it stands."""
    query = (
        "SELECT repository_id, door, count(*),"
        " (SELECT verdict FROM regression_records n"
        "  WHERE n.repository_id = r.repository_id"
        "  AND n.door = r.door"
        "  ORDER BY n.recorded_at DESC, n.id DESC"
        "  LIMIT 1),"
        " max(recorded_at)"
        " FROM regression_records r")
    params: tuple = ()
    if repository_id is not None:
        query += " WHERE repository_id = %s"
        params = (repository_id,)
    query += (
        " GROUP BY repository_id, door"
        " ORDER BY repository_id, door")
    return db.execute(query, params).fetchall()
