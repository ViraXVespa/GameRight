from __future__ import annotations
import json
from .. import assigner, domainassign
from .vocabulary import LEG_REFUSED, ShadowComputation


def compute_shadow(db, seat_worker_id: int, *,
                   door: str | None = None,
                   queue: str | None = None) -> ShadowComputation:
    """Compute one would-be seating: the staged read
    and the draw's own acts, under a savepoint this
    function always rolls back — on a seating, on a
    leg, and on the act's refusal alike. The caller
    records the account (:func:`record_computation`);
    nothing the computation took stands when this
    returns, and no exception of the act's escapes."""
    grouping = domainassign.staged_grouping(
        db, seat_worker_id, door=door)
    if grouping is None:
        return ShadowComputation(
            None, None, domainassign.LEG_NO_WORK, None)
    db.execute("SAVEPOINT shadow_act")
    try:
        seating = domainassign.assign_grouping_in(
            db, seat_worker_id, grouping, door=door, queue=queue)
    except domainassign.AssignmentRefusal:
        db.execute("ROLLBACK TO SAVEPOINT shadow_act")
        db.execute("RELEASE SAVEPOINT shadow_act")
        return ShadowComputation(
            grouping.umbrella_id, None, LEG_REFUSED, None)
    db.execute("ROLLBACK TO SAVEPOINT shadow_act")
    db.execute("RELEASE SAVEPOINT shadow_act")
    if seating.assignments:
        pick = {"members": [
            {
                "issue_id": got.issue_id,
                "issue_number": got.issue_number,
                "repository_id": got.repository_id,
                "worktree_queue_id": got.worktree_queue_id,
                "worktree_name": got.worktree_name,
                "resource_queue_id": got.resource_queue_id,
                "door": got.door,
            }
            for got in seating.assignments
        ]}
        return ShadowComputation(
            grouping.umbrella_id, pick, None, None)
    return ShadowComputation(
        grouping.umbrella_id, None, seating.leg,
        seating.member_issue_id)


def record_computation(db, *, experiment: str, desk: str,
                       freed_worker_id: int, seat_worker_id: int,
                       computation: ShadowComputation) -> int:
    """Land one computation in the shadow record, in
    the caller's transaction: the row the grading's
    second half completes. Returns the row's id."""
    row = db.execute(
        "INSERT INTO assignment_shadow"
        " (experiment, desk, freed_worker_id, seat_worker_id,"
        " grouping_issue_id, member_issue_id, pick, leg)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (experiment, desk, freed_worker_id, seat_worker_id,
         computation.grouping_issue_id,
         computation.member_issue_id,
         json.dumps(computation.pick)
         if computation.pick is not None else None,
         computation.leg),
    ).fetchone()
    return int(row[0])


def compute_and_record(db, *, experiment: str, desk: str,
                       freed_worker_id: int, seat_worker_id: int,
                       door: str | None = None,
                       queue: str | None = None) -> int:
    """The consumer's one call: compute the would-be
    seating and land its record, in the cycle's
    transaction. Returns the shadow row's id."""
    computation = compute_shadow(
        db, seat_worker_id, door=door, queue=queue)
    return record_computation(
        db, experiment=experiment, desk=desk,
        freed_worker_id=freed_worker_id,
        seat_worker_id=seat_worker_id, computation=computation)
