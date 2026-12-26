from __future__ import annotations
from .vocabulary import ActualOutcome
from .grading import _row_by_id, _seating_facts, _ungraded_ids, grade_row


def grade_cycle_outcome(db, *, desk: str, kind: str, summary: str,
                        refs: dict,
                        own_row_id: int | None = None) -> int:
    """Grade against one refill cycle's outcome, in
    the cycle's transaction: the computation the cycle
    itself made grades against the cycle's own outcome
    — refilled or unfilled alike, the refill failure's
    class included — and where the outcome is a
    seating, every older ungraded row of the desk
    grades against it too: it is the next seating that
    stands after each of their computations. Returns
    the rows graded."""
    if kind == "seat.refilled":
        job_ids = tuple(
            int(job) for job in (refs.get("job_ids") or ()))
        members, grouping = _seating_facts(db, job_ids)
        actual = ActualOutcome(
            seated=True, grouping_issue_id=grouping,
            member_issue_ids=members, job_ids=job_ids,
            seat_worker_id=refs.get("seated_worker_id"),
            words=summary)
    else:
        actual = ActualOutcome(
            seated=False,
            grouping_issue_id=refs.get("grouping_issue_id"),
            member_issue_ids=(), job_ids=(), seat_worker_id=None,
            words=summary)
    graded = 0
    if own_row_id is not None:
        graded += 1 if grade_row(db, own_row_id, actual) else 0
    if actual.seated:
        for row_id in _ungraded_ids(db, desk):
            if row_id != own_row_id:
                graded += 1 if grade_row(db, row_id, actual) else 0
    return graded


def grade_standing_against_record(db, *, desk: str) -> int:
    """Grade the desk's ungraded rows against the
    seatings standing in ``work_records``: a seating a
    surface took by its own call (the assignment act
    standing alone) is a resolution the refill's
    cycles never carried, and the first seating
    standing after a row's computation is that row's
    grading. A seating stands while its Jobs stand
    open — a Job its finish closed is a seating that
    stood and was superseded, and grades nothing.
    Each row finds its own earliest later seating —
    the Jobs one act opened share their transaction's
    moment and their worker, and stand together as
    the seating they are. Returns the rows graded."""
    graded = 0
    for row_id in _ungraded_ids(db, desk):
        row = _row_by_id(db, row_id)
        first = db.execute(
            "SELECT id, worker_id, started_at FROM work_records"
            " WHERE desk = %s AND issue_id IS NOT NULL"
            " AND started_at > %s AND finished_at IS NULL"
            " ORDER BY started_at, id LIMIT 1",
            (desk, row["computed_at"]),
        ).fetchone()
        if first is None:
            continue
        job_rows = db.execute(
            "SELECT id FROM work_records"
            " WHERE desk = %s AND worker_id = %s AND started_at = %s"
            " AND issue_id IS NOT NULL AND finished_at IS NULL"
            " ORDER BY id",
            (desk, first[1], first[2]),
        ).fetchall()
        job_ids = tuple(int(r[0]) for r in job_rows)
        members, grouping = _seating_facts(db, job_ids)
        actual = ActualOutcome(
            seated=True, grouping_issue_id=grouping,
            member_issue_ids=members, job_ids=job_ids,
            seat_worker_id=int(first[1]),
            words=f"a seating standing in work_records "
                  f"(Jobs {', '.join(str(j) for j in job_ids)})")
        graded += 1 if grade_row(db, row_id, actual) else 0
    return graded


def read_record(db, *, desk: str | None = None,
                limit: int = 50) -> dict:
    """The assignment record, composed for its read
    surface: the refill outcomes (the outbox's seat
    rows, newest first) and the shadow record (newest
    first) — the two halves of the record GR #1187's
    commission names, read together. ``desk`` narrows
    both halves to one desk; ``limit`` bounds each."""
    outcome_sql = (
        "SELECT id, desk, kind, summary, refs, created_at"
        " FROM deliveries"
        " WHERE kind IN ('seat.refilled', 'seat.unfilled')"
    )
    shadow_sql = (
        "SELECT id, experiment, desk, freed_worker_id,"
        " seat_worker_id, grouping_issue_id, member_issue_id,"
        " pick, leg, computed_at, grade, grade_detail, graded_at"
        " FROM assignment_shadow"
    )
    params: list = []
    if desk is not None:
        outcome_sql += " AND desk = %s"
        shadow_sql += " WHERE desk = %s"
        params = [desk, desk]
    outcome_sql += " ORDER BY id DESC LIMIT %s"
    shadow_sql += " ORDER BY id DESC LIMIT %s"
    outcomes = [
        {
            "id": r[0], "desk": r[1], "kind": r[2],
            "summary": r[3], "refs": r[4], "created_at": r[5],
        }
        for r in db.execute(
            outcome_sql,
            (params[0], limit) if desk is not None else (limit,),
        ).fetchall()
    ]
    shadow = [
        {
            "id": r[0], "experiment": r[1], "desk": r[2],
            "freed_worker_id": r[3], "seat_worker_id": r[4],
            "grouping_issue_id": r[5], "member_issue_id": r[6],
            "pick": r[7], "leg": r[8], "computed_at": r[9],
            "grade": r[10], "grade_detail": r[11],
            "graded_at": r[12],
        }
        for r in db.execute(
            shadow_sql,
            (params[1], limit) if desk is not None else (limit,),
        ).fetchall()
    ]
    return {"outcomes": outcomes, "shadow": shadow}
