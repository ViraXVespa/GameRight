from __future__ import annotations
from .conditions_sql_adoption import _CONDITIONS_VIEW_4
from .conditions_sql_course import (
    _COURSE_SILENCE_BRANCH, _TAKE_SILENCE_BRANCH)
from .conditions_sql_board import _BOARD_RED_BRANCH
from .conditions_sql_cycle import _CYCLE_BRANCH
from .conditions_sql_connections import _CONNECTIONS_BRANCH
from .conditions_sql_hold import _HOLD_BRANCH
from .conditions_sql_stale import _STALE_COURSE_BRANCH


_CONDITIONS_VIEW_0 = """CREATE OR REPLACE VIEW standing_conditions AS
SELECT 'stale-claim' AS condition, 'issues' AS "table",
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
JOIN standing_worker_movements mv ON mv.worker_id = h.id
WHERE i.claimed_by IS NOT NULL
  AND (h.standing IN ('finished', 'died') OR mv.stale)
UNION ALL
SELECT 'orphaned-job', 'work_records', j.id, w.name,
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
JOIN standing_worker_movements mv ON mv.worker_id = w.id
WHERE j.finished_at IS NULL
  AND (w.standing IN ('finished', 'died') OR mv.stale)
UNION ALL
SELECT 'stranded-worktree', 'worktree_queue', q.id, q.name,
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
JOIN standing_worker_movements mv ON mv.worker_id = w.id
WHERE q.state = 'taken'
  AND (j.finished_at IS NOT NULL
       OR w.standing IN ('finished', 'died') OR mv.stale)
UNION ALL
"""


_CONDITIONS_VIEW_1 = """SELECT 'stranded-resource', 'resource_queue', q.id, q.queue,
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
JOIN standing_worker_movements mv ON mv.worker_id = w.id
WHERE q.state = 'started'
  AND (w.standing IN ('finished', 'died') OR mv.stale)
UNION ALL
SELECT 'died-unexpectedly', 'workers', w.id, w.name,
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
JOIN standing_worker_movements mv ON mv.worker_id = w.id
WHERE w.standing = 'open' AND mv.stale
UNION ALL
SELECT 'order-nonconformance', 'work_records', j.id, w.name,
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
        AND l.issue_id IN (i.id, i.parent_id))
UNION ALL
SELECT 'heavy-job-overrun', 'resource_queue', q.id,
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
      ELSE interval '30 minutes' END)
UNION ALL
"""


