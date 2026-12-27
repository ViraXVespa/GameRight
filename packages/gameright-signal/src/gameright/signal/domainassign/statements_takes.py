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


# The worktree take: the draw over the dispatch-born
# rows (GR #2252, the assigner's evolution off GR
# #2246). Since the pool retired, no act preps a row:
# a course's tree is born at its dispatch, and its
# queue row stands 'taken' from that act, named for
# the course, its Job not yet linked. The seating's
# draw is the repository's oldest dispatch-born row
# standing unlinked — the update re-stamps the state
# it already stands in, which is the row's lock in
# the act's transaction (the take stands as its own
# act, in the standing form), and the act's link
# statement binds the seating's Job to the drawn row.
# The act carries no course input, so the draw takes
# the repository's oldest unlinked row; course-exact
# matching awaits a course input the act does not
# carry (named on GR #2252's Understand).
_WORKTREE_TAKE_SQL = """
UPDATE worktree_queue
SET state = 'taken'
WHERE id = (
    SELECT id FROM worktree_queue
    WHERE state = 'taken' AND job_id IS NULL
      AND repository_id = %(repo)s
    ORDER BY taken_at, id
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
