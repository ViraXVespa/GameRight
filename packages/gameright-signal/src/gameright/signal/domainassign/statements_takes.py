from __future__ import annotations
from .vocabulary import AssignmentRefusal
from .statements import _ROOT_SQL


# The grouping pick (GR #1826, the revised draw): the
# first umbrella, in the record's standing order, that
# stands as a grouping for this desk — the umbrella
# standing open, a member standing open, no member
# standing claimed (a claimed member is a grouping
# already taken, not one standing for the draw), and
# every member admitted by the desk's relation under
# the door narrowing, in the claim statement's own
# admission form. The pick reads the derived parentage
# alone; no grouping is recorded anywhere in this
# layer for it to read instead.
_GROUPING_SQL = """
SELECT u.id, u.number, u.repository_id
FROM issues AS u
WHERE u.state = 'open'
  AND EXISTS (
      SELECT 1 FROM issues AS m WHERE m.parent_id = u.id)
  AND EXISTS (
      SELECT 1 FROM issues AS m
      WHERE m.parent_id = u.id AND m.state = 'open')
  AND NOT EXISTS (
      SELECT 1 FROM issues AS m
      WHERE m.parent_id = u.id
        AND m.claimed_by IS NOT NULL)
  AND NOT EXISTS (
      SELECT 1 FROM issues AS m
      WHERE m.parent_id = u.id
        AND NOT EXISTS (
            SELECT 1 FROM assignments AS a
            WHERE a.root_worker_id = %(root)s
              AND (a.repository_id IS NULL
                   OR a.repository_id = m.repository_id)
              AND (a.door IS NULL OR a.door = %(door)s)
        )
  )
ORDER BY u.id
LIMIT 1
"""


# A grouping's members, in the record's order, with
# the claim derivation's standing for each.
_MEMBERS_SQL = """
SELECT m.id, m.number, m.repository_id, m.state,
       m.blocked_by, c.can_claim
FROM issues AS m
JOIN issue_claim AS c ON c.issue_id = m.id
WHERE m.parent_id = %(umbrella)s
ORDER BY m.id
"""


# The claim statement narrowed to one named member of
# a grouping: the same choosing-and-claiming form —
# the view's derivation, the desk's relation, the cap
# clause read inside the act — with the pick standing
# on the member the grouping names. FOR UPDATE's skip
# stands in the take's own claimed_by IS NULL, as the
# act's form carries it: against a live hold the
# statement changes zero rows.
_CLAIM_ONE_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
UPDATE issues AS i
SET claimed_by = %(worker)s, claimed_at = clock_timestamp()
WHERE i.id = %(issue)s
  AND i.claimed_by IS NULL
  AND EXISTS (
      SELECT 1 FROM issue_claim AS c
      WHERE c.issue_id = i.id AND c.can_claim
  )
  AND EXISTS (
      SELECT 1 FROM assignments AS a
      WHERE a.root_worker_id = %(root)s
        AND (a.repository_id IS NULL
             OR a.repository_id = i.repository_id)
        AND (a.door IS NULL OR a.door = %(door)s)
        AND (a.seat_cap IS NULL OR (
            SELECT count(*) FROM issues AS h
            WHERE h.claimed_by IN (SELECT id FROM desk_tree)
        ) < a.seat_cap)
  )
RETURNING i.id, i.repository_id, i.number, i.claimed_at
"""


# The desk tree's live claim holds, counted as the
# claim statement counts them.
_HOLDS_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
SELECT count(*) FROM issues AS h
WHERE h.claimed_by IN (SELECT id FROM desk_tree)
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


# The assignment act's worktree draw, in its
# reconciled standing (GR #2246, against GR #2252's
# re-derivation): the draw takes the oldest row
# standing in either of the queue's two takeable
# standings — 'prepped', the pool's stock (the take
# above's form), or 'taken' with no Job linked: a
# row the dispatch took and bound to its course
# whose Job the emission's ingestion had not yet
# opened, standing for this act to link in the same
# transaction (the link is what removes it from the
# takeable set, so the draw never hands one tree to
# two seatings). taken_at is stamped only where it
# does not stand, so a dispatch-bound row keeps its
# take's moment. The bare take above does not read
# the taken standing: a take with no Job to link
# would hand the same row out twice.
_ASSIGNMENT_WORKTREE_TAKE_SQL = """
UPDATE worktree_queue
SET state = 'taken',
    taken_at = COALESCE(taken_at, clock_timestamp())
WHERE id = (
    SELECT id FROM worktree_queue
    WHERE repository_id = %(repo)s
      AND (state = 'prepped'
           OR (state = 'taken' AND job_id IS NULL))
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
