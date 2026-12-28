from __future__ import annotations

"""**The verification assignment: the outcome's
platform consequence** (GR #1579, slice 4). A
sweep's result stands on the issue's face and
determines its next assignment: a pass closes the
issue — on the platform as in the derivation; a
failure reassigns it to the work. Slices 1–3 built
the state, the pools, and the sweeps, and recorded
outcomes in the layer only: the sweep posts
nothing to any face and closes nothing on the
platform. This module is the assignment's ground —
the candidates and the record; the crank itself
stands in the sibling module
`verification_assignment`.

**The candidates** are the derivation's own
reading: issues whose newest entry — the standings
view's row — carries an outcome, and no assignment
row stands for that entry. An older entry's
outcome superseded by a newer landing is never a
candidate (the assignment acts on the issue's
standing, never on a superseded entry), and an
unoutcomed entry is no candidate: there is no
result to stand on its face.

**The record** is the schema's
`verification_assignments`: one row per assignment
act — the entry it acted on (unique: an entry is
assigned once), the issue, the repository, the act
the outcome determined (`closed`: a full pass, the
issue closed on the platform with the result on
its face; `remainder`: a partial pass, the result
on the face and the issue standing on its
remainder; `returned`: a failure, the result on
the face and the issue reopened where the platform
stood it closed), its moment, and the platform
address the act landed at. A refused act writes no
row: the entry stands unassigned and the next
crank retries it, the refusal named in the crank's
return.

The acts stand in the write side's form: plain
functions over the caller's connection, the caller
owning the transaction, the row read back as the
act's evidence.
"""

#: The assignment's acts: the platform consequence
#: an outcome determines — a full pass closes, a
#: partial pass leaves the issue standing on its
#: remainder, a failure returns it to the work.
ACTS = ("closed", "remainder", "returned")

_ASSIGNMENT_ROW = (
    "SELECT id, entry_id, issue_id, repository_id,"
    " act, acted_at, address, note"
    " FROM verification_assignments"
)

_CANDIDATE = (
    "SELECT s.entry_id, s.issue_id,"
    " s.repository_id, r.owner || '/' || r.name,"
    " s.number, v.partial, v.remainder, v.outcome,"
    " v.outcome_by, v.outcome_note, p.number"
    " FROM standing_issue_verifications s"
    " JOIN issue_verifications v"
    " ON v.id = s.entry_id"
    " JOIN repositories r"
    " ON r.id = s.repository_id"
    " JOIN pull_requests p"
    " ON p.id = s.pull_request_id"
    " LEFT JOIN verification_assignments a"
    " ON a.entry_id = s.entry_id"
    " WHERE v.outcome IS NOT NULL AND a.id IS NULL"
)


def unassigned(db, repository_id: int | None = None):
    """The assignment's candidates as they stand:
    each issue whose newest entry carries an
    outcome no assignment row stands for — the
    entry, the issue, its repository and number,
    the entry's partial standing and remainder, the
    outcome and its recorder and note, and the
    landing pull request's number."""
    query = _CANDIDATE
    params: tuple = ()
    if repository_id is not None:
        query += " AND s.repository_id = %s"
        params = (repository_id,)
    query += " ORDER BY s.repository_id, s.number"
    return db.execute(query, params).fetchall()


def record_assignment(db, entry_id: int, issue_id: int,
                      repository_id: int, act: str, *,
                      address: str | None = None,
                      note: str | None = None):
    """Record one assignment act over an outcomed
    entry and read the row back as the act's
    evidence. The entry is assigned once: a record
    standing for the entry is the record, and a
    second call returns it unchanged — the crank's
    retry of an act whose record already landed
    writes nothing twice."""
    if act not in ACTS:
        raise ValueError(
            f"an assignment act is one of"
            f" {', '.join(ACTS)}, and {act!r} is"
            f" none of them")
    row = db.execute(
        "INSERT INTO verification_assignments"
        " (entry_id, issue_id, repository_id, act,"
        " address, note)"
        " VALUES (%s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (entry_id) DO NOTHING"
        " RETURNING id",
        (entry_id, issue_id, repository_id, act,
         address, note)).fetchone()
    if row is None:
        row = db.execute(
            "SELECT id FROM verification_assignments"
            " WHERE entry_id = %s",
            (entry_id,)).fetchone()
    return db.execute(
        _ASSIGNMENT_ROW + " WHERE id = %s",
        (row[0],)).fetchone()


def assignments(db, repository_id: int | None = None,
                limit: int = 50) -> list:
    """The assignment record as it stands, newest
    first: each act with the repository and number
    it landed on and the address it landed at."""
    query = (
        "SELECT a.id, a.entry_id,"
        " r.owner || '/' || r.name, i.number, a.act,"
        " a.acted_at, a.address"
        " FROM verification_assignments a"
        " JOIN repositories r"
        " ON r.id = a.repository_id"
        " JOIN issues i ON i.id = a.issue_id")
    params: tuple = ()
    if repository_id is not None:
        query += " WHERE a.repository_id = %s"
        params = (repository_id,)
    query += " ORDER BY a.acted_at DESC, a.id DESC"
    query += " LIMIT %s"
    params = params + (limit,)
    return db.execute(query, params).fetchall()
