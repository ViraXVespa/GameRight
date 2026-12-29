from __future__ import annotations
from .conditions_declare import CORRECTED, FIRED, PICTURED, Branch


# The core standings: the branches the conditions
# view first carried, before the family split by
# theme (GR #2356 moves them here from
# conditions_sql's own chunks, per kind). The
# cross-row standings the reconciler's corrections
# answer — a claim held past its holder's end, a
# Job open under a finished worker, a worktree or
# resource entry standing taken or started under
# one — carry the corrected posture; the worker
# standings no pass answers (a death, work outside
# the standing order's pool) stand pictured for a
# reader; the heavy-job bound fires to main,
# because a runaway job cannot cure itself.
#
# The movements arms read the prepared movements
# panel (GR #2617): the movements derivation
# stands paid once, in its own panel's refresh,
# and the arms picture that generation — the
# arms picture workers of every standing, the
# finished and died holders among them, so the
# current-set panel (which excludes the finished
# by design) cannot serve them; the movements
# panel carries every worker, as its source
# view does.
_STALE_CLAIM_BRANCH = """SELECT 'stale-claim' AS condition, 'issues' AS "table",
       i.id AS row_id,
       r.owner || '/' || r.name || '#' || i.number AS key,
       CASE
           WHEN h.standing = 'finished' THEN
               'the holder ' || h.name ||
               ' stands finished; the claim stands'
           WHEN h.standing = 'died' THEN
               'the holder ' || h.name || ' stands died (' ||
               h.exit_state || '); the claim stands'
           ELSE
               'the holder ' || h.name ||
               ' stands open with no sign of life; the claim stands'
       END AS ground,
       CASE WHEN h.standing = 'open' THEN mv.last_movement
            ELSE i.claimed_at END AS since
FROM issues i
JOIN workers h ON h.id = i.claimed_by
JOIN repositories r ON r.id = i.repository_id
JOIN presentation_worker_movements mv ON mv.worker_id = h.id
WHERE i.claimed_by IS NOT NULL
  AND (h.standing IN ('finished', 'died') OR mv.stale)"""


_ORPHANED_JOB_BRANCH = """SELECT 'orphaned-job', 'work_records', j.id, w.name,
       CASE
           WHEN w.standing = 'finished' THEN
               'the worker ' || w.name ||
               ' stands finished; its Job stands open'
           WHEN w.standing = 'died' THEN
               'the worker ' || w.name || ' stands died (' ||
               w.exit_state || '); its Job stands open'
           ELSE
               'the worker ' || w.name ||
               ' stands open with no sign of life; its Job stands open'
       END,
       j.started_at
FROM work_records j
JOIN workers w ON w.id = j.worker_id
JOIN presentation_worker_movements mv ON mv.worker_id = w.id
WHERE j.finished_at IS NULL
  AND (w.standing IN ('finished', 'died') OR mv.stale)"""


_STRANDED_WORKTREE_BRANCH = """SELECT 'stranded-worktree', 'worktree_queue', q.id, q.name,
       CASE
           WHEN j.finished_at IS NOT NULL THEN
               'the Job that took the entry stands finished; ' ||
               'the entry stands taken'
           WHEN w.standing = 'died' THEN
               'the taking Job''s worker ' || w.name ||
               ' stands died (' || w.exit_state ||
               '); the entry stands taken'
           WHEN w.standing = 'finished' THEN
               'the taking Job''s worker ' || w.name ||
               ' stands finished; the entry stands taken'
           ELSE
               'the taking Job''s worker ' || w.name ||
               ' stands open with no sign of life; ' ||
               'the entry stands taken'
       END,
       q.taken_at
FROM worktree_queue q
JOIN work_records j ON j.id = q.job_id
JOIN workers w ON w.id = j.worker_id
JOIN presentation_worker_movements mv ON mv.worker_id = w.id
WHERE q.state = 'taken'
  AND (j.finished_at IS NOT NULL
       OR w.standing IN ('finished', 'died') OR mv.stale)"""


_STRANDED_RESOURCE_BRANCH = """SELECT 'stranded-resource', 'resource_queue', q.id, q.queue,
       CASE
           WHEN w.standing = 'finished' THEN
               'the holding worker ' || w.name ||
               ' stands finished; the started entry stands'
           WHEN w.standing = 'died' THEN
               'the holding worker ' || w.name ||
               ' stands died (' || w.exit_state ||
               '); the started entry stands'
           ELSE
               'the holding worker ' || w.name ||
               ' stands open with no sign of life; ' ||
               'the started entry stands'
       END,
       q.started_at
FROM resource_queue q
JOIN workers w ON w.id = q.worker_id
JOIN presentation_worker_movements mv ON mv.worker_id = w.id
WHERE q.state = 'started'
  AND (w.standing IN ('finished', 'died') OR mv.stale)"""


