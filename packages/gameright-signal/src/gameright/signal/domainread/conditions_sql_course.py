from __future__ import annotations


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
_COURSE_SILENCE_BRANCH = """SELECT 'open-course-silence', 'workers', w.id, w.name,
       'the seat ' || w.name || ' stands observed standing, '
       || 'its last act at ' || w.last_seen::text
       || ', silent past the hour while its course stands '
       || 'open on ' || course.ref || ' — its turn has gone '
       || 'quiet against open work; the stall keys on the '
       || 'silence, not on any death (GR #2182)',
       w.last_seen
FROM workers w
JOIN standing_workers sw ON sw.id = w.id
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
JOIN standing_workers sw ON sw.id = w.id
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
