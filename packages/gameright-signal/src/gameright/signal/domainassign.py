"""Claiming and assignment (GR #1766): the assignment
act of the settled SQL design, as one atomic call
against the domain schema (GR #1764).

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper). Its prod named
what the draft had left unwritten — verbatim: "did you
think about how a worker gets assigned an issue? Like...
How it should be a simple, automatic call against the
db...?" This module is that call. Her seating direction
governs its standing (verbatim, 2026-12-21): "It should
be self seating for remote agent surfaces, with
assignment managed by the issues board and proper
triaging." A surface seats itself by invoking the act
against its own connection; no desk-side seating
procedure stands between the worker and the call, and
no CLI command stands over it — the design names a call
against the database, and the callable is the surface.

The act, :func:`assign_next`, is one transaction:

- **The desk is locked, then read.** The seating
  worker's desk is the root of its parentage chain (a
  desk is the workers table's root row; there is no
  desks table). The act locks the root's row for the
  transaction, so seatings under one desk serialize on
  it and the limits the act reads are the limits that
  stand when it commits; seatings under different desks
  proceed in parallel.
- **Choosing and claiming are one statement.** A single
  UPDATE selects the next issue standing ``can_claim``
  for the worker's desk and door — the ``issue_claim``
  view's derivation, narrowed by the assignments table
  to this desk's relation: an entry naming the desk's
  root, the issue's repository (or standing unbound),
  and the asked door (or standing unscoped), whose
  seat cap the desk's live holds have not reached —
  and stamps ``claimed_by`` / ``claimed_at`` on that
  row in the same statement, ``FOR UPDATE SKIP LOCKED``
  on the pick, ``claimed_by IS NULL`` on the take, so
  a take against a live hold changes zero rows and two
  seatings can never take the same issue. The claim
  pair's movement closes the issue's prior version
  into its history twin, in the same transaction, by
  the schema's own trigger: past holders are the
  twin's record, and there is no claims table.
- **The worktree is taken in the same transaction.**
  The next ``prepped`` entry in ``worktree_queue`` for
  the claimed issue's repository, taken by the queue
  form (``UPDATE … WHERE state = 'prepped' …
  FOR UPDATE SKIP LOCKED … RETURNING``). An entry
  stands in that queue only once its preparation is
  done — assignment sends the worker to a prepped
  worktree; it does not seat the worker and then
  prepare one (the Author's direction, GR #1760). No
  prepped worktree standing, no issue taken: the acts
  stand or fall together, as the transaction they are.
- **The gate is taken in the same transaction.** When
  the seating names a resource queue, the next
  ``queued`` entry standing for it (an entry naming
  this worker, or naming none) is taken in the queue
  form and stands ``started`` — and no standing entry
  means no seating, on the same stand-or-fall terms.
- **The Job opens in the same transaction.** The
  ``work_records`` row — the worker's unit of work,
  where the name Job belongs — carrying the desk and
  door as they stood (the desk named by the assignments
  entry that admitted the claim), the resource_queue
  entry that gated the claim and the worktree_queue
  entry it was sent to as its foreign keys; the tree's
  row names the Job back. Choosing, claiming, the
  worktree, the gate, and the work record are one
  atomic act: no separate claim step, no second store
  to consult, no window where two seatings take the
  same issue, and no seat idling while its tree is
  made ready.

The queues' takes also stand as their own acts —
:func:`take_worktree_entry` and :func:`take_resource_entry`,
each the same UPDATE form, each its own transaction —
for the callers whose work is the take alone.

What stands here is the acts and their proofs only:
no writer fills these tables (the write side is
GR #1765), no reader composes them (the read layer is
GR #1767), and nothing here touches a live deployment.
The connection is the caller's, on the flagship's
terms, as the schema's own module stands. The draft's
four open questions stand open; this build settles
none of them.
"""

from __future__ import annotations

from dataclasses import dataclass


class AssignmentRefusal(RuntimeError):
    """A seating that cannot stand, in plain words: a
    worker the table does not hold, or one whose
    standing is finished. A seating that merely finds
    no work standing for it is not a refusal — the act
    returns None, as a queue's take does."""


