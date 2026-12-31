from __future__ import annotations
from datetime import timedelta
from .conditions_declare import FIRED, PICTURED, Branch


# The open-course-silence branches (GR #2182): silence
# against an open course, the condition the standing
# set lacked. The set's other worker conditions key on
# the reported row — quiet-seat-residue on the row's
# reported movements gone stale at the backstop age,
# died-unexpectedly's bounded form pictured on the same
# clock. These branches key on the row's own liveness
# stamp (GR #2239): the Monitor writes alive and
# last-seen onto the worker row at observation, and
# the legs read the stamp joined to the seat's course
# standing open in the layer — the derivation over the
# observation rows at read that first carried them
# stands retired here, replaced by the column. Two
# legs, each on its own ground, neither borrowing the
# other's evidence:
#
# - the stall: the stamp reads alive, its last-seen
#   past the hour — past the longest silence a live
#   seat has shown between its movements (GR #1365's
#   weighing, some forty minutes) at the wake layer's
#   standing bound, inside the stale age's backstop —
#   while an open Job's issue stands open. A named
#   wait (direction, host-queue, ci, merge) explains a
#   quiet and is not a stall; an uncleared flag stop
#   is worker-stopped's species; a desk root stands
#   open by design. The ground states the course; it
#   claims a silence, never a death.
# - the never-stood: a row claimed past the
#   observation bound with its course open, and no
#   stamp on the row — the feed states no act for
#   the worker's name, stated by the stamp's absence.
#   Its bound is proportioned to the observation
#   interval, not the silence hour (GR #2285): a seat
#   that has shown no act has no silence between
#   movements to weigh — the measure is the feed's
#   own chance to state it, three whole-root
#   reconciliations at the Monitor's backstop
#   interval (120 seconds), 360 seconds in all. The
#   hour this leg first carried priced a killed
#   seat's invisibility at the stall's measure and
#   left the stop unnamed for up to an hour, by
#   construction (GR #2282's specimens: a seat
#   killed inside its first sweep, and standing
#   seats the feed never stated at any lifetime).
#   Its ground states the divergence as itself — a
#   claim standing unobserved; the feed's supply is
#   partial (a seat that neither backgrounds an
#   exec nor overflows a result writes nothing), so
#   the picture names the divergence, not a death.
#   The process read that would state a runtime
#   seat's death — a process identity written at
#   spawn, its exit reaped — stands in no store the
#   layer reads; the leg's design and that boundary
#   stand in the Surface Monitor's record
#   (GR #1069, #1584, #1822, re-derived on GR #2182's
#   face).
#
# - the stranded take (GR #2326): the course's
#   claim standing in the desk queue. A taken
#   desk_queue row past the hour with no finish
#   stands pictured under its own kind beside
#   stranded-worktree and stranded-resource: the
#   take path derives no worker row (GR #2304),
#   so neither silence leg's evidence stands for
#   it — no liveness stamp, no claim of the
#   family's kind — and a take is not a seat stop,
#   so the kind stands outside the pass's firing
#   and escalation sets, its consumer the desk by
#   reading and its cure the desk's own acts, the
#   finish or the hold the same card lands. Its
#   bound is the family's standing hour, the span
#   a wake stands unclaimed before it names itself
#   (GR #2134): the specimen it answers stood
#   taken some eighteen hours before an Author's
#   screenshot found it, and the hour names a take
#   inside the working stretch that took it. Its
#   ground claims a take standing past its bound,
#   never a session ended — no store the layer
#   reads states one.
#
# The silence legs read the prepared workers
# panel for the seat's quiet ground (GR #2617):
# the legs picture only open workers, and every
# open worker stands in the current set with
# its ground on the prepared row — the legs
# picture the workers panel's generation, as
# the conditions panel's other prepared reads
# picture theirs.
_COURSE_SILENCE_BRANCH = """SELECT 'open-course-silence', 'workers', w.id, w.name,
       'the seat ' || w.name || ' stands observed standing, '
       || 'its last act at ' || w.last_seen::text
       || ', silent past the hour while its course stands '
       || 'open on ' || course.ref || ' — its turn has gone '
       || 'quiet against open work; the stall keys on the '
       || 'silence, not on any death (GR #2182)',
       w.last_seen
FROM workers w
JOIN standing_current_workers sw ON sw.id = w.id
JOIN LATERAL (
    SELECT r.owner || '/' || r.name || '#' || i.number AS ref
    FROM work_records j
    JOIN issues i ON i.id = j.issue_id
    JOIN repositories r ON r.id = i.repository_id
    WHERE j.worker_id = w.id AND j.finished_at IS NULL
      AND i.state = 'open'
    ORDER BY j.started_at
    LIMIT 1
) course ON true
WHERE w.standing = 'open' AND w.alive IS TRUE
  AND w.last_seen
      < clock_timestamp() - interval '1 hour'
  AND (sw.quiet_kind IS NULL OR sw.quiet_kind = 'local-course')
  AND NOT EXISTS (
      SELECT 1 FROM assignments a
      WHERE a.root_worker_id = w.id)
  AND NOT EXISTS (
      SELECT 1 FROM flag_stops f
      WHERE f.worker_id = w.id AND f.cleared_at IS NULL)
UNION ALL
SELECT 'open-course-silence', 'workers', w.id, w.name,
       'the seat ' || w.name || ' stands claimed from '
       || lower(w.sys_period)::text || ' with its course '
       || 'open on ' || course.ref || ', and the feed '
       || 'states no act for it past three observation '
       || 'sweeps — a claim standing unobserved; the '
       || 'feed''s supply is partial, so the picture '
       || 'names the divergence, not a death '
       || '(GR #2182, #2285)',
       lower(w.sys_period)
FROM workers w
JOIN standing_current_workers sw ON sw.id = w.id
JOIN LATERAL (
    SELECT r.owner || '/' || r.name || '#' || i.number AS ref
    FROM work_records j
    JOIN issues i ON i.id = j.issue_id
    JOIN repositories r ON r.id = i.repository_id
    WHERE j.worker_id = w.id AND j.finished_at IS NULL
      AND i.state = 'open'
    ORDER BY j.started_at
    LIMIT 1
) course ON true
WHERE w.standing = 'open'
  AND lower(w.sys_period)
      < clock_timestamp() - interval '360 seconds'
  AND w.last_seen IS NULL
  AND (sw.quiet_kind IS NULL OR sw.quiet_kind = 'local-course')
  AND NOT EXISTS (
      SELECT 1 FROM assignments a
      WHERE a.root_worker_id = w.id)
  AND NOT EXISTS (
      SELECT 1 FROM flag_stops f
      WHERE f.worker_id = w.id AND f.cleared_at IS NULL)"""


_TAKE_SILENCE_BRANCH = """SELECT 'stranded-take', 'desk_queue', q.id, q.desk,
       'the desk ' || q.desk || '''s item at position '
       || q.position::text || ' — ' || q.item
       || ' — stands taken since ' || q.taken_at::text
       || ', past the hour, with no finish standing: '
       || 'the take stands, and no store the layer '
       || 'reads states its session''s end — the '
       || 'picture names a take standing past its '
       || 'bound, not a session ended; the desk''s '
       || 'cure is its own acts, the finish or the '
       || 'hold (GR #2326)',
       q.taken_at
FROM desk_queue q
WHERE q.state = 'taken'
  AND q.taken_at
      < clock_timestamp() - interval '1 hour'"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition in conditions_sql discovers
#: them, and the reconciler's firing and
#: escalation sets compose from them — the
#: silence's escalation lead-in is the hour its
#: since already waits (GR #2254); the stranded
#: take stands pictured, outside the firing, as
#: its branch's own comment states.
BRANCHES = (
    Branch("open-course-silence", _COURSE_SILENCE_BRANCH,
           FIRED, escalate_lead=timedelta(hours=1)),
    Branch("stranded-take", _TAKE_SILENCE_BRANCH, PICTURED),
)