_DIED_UNEXPECTEDLY_BRANCH = """SELECT 'died-unexpectedly', 'workers', w.id, w.name,
       'the worker ' || w.name ||
       ' died unexpectedly: ' || w.exit_state,
       lower(w.sys_period)
FROM workers w
WHERE w.standing = 'died'
UNION ALL
SELECT 'died-unexpectedly', 'workers', w.id, w.name,
       'the worker ' || w.name ||
       ' stands open with no sign of life — the bounded ' ||
       'form: noticed by reading, as the card''s split states',
       mv.last_movement
FROM workers w
JOIN presentation_worker_movements mv ON mv.worker_id = w.id
WHERE w.standing = 'open' AND mv.stale"""


_ORDER_NONCONFORMANCE_BRANCH = """SELECT 'order-nonconformance', 'work_records', j.id, w.name,
       'the worker ' || w.name || ' stands seated on ' ||
       r.owner || '/' || r.name || '#' || i.number ||
       ' — work outside the pool of the standing order ' ||
       ro.owner || '/' || ro.name || '#' || o.number ||
       ' (the pool: ' || (
           SELECT string_agg(p, ', ' ORDER BY p)
           FROM unnest(o.pool) AS p) ||
       '), opened inside its window',
       j.started_at
FROM work_records j
JOIN workers w ON w.id = j.worker_id
JOIN issues i ON i.id = j.issue_id
JOIN repositories r ON r.id = i.repository_id
JOIN standing_orders o ON o.standing
JOIN repositories ro ON ro.id = o.repository_id
WHERE j.finished_at IS NULL
  AND j.started_at >= o.authored_at
  AND cardinality(o.pool) > 0
  AND (cardinality(o.scope) = 0 OR j.desk = ANY(o.scope))
  AND NOT (j.desk = ANY(o.exceptions))
  AND NOT EXISTS (
      SELECT 1 FROM issue_labels l
      WHERE l.label = ANY(o.pool)
        AND l.issue_id IN (i.id, i.parent_id))
  AND NOT EXISTS (
      SELECT 1 FROM issue_labels l
      WHERE l.label = ANY(o.exceptions)
        AND l.issue_id IN (i.id, i.parent_id))"""


_HEAVY_JOB_OVERRUN_BRANCH = """SELECT 'heavy-job-overrun', 'resource_queue', q.id,
       'heavy-cpu:' || q.kind || ':' || q.id::text,
       'the ' || q.kind || ' job on the heavy-cpu queue'
       || ' (entry ' || q.id::text || ') has run '
       || (floor(extract(epoch FROM (clock_timestamp()
           - q.started_at)) / 60)::int)::text
       || ' minutes, past its class bound of '
       || (CASE q.kind WHEN 'media' THEN 60
                        WHEN 'gate' THEN 10
                        ELSE 30 END)::text
       || ' minutes; the job stands started',
       q.started_at
FROM resource_queue q
WHERE q.queue = 'heavy-cpu' AND q.state = 'started'
  AND q.started_at < clock_timestamp() - (CASE q.kind
      WHEN 'media' THEN interval '60 minutes'
      WHEN 'gate' THEN interval '10 minutes'
      ELSE interval '30 minutes' END)"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition in conditions_sql discovers
#: them, and the reconciler's firing and
#: escalation sets compose from them.
BRANCHES = (
    Branch("stale-claim", _STALE_CLAIM_BRANCH, CORRECTED),
    Branch("orphaned-job", _ORPHANED_JOB_BRANCH, CORRECTED),
    Branch("stranded-worktree", _STRANDED_WORKTREE_BRANCH,
           CORRECTED),
    Branch("stranded-resource", _STRANDED_RESOURCE_BRANCH,
           CORRECTED),
    Branch("died-unexpectedly", _DIED_UNEXPECTEDLY_BRANCH,
           PICTURED),
    Branch("order-nonconformance",
           _ORDER_NONCONFORMANCE_BRANCH, PICTURED),
    Branch("heavy-job-overrun", _HEAVY_JOB_OVERRUN_BRANCH,
           FIRED),
)