@dataclass(frozen=True)
class Assignment:
    """One seating, as the act opened it: the issue
    claimed, the Job's row, and the two queue entries
    the Job carries — the gate that admitted the claim
    and the prepped worktree the worker was sent to."""

    job_id: int
    issue_id: int
    repository_id: int
    issue_number: int
    worker_id: int
    desk: str
    door: str
    worktree_queue_id: int
    worktree_name: str
    worktree_path: str
    resource_queue_id: int | None
    claimed_at: object


# The seating worker's desk: the root of its parentage
# chain, read by walking the relative key up. The chain
# is short (a desk, its seats, their sub-seats); the
# walk is the read the two-column form names.
_ROOT_SQL = """
WITH RECURSIVE chain AS (
    SELECT id, parent_id FROM workers WHERE id = %(worker)s
    UNION ALL
    SELECT w.id, w.parent_id
    FROM workers w JOIN chain c ON w.id = c.parent_id
)
SELECT id FROM chain WHERE parent_id IS NULL
"""

# Choosing and claiming, one statement — the settled
# form. The pick reads the issue_claim view's
# derivation narrowed to this desk's relation in the
# assignments table: an entry naming the desk's root,
# the candidate's repository or standing unbound, the
# asked door or standing unscoped, and a seat cap the
# desk's live holds have not reached (a NULL cap is no
# cap). FOR UPDATE OF the candidate, SKIP LOCKED: a
# row another seating is taking is skipped, never
# waited on and never taken twice. The take's own
# claimed_by IS NULL is the never-displace rule in its
# structural form — against a live hold the statement
# changes zero rows. The desk_tree the cap counts is
# the WITH's own, so the cap the statement reads is
# read inside the act, under the root row's lock.
_CLAIM_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
UPDATE issues AS i
SET claimed_by = %(worker)s, claimed_at = clock_timestamp()
WHERE i.id = (
    SELECT cand.id
    FROM issues AS cand
    JOIN issue_claim AS c ON c.issue_id = cand.id
    WHERE c.can_claim
      AND EXISTS (
          SELECT 1 FROM assignments AS a
          WHERE a.root_worker_id = %(root)s
            AND (a.repository_id IS NULL
                 OR a.repository_id = cand.repository_id)
            AND (a.door IS NULL OR a.door = %(door)s)
            AND (a.seat_cap IS NULL OR (
                SELECT count(*) FROM issues AS h
                WHERE h.claimed_by IN (SELECT id FROM desk_tree)
            ) < a.seat_cap)
      )
    ORDER BY cand.id
    LIMIT 1
    FOR UPDATE OF cand SKIP LOCKED
)
AND i.claimed_by IS NULL
RETURNING i.id, i.repository_id, i.number, i.claimed_at
"""

# The entry that admitted the claim, read back for the
# Job's desk and door as they stood: the assignments
# table is where desks stand named, so the record takes
# its naming from the relation itself. A repository-
# bound entry names the desk for this claim ahead of an
# unbound one, a door-bound ahead of an unscoped one —
# the most specific standing relation is the one that
# admitted it.
_ADMITTING_SQL = """
SELECT name, door FROM assignments
WHERE root_worker_id = %(root)s
  AND (repository_id IS NULL OR repository_id = %(repo)s)
  AND (door IS NULL OR door = %(door)s)
