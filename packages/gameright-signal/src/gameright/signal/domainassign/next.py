from __future__ import annotations
from .vocabulary import Assignment, LEG_AT_CAP, LEG_CONTENDED, LEG_GATE_EMPTY, LEG_HEAD_UNPREPARED, LEG_MEMBER_STANDING, LEG_NO_WORK, Seating
from .statements import _ADMITTING_SQL, _CLAIM_SQL, _HEAD_SQL, _TAKEABLE_SQL
from .statements_takes import _ASSIGNMENT_WORKTREE_TAKE_SQL, _CLAIM_ONE_SQL, _JOB_SQL, _LINK_SQL, _RESOURCE_TAKE_SQL, _desk_root, _worker


def _named_leg(db, issue_id: int) -> Seating:
    """The leg a take narrowed to one named card
    stands on, read off the card's own standing in the
    grouping draw's per-member vocabulary (GR #1927):
    a card the table does not hold is no work standing
    for the take; a held card is contended; a card
    standing closed or blocked stands on its standing;
    a card open, unheld, and unblocked that the claim
    still refused is the cap's or the relation's
    refusal, which the claim statement's form names
    at-cap beside the grouping draw's member read."""
    standing = db.execute(
        "SELECT state, blocked_by, claimed_by, number,"
        " repository_id FROM issues WHERE id = %s",
        (issue_id,),
    ).fetchone()
    if standing is None:
        return Seating(None, LEG_NO_WORK, issue_id, None, None)
    state, blocked_by, claimed_by, number, repository_id = standing
    if claimed_by is not None:
        leg = LEG_CONTENDED
    elif state != "open" or blocked_by is not None:
        leg = LEG_MEMBER_STANDING
    else:
        leg = LEG_AT_CAP
    return Seating(
        None, leg, issue_id, int(number), int(repository_id))


def assign_next_in(db, worker_id: int, *, door: str | None = None,
                   queue: str | None = None,
                   issue_id: int | None = None) -> Seating:
    """Seat one worker, in the caller's transaction
    (GR #1826): the assignment act's statements,
    committing nothing, returning the act's account of
    itself — the :class:`Assignment` in a
    :class:`Seating`, or the leg it stood on.

    The statements are :func:`assign_next`'s own, in
    its order: the desk root locked, the claim chosen
    and taken, the worktree and the named gate taken,
    the Job opened and named back. On a leg the caller
    rolls its transaction back to the savepoint it set
    before the call — the claim the act took on the
    way stands in the caller's transaction until it
    does, exactly as the act's own form rolls the whole
    act back — and on a seating the caller commits. A
    worker the table does not hold, or one standing
    finished, refuses by name (:class:`AssignmentRefusal`),
    as the act's own form refuses.

    ``issue_id`` narrows the take to the one card it
    names (GR #1927): the claim stands on the named
    card in the claim-one statement's form, and a
    claim that takes nothing reads its leg off the
    named card's standing (:func:`_named_leg`) instead
    of the pick's. Unnamed, the act's own pick stands,
    as it always has.
    """
    _worker(db, worker_id)
    root = _desk_root(db, worker_id)
    db.execute(
        "SELECT id FROM workers WHERE id = %s FOR UPDATE",
        (root,),
    )
    if issue_id is not None:
        claimed = db.execute(
            _CLAIM_ONE_SQL,
            {"worker": worker_id, "root": root, "door": door,
             "issue": issue_id},
        ).fetchone()
        if claimed is None:
            return _named_leg(db, issue_id)
    else:
        claimed = db.execute(
            _CLAIM_SQL,
            {"worker": worker_id, "root": root, "door": door},
        ).fetchone()
        if claimed is None:
            head = db.execute(
                _HEAD_SQL, {"root": root, "door": door}
            ).fetchone()
            if head is None:
                return Seating(None, LEG_NO_WORK, None, None, None)
            takeable = db.execute(
                _TAKEABLE_SQL, {"root": root, "door": door}
            ).fetchone()
            leg = LEG_CONTENDED if takeable is not None else LEG_AT_CAP
            return Seating(
                None, leg, int(head[0]), int(head[2]), int(head[1]))
    issue_id, repository_id, number, claimed_at = claimed
    tree = db.execute(
        _ASSIGNMENT_WORKTREE_TAKE_SQL,
        {"repo": repository_id, "worker": worker_id}
    ).fetchone()
    if tree is None:
        return Seating(
            None, LEG_HEAD_UNPREPARED,
            int(issue_id), int(number), int(repository_id))
    gate_id = None
    if queue is not None:
        gate = db.execute(
            _RESOURCE_TAKE_SQL,
            {"queue": queue, "worker": worker_id,
             "issue": issue_id},
        ).fetchone()
        if gate is None:
            return Seating(
                None, LEG_GATE_EMPTY,
                int(issue_id), int(number), int(repository_id))
        gate_id = gate[0]
    admitting = db.execute(
        _ADMITTING_SQL,
        {"root": root, "repo": repository_id, "door": door},
    ).fetchone()
    desk = admitting[0] if admitting else ""
    job_door = door or (admitting[1] if admitting else None) or ""
    job_id = db.execute(
        _JOB_SQL,
        {"worker": worker_id, "issue": issue_id,
         "desk": desk, "door": job_door,
         "gate": gate_id, "tree": tree[0]},
    ).fetchone()[0]
    db.execute(_LINK_SQL, {"job": job_id, "tree": tree[0]})
    assignment = Assignment(
        job_id=job_id,
        issue_id=issue_id,
        repository_id=repository_id,
        issue_number=number,
        worker_id=worker_id,
        desk=desk,
        door=job_door,
        worktree_queue_id=tree[0],
        worktree_name=tree[1],
        worktree_path=tree[2],
        resource_queue_id=gate_id,
        claimed_at=claimed_at,
    )
    return Seating(
        assignment, None,
        int(issue_id), int(number), int(repository_id))


def assign_next(db, worker_id: int, *, door: str | None = None,
                queue: str | None = None,
                issue_id: int | None = None) -> Assignment | None:
    """Seat one worker: the assignment act, whole.

    One transaction against the domain schema. The
    worker's desk root row is locked first (seatings
    under one desk serialize on it); the claim statement
    chooses and claims; the worktree take and, when
    ``queue`` names one, the resource take follow in
    the same transaction; the Job opens and the tree
    names it back. Any leg standing missing rolls the
    whole act back and the call returns None — the acts
    stand or fall together. On success the act commits
    and returns the :class:`Assignment`.

    ``door`` is the door the seating stands under; an
    assignments entry scoped to another door does not
    admit it, and an unscoped entry admits any door.
    ``queue`` names the resource queue whose standing
    entry gates the claim ('gpu' or 'heavy-cpu', the
    schema's own set); unnamed, the Job carries no gate.

    The act's statements stand in
    :func:`assign_next_in`; this form is its
    transaction discipline over them — the commit on a
    seating, the rollback and None on a leg — unchanged
    from the act as first built.
    """
    try:
        seating = assign_next_in(
            db, worker_id, door=door, queue=queue,
            issue_id=issue_id)
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise
    if seating.assignment is None:
        db.rollback()
        return None
    db.commit()
    return seating.assignment
