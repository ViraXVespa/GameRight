from __future__ import annotations
from .conditions_declare import CORRECTED, FIRED, PICTURED, Branch


# The composed state's own standings (GR #2356
# moves them here from conditions_sql's own
# chunks, per kind): the census against its last
# refresh, the quiet seat standing past its bound
# with no ground on its row, the seat whose end
# stands observed while its row stands open, and
# the wake standing undisposed past its hour. The
# census and the quiet seat fire to main through
# the reconciler's pass; the unclosed end carries
# the corrected posture (the pass's fifth
# correction closes the row); the undisposed wake
# stands pictured — its naming is itself the act,
# and its consumer claims it in its own course.
#
# The quiet seat's arm reads the prepared panels
# (GR #2617): the movements panel for the seat's
# last movement and staleness, the workers panel
# for its quiet ground — the arm pictures only
# open workers, and every open worker stands in
# the current set with its ground on the
# prepared row.
_CENSUS_DISAGREEMENT_BRANCH = """SELECT 'census-disagreement', 'presentation_state',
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
        + interval '300 seconds'"""


_QUIET_SEAT_RESIDUE_BRANCH = """SELECT 'quiet-seat-residue', 'workers', w.id, w.name,
       'the seat ' || w.name || ' stands open, quiet since '
       || mv.last_movement::text
       || ', with no ground on its row — its quiet reads'
       || ' as the local-course remainder, the ground that'
       || ' states no wait; the row stands open past the'
       || ' family''s quiet bound',
       mv.last_movement
FROM workers w
JOIN presentation_worker_movements mv ON mv.worker_id = w.id
JOIN presentation_workers sw ON sw.id = w.id
WHERE w.standing = 'open' AND mv.stale
  AND (sw.quiet_kind IS NULL OR sw.quiet_kind = 'local-course')"""


_UNCLOSED_END_BRANCH = """SELECT 'unclosed-end', 'workers', w.id, w.name,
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
       || ', the close and the seat''s engagement both'
       || ' a full hour standing, no stop holding the'
       || ' seat and no other engagement open — while'
       || ' its row stands open; the close is'
       || ' machinery-owed (GR #2298, GR #2469)',
       i.closed_at
FROM workers w
JOIN LATERAL (
    SELECT j.id AS job_id, j.issue_id, j.started_at
    FROM work_records j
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
  AND latest.started_at
      < clock_timestamp() - interval '1 hour'
  AND NOT EXISTS (SELECT 1 FROM flag_stops fs
                  WHERE fs.worker_id = w.id
                    AND fs.cleared_at IS NULL)
  AND NOT EXISTS (SELECT 1 FROM work_records j2
                  JOIN issues i2 ON i2.id = j2.issue_id
                  WHERE j2.worker_id = w.id
                    AND j2.id <> latest.job_id
                    AND j2.finished_at IS NULL
                    AND (i2.state <> 'closed'
                         OR j2.started_at
                            > i.closed_at))"""


_WAKE_UNDISPOSED_BRANCH = """SELECT 'wake-undisposed', 'wake_entries', e.id,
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


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition in conditions_sql discovers
#: them, and the reconciler's firing and
#: escalation sets compose from them.
BRANCHES = (
    Branch("census-disagreement",
           _CENSUS_DISAGREEMENT_BRANCH, FIRED),
    Branch("quiet-seat-residue", _QUIET_SEAT_RESIDUE_BRANCH,
           FIRED),
    Branch("unclosed-end", _UNCLOSED_END_BRANCH, CORRECTED),
    Branch("wake-undisposed", _WAKE_UNDISPOSED_BRANCH,
           PICTURED),
)