ORDER BY (repository_id IS NULL), (door IS NULL), id
LIMIT 1
"""

# The worktree take: the documented queue form. An
# entry stands 'prepped' only once its preparation is
# done; the take is oldest-prepped first.
_WORKTREE_TAKE_SQL = """
UPDATE worktree_queue
SET state = 'taken', taken_at = clock_timestamp()
WHERE id = (
    SELECT id FROM worktree_queue
    WHERE state = 'prepped' AND repository_id = %(repo)s
    ORDER BY prepped_at, id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id, name, path
"""

# The resource take, the same form: the next queued
# entry in the named queue that stands for this worker
# (an entry naming the worker, or naming none), oldest
# first, standing 'started' with its worker and issue
# stamped.
_RESOURCE_TAKE_SQL = """
UPDATE resource_queue
SET state = 'started', started_at = clock_timestamp(),
    worker_id = %(worker)s, issue_id = %(issue)s
WHERE id = (
    SELECT id FROM resource_queue
    WHERE queue = %(queue)s AND state = 'queued'
      AND (worker_id IS NULL OR worker_id = %(worker)s)
    ORDER BY queued_at, id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
RETURNING id
"""

_JOB_SQL = """
INSERT INTO work_records
    (worker_id, issue_id, desk, door,
     resource_queue_id, worktree_queue_id)
VALUES (%(worker)s, %(issue)s, %(desk)s, %(door)s,
        %(gate)s, %(tree)s)
RETURNING id
"""

_LINK_SQL = """
UPDATE worktree_queue SET job_id = %(job)s WHERE id = %(tree)s
"""


def _worker(db, worker_id: int):
    row = db.execute(
        "SELECT id, standing FROM workers WHERE id = %s",
        (worker_id,),
    ).fetchone()
    if row is None:
        raise AssignmentRefusal(
            f"no worker stands with id {worker_id} — "
            "a seating names a worker the table holds"
        )
    if row[1] != "open":
        raise AssignmentRefusal(
            f"worker {worker_id} stands {row[1]} — "
            "a finished worker takes no seating"
        )
    return row


def _desk_root(db, worker_id: int) -> int:
    row = db.execute(_ROOT_SQL, {"worker": worker_id}).fetchone()
    return row[0]


def assign_next(db, worker_id: int, *, door: str | None = None,
                queue: str | None = None) -> Assignment | None:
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
    """
    try:
        _worker(db, worker_id)
        root = _desk_root(db, worker_id)
        db.execute(
            "SELECT id FROM workers WHERE id = %s FOR UPDATE",
            (root,),
        )
        claimed = db.execute(
            _CLAIM_SQL,
            {"worker": worker_id, "root": root, "door": door},
        ).fetchone()
        if claimed is None:
            db.rollback()
            return None
        issue_id, repository_id, number, claimed_at = claimed
        tree = db.execute(
            _WORKTREE_TAKE_SQL, {"repo": repository_id}
        ).fetchone()
        if tree is None:
            db.rollback()
            return None
        gate_id = None
        if queue is not None:
            gate = db.execute(
                _RESOURCE_TAKE_SQL,
                {"queue": queue, "worker": worker_id,
                 "issue": issue_id},
            ).fetchone()
            if gate is None:
                db.rollback()
                return None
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
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise
    return Assignment(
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


def take_worktree_entry(db, repository_id: int) -> dict | None:
    """The worktree take as its own act: the next
    prepped entry for the repository, standing 'taken',
    committed — or None when no prepped entry stands.
    The Job that takes it in the assignment act links
    itself in the same transaction there; a caller
    taking a tree alone names its Job on the row when
    the Job opens."""
    try:
        row = db.execute(
            _WORKTREE_TAKE_SQL, {"repo": repository_id}
        ).fetchone()
        if row is None:
            db.rollback()
            return None
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        raise
    return {"id": row[0], "name": row[1], "path": row[2]}


def take_resource_entry(db, queue: str, *, worker_id: int | None = None,
                        issue_id: int | None = None) -> dict | None:
    """The resource take as its own act: the next queued
    entry in the named queue standing for the named
    worker (or naming none), standing 'started',
    committed — or None when no entry stands. The
    worker and issue the entry is stamped with are the
    act's own when named, else the entry's standing
    worker and no issue."""
    try:
        row = db.execute(
            """
            UPDATE resource_queue
            SET state = 'started',
                started_at = clock_timestamp(),
                worker_id = COALESCE(%(worker)s::bigint, worker_id),
                issue_id = %(issue)s::bigint
            WHERE id = (
                SELECT id FROM resource_queue
                WHERE queue = %(queue)s AND state = 'queued'
                  AND (%(worker)s::bigint IS NULL OR worker_id IS NULL
                       OR worker_id = %(worker)s::bigint)
                ORDER BY queued_at, id
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING id, worker_id, issue_id
            """,
            {"queue": queue, "worker": worker_id,
             "issue": issue_id},
        ).fetchone()
        if row is None:
            db.rollback()
            return None
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
        raise
    return {"id": row[0], "worker_id": row[1], "issue_id": row[2]}
