from __future__ import annotations

"""**The verification pools and their
calibration** (GR #1579, slice 2). The sort is a
derivation over the standing labels: an issue
standing in verification reads into its pool from
the ``verify:`` labels it carries — human, agent,
programmatic — membership a relation (two method
labels, both pools), and an issue carrying none
standing unsorted, the absence pictured rather
than defaulted. The derivation stands in the read
layer (``standing_verification_pools``); this
module carries its read, in the write side's
form: plain functions over the caller's
connection, the caller owning the transaction,
the row read back as the act's evidence.

The triage-mistake record — the house's own
triage accuracy, the pools' calibration input —
stands homed here: its table in the schema's
issues part, its recording act below (a
deliberate act with a named recorder, in the
companion record's own vocabulary — wrong pool,
wrong severity, wrong door, missed duplicate),
and the calibration read the pools' read states
beside each pool, so a pool the record shows the
house mis-sorting into stands pictured beside
the pool itself.
"""


#: The pools, in the design's standing order: the
#: three verification methods, then the unsorted
#: standing — an issue in verification carrying no
#: method label, pictured rather than defaulted.
POOLS = ("human", "agent", "programmatic", "unsorted")

#: The method label each pool is sorted by: the
#: verify: family, in the board's prefixed grammar
#: for machine-read labels (task:, priority:,
#: severity:). The derivation reads the labels as
#: they stand; no other label sorts.
POOL_LABELS = {
    "human": "verify:human",
    "agent": "verify:agent",
    "programmatic": "verify:programmatic",
}

#: The triage-mistake record's kinds, in the
#: companion record's own vocabulary (GR #1579):
#: wrong pool, wrong severity, wrong door, missed
#: duplicate.
MISTAKE_KINDS = (
    "wrong-pool", "wrong-severity", "wrong-door",
    "missed-duplicate",
)

_MISTAKE_ROW = (
    "SELECT id, issue_id, kind, pool, recorded_by,"
    " recorded_at, note FROM triage_mistakes"
)


def pools(db, repository_id: int | None = None,
          pool: str | None = None):
    """The verification pools as they stand, from
    the read layer's derivation (each in-verification
    issue's pool read from the labels it carries):
    every membership row, or one repository's, or
    one pool's. The read the pools act prints and
    the sweeps of the next slice consume by door."""
    query = (
        "SELECT issue_id, repository_id, number,"
        " entry_id, pool, entered_at"
        " FROM standing_verification_pools")
    marks = []
    params: list = []
    if repository_id is not None:
        marks.append("repository_id = %s")
        params.append(repository_id)
    if pool is not None:
        marks.append("pool = %s")
        params.append(pool)
    if marks:
        query += " WHERE " + " AND ".join(marks)
    query += (
        " ORDER BY repository_id,"
        " CASE pool WHEN 'human' THEN 0"
        " WHEN 'agent' THEN 1"
        " WHEN 'programmatic' THEN 2 ELSE 3 END,"
        " number")
    return db.execute(query, tuple(params)).fetchall()


def record_triage_mistake(db, repository_id: int,
                          number: int, kind: str, *,
                          pool: str | None = None,
                          by: str,
                          note: str | None = None):
    """Record one triage mistake against an issue
    and read the row back as the act's evidence:
    the pools' calibration input, kept by a
    deliberate act with a named recorder — an
    unowned record is a stamp, not a record, and
    refuses. A wrong-pool record names its pool
    (the pool whose sorting the record calls
    wrong); the other kinds may name one or not.
    An issue with no row standing returns None:
    the refusal is the caller's to name, and no
    row is written."""
    if kind not in MISTAKE_KINDS:
        raise ValueError(
            f"a triage mistake is one of"
            f" {', '.join(MISTAKE_KINDS)}, and"
            f" {kind!r} is none of them")
    if pool is not None and pool not in POOLS:
        raise ValueError(
            f"a pool is one of {', '.join(POOLS)},"
            f" and {pool!r} is none of them")
    if kind == "wrong-pool" and pool is None:
        raise ValueError(
            "a wrong-pool record names its pool:"
            " the pool whose sorting the record"
            " calls wrong")
    if not by or not by.strip():
        raise ValueError(
            "a triage record names its recorder:"
            " an unowned record is a stamp, not"
            " a record")
    issue = db.execute(
        "SELECT id FROM issues"
        " WHERE repository_id = %s AND number = %s",
        (repository_id, number)).fetchone()
    if issue is None:
        return None
    row = db.execute(
        "INSERT INTO triage_mistakes"
        " (issue_id, kind, pool, recorded_by, note)"
        " VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (int(issue[0]), kind, pool, by,
         note)).fetchone()
    return db.execute(
        _MISTAKE_ROW + " WHERE id = %s",
        (row[0],)).fetchone()


def mistake_standing(db, repository_id: int | None = None):
    """The triage-mistake record's standing, as the
    pools' calibration: the wrong-pool counts per
    pool (the calibration the pools' read states
    beside each pool) and the record's whole
    standing by kind. Returns (per_pool, by_kind):
    two dicts of counts, an unrecorded pool or kind
    absent rather than zero-stated."""
    scope = ""
    params: tuple = ()
    if repository_id is not None:
        scope = (
            " WHERE issue_id IN (SELECT id FROM issues"
            " WHERE repository_id = %s)")
        params = (repository_id,)
    per_pool = dict(db.execute(
        "SELECT pool, count(*) FROM triage_mistakes"
        " WHERE kind = 'wrong-pool'"
        + scope.replace(" WHERE ", " AND ", 1)
        + " GROUP BY pool", params).fetchall())
    by_kind = dict(db.execute(
        "SELECT kind, count(*) FROM triage_mistakes"
        + scope + " GROUP BY kind", params).fetchall())
    return per_pool, by_kind
