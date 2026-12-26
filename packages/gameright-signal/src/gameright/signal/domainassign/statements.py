from __future__ import annotations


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


# The admitting entry read whole, for the trigger's
# reserve judgement (GR #1826): the entry _ADMITTING_SQL
# names, with its seat cap standing beside its name —
# the cap the claim statement would judge this pick
# against, on the most specific standing relation.
_ADMITTING_FULL_SQL = """
SELECT name, door, seat_cap FROM assignments
WHERE root_worker_id = %(root)s
  AND (repository_id IS NULL OR repository_id = %(repo)s)
  AND (door IS NULL OR door = %(door)s)
ORDER BY (repository_id IS NULL), (door IS NULL), id
LIMIT 1
"""


# The act's pick, read without taking (GR #1826): the
# claim statement's select with the take and the cap
# clause struck — the first issue standing can_claim
# that the desk's relation admits, in the claim's own
# order. What the act would take, before the question
# of whether it may.
_HEAD_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
SELECT cand.id, cand.repository_id, cand.number
FROM issues AS cand
JOIN issue_claim AS c ON c.issue_id = cand.id
WHERE c.can_claim
  AND EXISTS (
      SELECT 1 FROM assignments AS a
      WHERE a.root_worker_id = %(root)s
        AND (a.repository_id IS NULL
             OR a.repository_id = cand.repository_id)
        AND (a.door IS NULL OR a.door = %(door)s)
  )
ORDER BY cand.id
LIMIT 1
"""


# The pick with the cap clause standing, as the claim
# statement judges it: the first admitted issue some
# admitting entry's unreached cap would let the desk
# take. Read after a claim that took nothing, it tells
# a cap's refusal from a locked row's skip.
_TAKEABLE_SQL = """
WITH RECURSIVE desk_tree AS (
    SELECT id FROM workers WHERE id = %(root)s
    UNION ALL
    SELECT w.id FROM workers w JOIN desk_tree t ON w.parent_id = t.id
)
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
"""
