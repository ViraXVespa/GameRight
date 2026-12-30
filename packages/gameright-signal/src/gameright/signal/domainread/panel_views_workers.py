from __future__ import annotations
from .notify import STALE_AGE_SECONDS


_PANEL_VIEW_PART_0 = (
    (
        # A worker's movements, and the aged standing
        # read off them (GR #1822): the last movement is
        # the newest trace the worker leaves anywhere in
        # the record — its row's own current version,
        # its Jobs' starts and finishes, its claims'
        # taken-ats, its flag stops' stops and clears —
        # and the head is the record's own latest such
        # movement. The session record's acts stand in
        # the trace set (GR #2857): the newest
        # surface_observations moment under the
        # worker's name — the acts the Surface Monitor
        # derives from the worker's own session record,
        # in its own course — so a seat inside a build
        # span, performing no record act while its
        # session acts on, reads its last movement at
        # its session's latest act, not at its last
        # emission-shaped act. The emission record
        # stands for claims and finishes; the movement
        # time is the Monitor's derivation's to state.
        # A worker no observation stands under gains
        # nothing from the term and derives as it
        # always has. A desk root's movement stands in
        # the same derivation (GR #2871): a root has no
        # session of its own in the record — no
        # observation stands under a desk's name, and
        # its own row's traces end at its creation —
        # while its recorded activity stands whole
        # under its tree, in its workers' movements
        # above. A root's last movement is therefore
        # the greatest of its own traces and its
        # tree's movements (the ancestor chain
        # standing_workers walks, read back over the
        # tree), so the desk's stamp is a derivation
        # over its recorded activity and moves when
        # that activity moves, automatically — the
        # Author's test (2026-12-30): the timestamp
        # updates with the recorded activity, or the
        # form is the defect. No writer keeps it
        # current; the derivation is the keeping.
        # A worker shows no sign of life when
        # it stands open, stands
        # under no open flag stop (a stopped worker never
        # ages, GR #1693: the stop explains the silence),
        # and its last movement stands more than the
        # stale age behind the head. A desk root is no
        # exception (GR #2871): it ages on its tree's
        # movement as any worker ages on its own — the
        # old form exempted the roots wholesale and
        # called a three-day-old stamp fresh on the
        # exemption; the cured form states a silent
        # tree's silence as stale, on the root's row. The trace set is
        # the movement the house already reads (GR
        # #1931): beside the traces above, the pull
        # requests the worker holds or its Jobs name —
        # their record's own updated_at, which moves
        # as their checks land and their state turns —
        # the host queue's rows for the worker (queued,
        # started, finished: a job standing in the
        # queue is the worker's work moving off this
        # record's surface), and its claimed issues'
        # updated_at. A wait the record can see is
        # movement; the stamp understates only what
        # leaves no trace at all, and that remainder is
        # the quiet ground's to state (standing_workers,
        # below).
        "standing_worker_movements",
        f"""CREATE OR REPLACE VIEW standing_worker_movements AS
WITH RECURSIVE chain AS (
    SELECT id AS worker_id, id AS ancestor_id, parent_id
    FROM workers
    UNION ALL
    SELECT c.worker_id, w.id, w.parent_id
    FROM chain c JOIN workers w ON w.id = c.parent_id
),
own AS (
    SELECT w.id AS worker_id,
           GREATEST(
               lower(w.sys_period),
               COALESCE((
                   SELECT max(GREATEST(j.started_at,
                       COALESCE(j.finished_at, j.started_at)))
                   FROM work_records j
                   WHERE j.worker_id = w.id), lower(w.sys_period)),
               COALESCE((
                   SELECT max(i.claimed_at) FROM issues i
                   WHERE i.claimed_by = w.id), lower(w.sys_period)),
               COALESCE((
                   SELECT max(GREATEST(f.stopped_at,
                       COALESCE(f.cleared_at, f.stopped_at)))
                   FROM flag_stops f
                   WHERE f.worker_id = w.id), lower(w.sys_period)),
               COALESCE((
                   SELECT max(p.updated_at) FROM pull_requests p
                   WHERE p.worker_id = w.id
                      OR p.id IN (
                          SELECT j.pull_request_id FROM work_records j
                          WHERE j.worker_id = w.id
                            AND j.pull_request_id IS NOT NULL)
               ), lower(w.sys_period)),
               COALESCE((
                   SELECT max(GREATEST(q.queued_at,
                       COALESCE(q.started_at, q.queued_at),
                       COALESCE(q.finished_at, q.queued_at)))
                   FROM resource_queue q
                   WHERE q.worker_id = w.id), lower(w.sys_period)),
               COALESCE((
                   SELECT max(i.updated_at) FROM issues i
                   WHERE i.claimed_by = w.id), lower(w.sys_period)),
               COALESCE((
                   SELECT max(o.occurred_at)
                   FROM surface_observations o
                   WHERE o.worker = w.name), lower(w.sys_period))
           ) AS last_movement
    FROM workers w
),
tree AS (
    SELECT c.ancestor_id AS root_id,
           max(o.last_movement) AS tree_movement
    FROM chain c
    JOIN own o ON o.worker_id = c.worker_id
    WHERE c.parent_id IS NULL
    GROUP BY c.ancestor_id
),
movements AS (
    SELECT o.worker_id,
           GREATEST(
               o.last_movement,
               COALESCE(t.tree_movement, o.last_movement)
           ) AS last_movement
    FROM own o
    LEFT JOIN tree t ON t.root_id = o.worker_id
),
head AS (
    SELECT max(last_movement) AS head_moment FROM movements
)
SELECT m.worker_id, m.last_movement, h.head_moment,
       (w.standing = 'open'
        AND NOT EXISTS (
            SELECT 1 FROM flag_stops f
            WHERE f.worker_id = w.id AND f.cleared_at IS NULL)
        AND h.head_moment - m.last_movement
            > interval '{int(STALE_AGE_SECONDS)} seconds') AS stale
FROM movements m
JOIN head h ON true
JOIN workers w ON w.id = m.worker_id""",
    ),
    (
        # The worker rows the surfaces read, with the
        # quiet's ground stated on the row (GR #1931):
        # an open worker's wait has a kind and an
        # object, derived from the record in the order
        # the waits bind — a direction relay standing
        # (direction, its entry), a job standing in the
        # host queue (host-queue, the queue's row), an
        # open pull request whose checks stand unsettled
        # (ci, the request), an open pull request
        # standing settled (merge, the request), and
        # what remains: work on the seat's own machine,
        # leaving no trace in this record by its nature
        # (local-course, the item it stands on). The
        # ground is derived for every open worker, so a
        # surface rendering the quiet — above all the
        # stale flag — renders the ground beside it, and
        # quiet never reads as idleness over working
        # work. A closed row carries no ground: its
        # standing is its own statement. The row's
        # own liveness stamp (GR #2239 — alive and
        # last-seen, written by the Monitor at
        # observation) rides this view unchanged:
        # the served state carries it beside the
        # quiet ground, the one an observation and
        # the other the record.
        "standing_workers",
        """CREATE OR REPLACE VIEW standing_workers AS
WITH RECURSIVE chain AS (
    SELECT id AS worker_id, id AS ancestor_id, parent_id
    FROM workers
    UNION ALL
    SELECT c.worker_id, w.id, w.parent_id
    FROM chain c JOIN workers w ON w.id = c.parent_id
),
roots AS (
    SELECT worker_id, ancestor_id AS desk_id
    FROM chain WHERE parent_id IS NULL
),
worker_prs AS (
    SELECT w2.id AS worker_id, p.id AS pr_id, p.repository_id,
           p.number, p.updated_at,
           (p.checks <> '{}'::jsonb AND NOT EXISTS (
               SELECT 1 FROM jsonb_each(p.checks) n
               CROSS JOIN LATERAL jsonb_each(
                   CASE WHEN jsonb_typeof(n.value)
                             = 'object'
                             AND n.value ? 'state'
                        THEN jsonb_build_object(
                                 '', n.value)
                        ELSE n.value END) e
               WHERE e.value->>'state' IS DISTINCT
                     FROM 'completed')) AS settled
    FROM workers w2
    JOIN pull_requests p ON p.state = 'open' AND (
        p.worker_id = w2.id OR p.id IN (
            SELECT j.pull_request_id FROM work_records j
            WHERE j.worker_id = w2.id AND j.finished_at IS NULL
              AND j.pull_request_id IS NOT NULL))
)
SELECT w.id, w.name, w.kind, w.standing, w.current_item,
       w.parent_id, w.level,
       r.desk_id, d.name AS desk_name,
       w.direction_relay_id,
       (w.direction_relay_id IS NOT NULL) AS direction_requested,
       w.exit_state,
       w.alive, w.last_seen,
       mv.stale,
       CASE WHEN mv.stale THEN mv.last_movement END AS stale_since,
       mv.last_movement,
       CASE
           WHEN w.standing <> 'open' THEN NULL
           WHEN w.direction_relay_id IS NOT NULL THEN 'direction'
           WHEN EXISTS (
               SELECT 1 FROM resource_queue q
               WHERE q.worker_id = w.id
                 AND q.state IN ('queued', 'started'))
               THEN 'host-queue'
           WHEN EXISTS (
               SELECT 1 FROM worker_prs wp
               WHERE wp.worker_id = w.id AND NOT wp.settled)
               THEN 'ci'
           WHEN EXISTS (
               SELECT 1 FROM worker_prs wp
               WHERE wp.worker_id = w.id AND wp.settled)
               THEN 'merge'
           ELSE 'local-course'
       END AS quiet_kind,
       CASE
           WHEN w.standing <> 'open' THEN NULL
           WHEN w.direction_relay_id IS NOT NULL
               THEN 'relay entry ' || w.direction_relay_id
           WHEN EXISTS (
               SELECT 1 FROM resource_queue q
               WHERE q.worker_id = w.id
                 AND q.state IN ('queued', 'started'))
               THEN (
                   SELECT q.queue || ' queue'
                          || COALESCE(', ' || NULLIF(q.kind, ''), '')
                          || ', ' || q.state
                   FROM resource_queue q
                   WHERE q.worker_id = w.id
                     AND q.state IN ('queued', 'started')
                   ORDER BY q.queued_at DESC LIMIT 1)
           WHEN EXISTS (
               SELECT 1 FROM worker_prs wp
               WHERE wp.worker_id = w.id AND NOT wp.settled)
               THEN (
                   SELECT r2.owner || '/' || r2.name || '#' || wp.number
                   FROM worker_prs wp
                   JOIN repositories r2 ON r2.id = wp.repository_id
                   WHERE wp.worker_id = w.id AND NOT wp.settled
                   ORDER BY wp.updated_at DESC NULLS LAST LIMIT 1)
           WHEN EXISTS (
               SELECT 1 FROM worker_prs wp
               WHERE wp.worker_id = w.id AND wp.settled)
               THEN (
                   SELECT r2.owner || '/' || r2.name || '#' || wp.number
                   FROM worker_prs wp
                   JOIN repositories r2 ON r2.id = wp.repository_id
                   WHERE wp.worker_id = w.id AND wp.settled
                   ORDER BY wp.updated_at DESC NULLS LAST LIMIT 1)
           ELSE COALESCE(NULLIF(w.current_item, ''), (
               SELECT r2.owner || '/' || r2.name || '#' || i.number
               FROM work_records j
               JOIN issues i ON i.id = j.issue_id
               JOIN repositories r2 ON r2.id = i.repository_id
               WHERE j.worker_id = w.id AND j.finished_at IS NULL
               ORDER BY j.started_at DESC LIMIT 1), '')
       END AS quiet_object,
       w.door
FROM workers w
JOIN roots r ON r.worker_id = w.id
JOIN workers d ON d.id = r.desk_id
JOIN standing_worker_movements mv ON mv.worker_id = w.id""",
    ),
)
