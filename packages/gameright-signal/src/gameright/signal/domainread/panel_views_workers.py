from __future__ import annotations
from .notify import STALE_AGE_SECONDS


_PANEL_VIEW_PART_0 = (
    (
        # The desk enrolment derivation (GR #3074):
        # the standing reads of the enrolment records
        # — each record's latest row per key, by its
        # stated moment and then its row id — and the
        # enrolled set derived from them. Registration
        # and enrolment stand apart in these views as
        # they do in the records: standing_desk_parents
        # is the registration's standing read (a desk
        # whose latest link row stands withdrawn
        # stands in no row here); standing_parent_modes
        # carries only the modes that stand stated —
        # a parent with no row reads as opt-in at the
        # derivation, the default carried by absence,
        # never by a row; the opt-in and exclusion
        # reads carry the desks whose latest row
        # stands in each. standing_enrolled_desks is
        # the derivation itself: a desk stands enrolled
        # when its link stands, its parent stands
        # enrolled on the enrolment record (its latest
        # moment an enrolment or a renewal, its
        # registry row unrevoked — the standing
        # enrolments view's own terms, read off the
        # record it reads), no exclusion stands
        # against it, and either its parent's mode is
        # automatic or the desk stands opted in. The
        # parenting derivations match against this
        # derived set and no other.
        "standing_desk_parents",
        """CREATE OR REPLACE VIEW standing_desk_parents AS
SELECT desk_name, parent_surface, stated_at
FROM (SELECT DISTINCT ON (desk_name)
             desk_name, parent_surface, standing, stated_at
      FROM desk_parents
      ORDER BY desk_name, stated_at DESC, id DESC) latest
WHERE standing = 'stated'""",
    ),
    (
        "standing_parent_modes",
        """CREATE OR REPLACE VIEW standing_parent_modes AS
SELECT parent_surface, mode, stated_at
FROM (SELECT DISTINCT ON (parent_surface)
             parent_surface, mode, stated_at
      FROM desk_parent_modes
      ORDER BY parent_surface, stated_at DESC, id DESC) latest""",
    ),
    (
        "standing_desk_opt_ins",
        """CREATE OR REPLACE VIEW standing_desk_opt_ins AS
SELECT desk_name, stated_at
FROM (SELECT DISTINCT ON (desk_name)
             desk_name, standing, stated_at
      FROM desk_opt_ins
      ORDER BY desk_name, stated_at DESC, id DESC) latest
WHERE standing = 'opted-in'""",
    ),
    (
        "standing_desk_exclusions",
        """CREATE OR REPLACE VIEW standing_desk_exclusions AS
SELECT desk_name, reason, stated_at
FROM (SELECT DISTINCT ON (desk_name)
             desk_name, standing, reason, stated_at
      FROM desk_exclusions
      ORDER BY desk_name, stated_at DESC, id DESC) latest
WHERE standing = 'excluded'""",
    ),
    (
        "standing_enrolled_desks",
        """CREATE OR REPLACE VIEW standing_enrolled_desks AS
SELECT l.desk_name, l.parent_surface,
       COALESCE(m.mode, 'opt-in') AS mode,
       CASE WHEN COALESCE(m.mode, 'opt-in') = 'automatic'
            THEN 'automatic' ELSE 'opt-in' END AS via
FROM standing_desk_parents l
LEFT JOIN standing_parent_modes m
  ON m.parent_surface = l.parent_surface
WHERE EXISTS (
    SELECT 1
    FROM (SELECT DISTINCT ON (surface) surface, standing
          FROM surface_enrolments
          ORDER BY surface, at DESC, id DESC) latest
    JOIN surfaces parent ON parent.key = latest.surface
    WHERE latest.surface = l.parent_surface
      AND parent.revoked_at IS NULL
      AND latest.standing IN ('enrolled', 'renewed')
)
AND NOT EXISTS (
    SELECT 1 FROM standing_desk_exclusions x
    WHERE x.desk_name = l.desk_name
)
AND (COALESCE(m.mode, 'opt-in') = 'automatic'
     OR EXISTS (
         SELECT 1 FROM standing_desk_opt_ins o
         WHERE o.desk_name = l.desk_name
     ))""",
    ),
    (
        # The identity assets' standing read (GR
        # #3074): the latest row per subject and
        # kind, by fetched_at and then by row id —
        # the tiebreak stated, so a batch fetch
        # leaves the standing asset to no planner's
        # mood. The presentation read serves this
        # view's rows where a surface or persona
        # icon stands; the bytes ride the row, as
        # the record carries them.
        "standing_identity_assets",
        """CREATE OR REPLACE VIEW standing_identity_assets AS
SELECT DISTINCT ON (subject_key, kind)
       id, subject_key, kind, media_type, body,
       source, digest, fetched_at
FROM identity_assets
ORDER BY subject_key, kind, fetched_at DESC, id DESC""",
    ),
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
        # The maxima's form (GR #2929): the trace
        # families' maxima stand computed as grouped
        # passes — one aggregate per family keyed by
        # its worker, joined to the worker — the same
        # maxima the per-worker probes read before, in
        # one pass per family instead of one probe per
        # worker per family; the probe-per-worker form
        # priced the view out of the read standard
        # (statement 72) on probe multiplicity alone,
        # and the indexes the schema stands for the
        # families (the same card) carry the passes.
        "standing_worker_movements",
        f"""CREATE OR REPLACE VIEW standing_worker_movements AS
WITH RECURSIVE chain AS (
    SELECT id AS worker_id, id AS ancestor_id, parent_id
    FROM workers
    UNION ALL
    SELECT c.worker_id, w.id, w.parent_id
    FROM chain c JOIN workers w ON w.id = c.parent_id
),
job_m AS (
    SELECT worker_id,
           max(GREATEST(started_at,
               COALESCE(finished_at, started_at))) AS m
    FROM work_records GROUP BY worker_id
),
claim_m AS (
    SELECT claimed_by AS worker_id,
           max(claimed_at) AS claimed_m,
           max(updated_at) AS updated_m
    FROM issues WHERE claimed_by IS NOT NULL
    GROUP BY claimed_by
),
stop_m AS (
    SELECT worker_id,
           max(GREATEST(stopped_at,
               COALESCE(cleared_at, stopped_at))) AS m
    FROM flag_stops GROUP BY worker_id
),
pr_m AS (
    SELECT x.worker_id, max(x.updated_at) AS m
    FROM (
        SELECT p.worker_id AS worker_id, p.updated_at
        FROM pull_requests p WHERE p.worker_id IS NOT NULL
        UNION ALL
        SELECT j.worker_id, p.updated_at
        FROM work_records j
        JOIN pull_requests p ON p.id = j.pull_request_id
        WHERE j.pull_request_id IS NOT NULL
    ) x GROUP BY x.worker_id
),
queue_m AS (
    SELECT worker_id,
           max(GREATEST(queued_at,
               COALESCE(started_at, queued_at),
               COALESCE(finished_at, queued_at))) AS m
    FROM resource_queue WHERE worker_id IS NOT NULL
    GROUP BY worker_id
),
obs_m AS (
    SELECT worker AS name, max(occurred_at) AS m
    FROM surface_observations GROUP BY worker
),
own AS (
    SELECT w.id AS worker_id,
           GREATEST(
               lower(w.sys_period),
               COALESCE(job_m.m, lower(w.sys_period)),
               COALESCE(claim_m.claimed_m, lower(w.sys_period)),
               COALESCE(stop_m.m, lower(w.sys_period)),
               COALESCE(pr_m.m, lower(w.sys_period)),
               COALESCE(queue_m.m, lower(w.sys_period)),
               COALESCE(claim_m.updated_m, lower(w.sys_period)),
               COALESCE(obs_m.m, lower(w.sys_period))
           ) AS last_movement
    FROM workers w
    LEFT JOIN job_m ON job_m.worker_id = w.id
    LEFT JOIN claim_m ON claim_m.worker_id = w.id
    LEFT JOIN stop_m ON stop_m.worker_id = w.id
    LEFT JOIN pr_m ON pr_m.worker_id = w.id
    LEFT JOIN queue_m ON queue_m.worker_id = w.id
    LEFT JOIN obs_m ON obs_m.name = w.name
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
        # quiet's ground stated on the row (GR #1931)
        # and the desk resolution stated whole (GR
        # #2825): a worker's desk is the root of its
        # parent chain where that root stands as an
        # enrolled desk — the derived enrolled set
        # (GR #3074: standing_enrolled_desks, the
        # enrolment derivation over the desk-parent
        # records), which replaced the record's three
        # standing forms (the root's kind, its
        # assignment root, a reported worker's stated
        # parentage) as the desk test: a root the
        # derivation does not enrol — unregistered,
        # held out by an exclusion, under an unenrolled
        # or opt-in parent without the desk's opt-in —
        # is no desk for this resolution, whatever
        # rows stand under its name; where the chain's
        # root is no enrolled desk, the root's desk resolves
        # from the root's own records, in the order
        # the records bind — the root's Jobs' desk
        # (the started event's sub_contact as the
        # writer landed it, canonicalized through the
        # standing vocabulary, its retired aliases
        # read as their standing names, exactly as
        # statevocabulary states them); the Monitor's
        # stated desk for the root's name (the newest
        # observation that states one, canonicalized
        # the same way — the lineage's desk, since the
        # Monitor's cure); the house seat form (the
        # name's repo shorthand and card number joined
        # through the mirrored issue to its
        # repository's assignment root — the wake
        # routing's standing fallback, GR #2267); and
        # the name's own opening desk statement (a
        # standing desk's name the name begins with —
        # the free-text form). A worker in a chain
        # inherits its root's resolution. Where no
        # record assigns a desk, desk_id and desk_name
        # stand null: the derivation states no worker
        # as its own desk, and the current set (which
        # carries only resolved rows) leaves the
        # unassigned to the conditions picture, where
        # they stand as the named defect — there is
        # no root population for them to stand in.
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
        # The desk set's form (GR #2929): the desk
        # test — a root standing in the derived
        # enrolled set, as stated
        # above — stands computed once per query as
        # the desks set, and the resolution's probes
        # join that set; the per-probe form
        # re-evaluated the test over a full workers
        # scan for every candidate of every fallback
        # of every root, and priced the view out of
        # the read standard (statement 72) on that
        # repetition alone.
        # The held requests' form (GR #2929):
        # worker_prs stands as the union of its two
        # holdings — the requests the worker holds
        # directly, and the requests its open Jobs
        # name — each arm an indexed join, the union
        # deduping to the pair set the single
        # OR-join read before; the OR across the two
        # keyings stood no index could serve, and
        # the planner answered it with a nested loop
        # over the whole pair space.
        # The derivation-once form (GR #3004): every
        # per-root probe the resolution and the quiet
        # ground carried — the four desk fallbacks and
        # the quiet's queue and request probes — stands
        # as a candidate set computed once per query
        # (a DISTINCT ON pass per source, in each
        # probe's own standing order) and joined to
        # the root or the worker; the probe form
        # re-ran each probe for every candidate row
        # of every view stacked on this one, and the
        # stacking priced the composed page read out
        # of the read standard (statement 72). The
        # restated form is proved byte-equal against
        # the probe form's output over the live
        # population before it replaces it.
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
    SELECT worker_id, ancestor_id AS root_id
    FROM chain WHERE parent_id IS NULL
),
desks AS MATERIALIZED (
    SELECT d.id, d.name
    FROM workers d
    WHERE d.parent_id IS NULL
      AND EXISTS (SELECT 1 FROM standing_enrolled_desks e
                  WHERE e.desk_name = d.name)
),
root_rows AS (
    SELECT DISTINCT r.root_id, rd.name AS root_name
    FROM roots r
    JOIN workers rd ON rd.id = r.root_id
),
job_desk AS (
    SELECT DISTINCT ON (j.worker_id) j.worker_id AS root_id,
           d.id AS desk_id
    FROM work_records j
    JOIN desks d
      ON d.name = CASE j.desk
          WHEN 'DepthDriver HQ' THEN 'DepthDriver'
          WHEN 'WDB hub' THEN 'WhatDwellsBelow'
          WHEN 'WhatDwellsBelow hub'
              THEN 'WhatDwellsBelow'
          WHEN 'Orchestrator' THEN 'Main Chat'
          ELSE j.desk END
    ORDER BY j.worker_id, j.started_at DESC, j.id DESC
),
obs_desk AS (
    SELECT DISTINCT ON (o.worker) o.worker AS root_name,
           d.id AS desk_id
    FROM surface_observations o
    JOIN desks d
      ON d.name = CASE o.desk
          WHEN 'DepthDriver HQ' THEN 'DepthDriver'
          WHEN 'WDB hub' THEN 'WhatDwellsBelow'
          WHEN 'WhatDwellsBelow hub'
              THEN 'WhatDwellsBelow'
          WHEN 'Orchestrator' THEN 'Main Chat'
          ELSE o.desk END
    WHERE o.desk <> ''
    ORDER BY o.worker, o.occurred_at DESC, o.id DESC
),
repo_first_assign AS (
    SELECT DISTINCT ON (a.repository_id) a.repository_id,
           a.id AS assign_id, a.root_worker_id
    FROM assignments a
    ORDER BY a.repository_id, a.id
),
assign_desk AS (
    SELECT DISTINCT ON (rr.root_id) rr.root_id,
           rfa.root_worker_id AS desk_id
    FROM root_rows rr
    JOIN repositories repo
      ON repo.name = CASE
          WHEN rr.root_name ~ '^dd-[0-9]+(-|$)'
              THEN 'DepthDriver'
          WHEN rr.root_name ~ '^gr-[0-9]+(-|$)'
              THEN 'GameRight'
          WHEN rr.root_name ~ '^wdb-[0-9]+(-|$)'
              THEN 'WhatDwellsBelow'
          END
    JOIN issues i ON i.repository_id = repo.id
      AND i.number = (regexp_match(
          rr.root_name,
          '^(?:dd|gr|wdb)-([0-9]+)(?:-|$)'))[1]::int
    JOIN repo_first_assign rfa
      ON rfa.repository_id = repo.id
    ORDER BY rr.root_id, rfa.assign_id
),
prefix_desk AS (
    SELECT DISTINCT ON (rr.root_id) rr.root_id,
           d.id AS desk_id
    FROM root_rows rr
    JOIN desks d ON rr.root_name LIKE d.name || ' %'
    ORDER BY rr.root_id, length(d.name) DESC
),
resolved AS (
    SELECT r.worker_id,
           COALESCE(
               CASE WHEN dk.id IS NOT NULL
                    THEN r.root_id END,
               jd.desk_id, od.desk_id,
               ad.desk_id, pd.desk_id
           ) AS desk_id
    FROM roots r
    JOIN root_rows rr ON rr.root_id = r.root_id
    LEFT JOIN desks dk ON dk.id = r.root_id
    LEFT JOIN job_desk jd ON jd.root_id = r.root_id
    LEFT JOIN obs_desk od ON od.root_name = rr.root_name
    LEFT JOIN assign_desk ad ON ad.root_id = r.root_id
    LEFT JOIN prefix_desk pd ON pd.root_id = r.root_id
),
worker_prs AS (
    SELECT h.worker_id, p.id AS pr_id, p.repository_id,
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
    FROM (
        SELECT p0.worker_id AS worker_id, p0.id AS pr_id
        FROM pull_requests p0
        WHERE p0.state = 'open' AND p0.worker_id IS NOT NULL
        UNION
        SELECT j.worker_id, j.pull_request_id
        FROM work_records j
        WHERE j.finished_at IS NULL
          AND j.pull_request_id IS NOT NULL
    ) h
    JOIN pull_requests p ON p.id = h.pr_id AND p.state = 'open'
),
rq AS (
    SELECT DISTINCT ON (q.worker_id) q.worker_id,
           q.queue || ' queue'
           || COALESCE(', ' || NULLIF(q.kind, ''), '')
           || ', ' || q.state AS obj
    FROM resource_queue q
    WHERE q.worker_id IS NOT NULL
      AND q.state IN ('queued', 'started')
    ORDER BY q.worker_id, q.queued_at DESC
),
wp_open AS (
    SELECT DISTINCT ON (wp.worker_id) wp.worker_id,
           r2.owner || '/' || r2.name || '#' || wp.number
               AS obj
    FROM worker_prs wp
    JOIN repositories r2 ON r2.id = wp.repository_id
    WHERE NOT wp.settled
    ORDER BY wp.worker_id, wp.updated_at DESC NULLS LAST
),
wp_done AS (
    SELECT DISTINCT ON (wp.worker_id) wp.worker_id,
           r2.owner || '/' || r2.name || '#' || wp.number
               AS obj
    FROM worker_prs wp
    JOIN repositories r2 ON r2.id = wp.repository_id
    WHERE wp.settled
    ORDER BY wp.worker_id, wp.updated_at DESC NULLS LAST
),
open_job AS (
    SELECT DISTINCT ON (j.worker_id) j.worker_id,
           r2.owner || '/' || r2.name || '#' || i.number
               AS obj
    FROM work_records j
    JOIN issues i ON i.id = j.issue_id
    JOIN repositories r2 ON r2.id = i.repository_id
    WHERE j.finished_at IS NULL
    ORDER BY j.worker_id, j.started_at DESC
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
           WHEN rq.worker_id IS NOT NULL THEN 'host-queue'
           WHEN wp_open.worker_id IS NOT NULL THEN 'ci'
           WHEN wp_done.worker_id IS NOT NULL THEN 'merge'
           ELSE 'local-course'
       END AS quiet_kind,
       CASE
           WHEN w.standing <> 'open' THEN NULL
           WHEN w.direction_relay_id IS NOT NULL
               THEN 'relay entry ' || w.direction_relay_id
           WHEN rq.worker_id IS NOT NULL THEN rq.obj
           WHEN wp_open.worker_id IS NOT NULL THEN wp_open.obj
           WHEN wp_done.worker_id IS NOT NULL THEN wp_done.obj
           ELSE COALESCE(NULLIF(w.current_item, ''),
                         open_job.obj, '')
       END AS quiet_object,
       w.door,
       w.assignment_steps,
       w.assignment_routing
FROM workers w
JOIN resolved r ON r.worker_id = w.id
LEFT JOIN workers d ON d.id = r.desk_id
JOIN standing_worker_movements mv ON mv.worker_id = w.id
LEFT JOIN rq ON rq.worker_id = w.id
LEFT JOIN wp_open ON wp_open.worker_id = w.id
LEFT JOIN wp_done ON wp_done.worker_id = w.id
LEFT JOIN open_job ON open_job.worker_id = w.id""",
    ),
)