_CONDITIONS_VIEW_2 = """SELECT 'census-disagreement', 'presentation_state',
       COALESCE((SELECT max(generation)
                 FROM presentation_refreshes), 0),
       'presentation',
       'the domain last moved at '
       || (SELECT max(t) FROM (
               SELECT max(lower(sys_period)) AS t FROM workers
               UNION ALL
               SELECT max(lower(sys_period)) FROM issues
               UNION ALL
               SELECT max(lower(sys_period))
                   FROM pull_requests
               UNION ALL
               SELECT max(GREATEST(started_at,
                   COALESCE(finished_at, started_at)))
                   FROM work_records) m)::text
       || '; the composition last refreshed at '
       || COALESCE((SELECT max(refreshed_at)
                    FROM presentation_refreshes)::text,
                   'never')
       || ' — the composed census stands unrefreshed'
       || ' past its bound behind the domain''s movement',
       (SELECT max(t) FROM (
           SELECT max(lower(sys_period)) AS t FROM workers
           UNION ALL
           SELECT max(lower(sys_period)) FROM issues
           UNION ALL
           SELECT max(lower(sys_period)) FROM pull_requests
           UNION ALL
           SELECT max(GREATEST(started_at, COALESCE(finished_at, started_at))) FROM work_records) m)
FROM (SELECT 1 AS one) anchor
WHERE (SELECT max(t) FROM (
           SELECT max(lower(sys_period)) AS t FROM workers
           UNION ALL
           SELECT max(lower(sys_period)) FROM issues
           UNION ALL
           SELECT max(lower(sys_period)) FROM pull_requests
           UNION ALL
           SELECT max(GREATEST(started_at, COALESCE(finished_at, started_at))) FROM work_records) m)
      > COALESCE((SELECT max(refreshed_at)
                  FROM presentation_refreshes),
                 '-infinity'::timestamptz)
        + interval '300 seconds'
UNION ALL
SELECT 'quiet-seat-residue', 'workers', w.id, w.name,
       'the seat ' || w.name || ' stands open, quiet since '
       || mv.last_movement::text
       || ', with no ground on its row — its quiet reads'
       || ' as the local-course remainder, the ground that'
       || ' states no wait; the row stands open past the'
       || ' family''s quiet bound',
       mv.last_movement
FROM workers w
JOIN standing_worker_movements mv ON mv.worker_id = w.id
JOIN standing_workers sw ON sw.id = w.id
WHERE w.standing = 'open' AND mv.stale
  AND (sw.quiet_kind IS NULL OR sw.quiet_kind = 'local-course')
UNION ALL
SELECT 'unclosed-end', 'workers', w.id, w.name,
       'the seat ' || w.name || '''s end stands observed'
       || ' — the Monitor''s stamp on its row reads it'
       || ' finished at '
       || w.last_seen::text
       || ' — while its row stands open; the close is'
       || ' machinery-owed (GR #1951)',
       w.last_seen
FROM workers w
WHERE w.standing = 'open' AND w.alive IS FALSE
UNION ALL
SELECT 'unclosed-end', 'workers', w.id, w.name,
       'the seat ' || w.name || '''s item '
       || r.owner || '/' || r.name || '#'
       || i.number::text
       || ' stands closed on the board — closed at '
       || i.closed_at::text
       || ', the close and the seat''s row both a full'
       || ' hour standing, no stop holding the seat and'
       || ' no later engagement open — while its row'
       || ' stands open; the close is machinery-owed'
       || ' (GR #2298)',
       i.closed_at
FROM workers w
JOIN LATERAL (
    SELECT j.issue_id FROM work_records j
    WHERE j.worker_id = w.id AND j.finished_at IS NULL
    ORDER BY j.started_at DESC LIMIT 1
) latest ON TRUE
JOIN issues i ON i.id = latest.issue_id
     AND i.state = 'closed'
     AND i.closed_at IS NOT NULL
JOIN repositories r ON r.id = i.repository_id
WHERE w.standing = 'open'
  AND i.closed_at
      < clock_timestamp() - interval '1 hour'
  AND lower(w.sys_period)
      < clock_timestamp() - interval '1 hour'
  AND NOT EXISTS (SELECT 1 FROM flag_stops fs
                  WHERE fs.worker_id = w.id
                    AND fs.cleared_at IS NULL)
  AND NOT EXISTS (SELECT 1 FROM work_records j2
                  JOIN issues i2 ON i2.id = j2.issue_id
                  WHERE j2.worker_id = w.id
                    AND j2.finished_at IS NULL
                    AND (i2.state <> 'closed'
                         OR j2.started_at
                            > i.closed_at))"""


_CONDITIONS_VIEW_3 = """SELECT 'wake-undisposed', 'wake_entries', e.id,
       e.kind || ' wake #' || e.id::text,
       'the ' || e.kind || ' wake — ' || e.subject ||
       ' — entered ' || e.entered_at::text ||
       ' and stands undisposed ' ||
       (floor(extract(epoch FROM (clock_timestamp()
           - e.entered_at)) / 60)::int)::text ||
       ' minutes past its entry, beyond the hour a wake'
       ' stands unclaimed before it names itself; no'
       ' consumer has claimed it (GR #2134)',
       e.entered_at
FROM wake_entries e
WHERE e.disposition IS NULL
  AND e.kind NOT IN ('seat-unrefilled', 'claim-refused')
  AND e.entered_at < clock_timestamp() - interval '1 hour'
"""


_CONDITIONS_VIEW = _CONDITIONS_VIEW_0 + _CONDITIONS_VIEW_1 + _CONDITIONS_VIEW_2 + "\nUNION ALL\n" + _STALE_COURSE_BRANCH + "\nUNION ALL\n" + _CONDITIONS_VIEW_3 + "\nUNION ALL\n" + _CONDITIONS_VIEW_4 + "\nUNION ALL\n" + _COURSE_SILENCE_BRANCH + "\nUNION ALL\n" + _BOARD_RED_BRANCH + "\nUNION ALL\n" + _HOLD_BRANCH + "\nUNION ALL\n" + _CYCLE_BRANCH + "\nUNION ALL\n" + _CONNECTIONS_BRANCH + "\nUNION ALL\n" + _TAKE_SILENCE_BRANCH
