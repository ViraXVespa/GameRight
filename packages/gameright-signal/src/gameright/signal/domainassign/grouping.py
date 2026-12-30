from __future__ import annotations
from .vocabulary import Assignment, GROUPING_UNREADY_LABEL, GroupingHead, GroupingMember, GroupingSeating, LEG_AT_CAP, LEG_CONTENDED, LEG_GATE_EMPTY, LEG_HEAD_UNPREPARED, LEG_MEMBER_STANDING
from .statements import _ADMITTING_FULL_SQL, _ADMITTING_SQL
from .statements_takes import _ASSIGNMENT_WORKTREE_TAKE_SQL, _CLAIM_ONE_SQL, _GROUPING_SQL, _HOLDS_SQL, _JOB_SQL, _LINK_SQL, _MEMBERS_SQL, _RESOURCE_TAKE_SQL, _desk_root, _worker


def staged_grouping(db, worker_id: int, *,
                    door: str | None = None) -> GroupingHead | None:
    """The grouping the draw would take for one
    worker's desk, read without taking (GR #1826): the
    first grouping standing for the desk in the
    record's order — an umbrella whose members the
    desk's relation admits whole, a member standing
    open, none standing claimed — with its members,
    its readiness read off the umbrella's own record,
    the entry that would admit its first open member,
    and the desk's live holds: the reads the seat-refill
    trigger judges readiness and the reserve against
    before it calls the draw. None where no grouping
    stands for the desk. The read takes nothing and
    locks nothing; the draw's own take remains the
    authority, and its account of a failed leg stands
    beside this read in :class:`GroupingSeating`."""
    root = _desk_root(db, worker_id)
    umbrella = db.execute(
        _GROUPING_SQL, {"root": root, "door": door}
    ).fetchone()
    if umbrella is None:
        return None
    umbrella_id, umbrella_number, umbrella_repo = umbrella
    members = tuple(
        GroupingMember(
            issue_id=int(row[0]), issue_number=int(row[1]),
            repository_id=int(row[2]), state=row[3],
            blocked_by=int(row[4]) if row[4] is not None else None,
            can_claim=bool(row[5]))
        for row in db.execute(
            _MEMBERS_SQL, {"umbrella": umbrella_id}).fetchall()
    )
    unready = db.execute(
        "SELECT 1 FROM issue_labels"
        " WHERE issue_id = %s AND label = %s",
        (umbrella_id, GROUPING_UNREADY_LABEL),
    ).fetchone()
    first_open = next(m for m in members if m.state == "open")
    admitting = db.execute(
        _ADMITTING_FULL_SQL,
        {"root": root, "repo": first_open.repository_id,
         "door": door},
    ).fetchone()
    holds = db.execute(_HOLDS_SQL, {"root": root}).fetchone()[0]
    return GroupingHead(
        umbrella_id=int(umbrella_id),
        umbrella_number=int(umbrella_number),
        umbrella_repository_id=int(umbrella_repo),
        ready=unready is None,
        members=members,
        desk=admitting[0] if admitting else "",
        seat_cap=admitting[2] if admitting else None,
        holds=int(holds),
    )


def assign_grouping_in(db, worker_id: int, grouping: GroupingHead, *,
                       door: str | None = None,
                       queue: str | None = None) -> GroupingSeating:
    """Take one grouping whole, in the caller's
    transaction (GR #1826): the assignment act's
    statements per member, committing nothing,
    returning the draw's account of itself — the
    seatings in a :class:`GroupingSeating`, or the leg
    it stood on and the member it names.

    The desk root is locked first, as the act locks
    it; then, for every member standing open, in the
    record's order: the claim taken by the claim
    statement's form narrowed to the member, the
    takeable worktree drawn for the member's repository,
    and the Job opened — the named gate, where one
    stands, taken once for the seating and carried on
    its first Job. A member standing closed is work
    already done and stands passed in the record's
    order, not taken. On a leg the caller rolls its
    transaction back to the savepoint it set before the
    call — the claims and takes stand in the caller's
    transaction until it does, so a grouping is never
    seated in part — and on a seating the caller
    commits. A worker the table does not hold, or one
    standing finished, refuses by name
    (:class:`AssignmentRefusal`), as the act's own form
    refuses."""
    _worker(db, worker_id)
    root = _desk_root(db, worker_id)
    db.execute(
        "SELECT id FROM workers WHERE id = %s FOR UPDATE",
        (root,),
    )
    assignments: list = []
    gate_id = None
    gate_pending = queue is not None
    for member in grouping.open_members:
        claimed = db.execute(
            _CLAIM_ONE_SQL,
            {"worker": worker_id, "root": root, "door": door,
             "issue": member.issue_id},
        ).fetchone()
        if claimed is None:
            standing = db.execute(
                "SELECT state, blocked_by, claimed_by"
                " FROM issues WHERE id = %s",
                (member.issue_id,),
            ).fetchone()
            if standing is None or standing[2] is not None:
                leg = LEG_CONTENDED
            elif standing[0] != "open" or standing[1] is not None:
                leg = LEG_MEMBER_STANDING
            else:
                leg = LEG_AT_CAP
            return GroupingSeating(
                (), leg, member.issue_id, member.issue_number,
                member.repository_id)
        issue_id, repository_id, number, claimed_at = claimed
        tree = db.execute(
            _ASSIGNMENT_WORKTREE_TAKE_SQL,
            {"repo": repository_id, "worker": worker_id}
        ).fetchone()
        if tree is None:
            return GroupingSeating(
                (), LEG_HEAD_UNPREPARED,
                int(issue_id), int(number), int(repository_id))
        job_gate = None
        if gate_pending:
            gate = db.execute(
                _RESOURCE_TAKE_SQL,
                {"queue": queue, "worker": worker_id,
                 "issue": issue_id},
            ).fetchone()
            if gate is None:
                return GroupingSeating(
                    (), LEG_GATE_EMPTY,
                    int(issue_id), int(number), int(repository_id))
            gate_id = gate[0]
            job_gate = gate_id
            gate_pending = False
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
             "gate": job_gate, "tree": tree[0]},
        ).fetchone()[0]
        db.execute(_LINK_SQL, {"job": job_id, "tree": tree[0]})
        assignments.append(Assignment(
            job_id=job_id,
            issue_id=int(issue_id),
            repository_id=int(repository_id),
            issue_number=int(number),
            worker_id=worker_id,
            desk=desk,
            door=job_door,
            worktree_queue_id=tree[0],
            worktree_name=tree[1],
            worktree_path=tree[2],
            resource_queue_id=job_gate,
            claimed_at=claimed_at,
        ))
    return GroupingSeating(
        tuple(assignments), None, None, None, None)
