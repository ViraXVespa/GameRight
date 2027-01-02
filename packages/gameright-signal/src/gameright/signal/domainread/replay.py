from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from .notify import STALE_AGE_SECONDS
from .reads import _dict_rows, _wire


#: Replay (GR #3216, under GR #3030's theatre verdict
#: and statement 118's amendment): the retro read —
#: the page's state as it stood at a stated past
#: moment, derived at the asking from the history
#: twins and the flow record. No replay table and no
#: snapshot store stands: two bounded reads compose
#: the whole surface, and each branch's read is timed
#: where it stands, the timings riding the answer so
#: the read's cost stands on the record beside the
#: picture it bought.
#:
#: The first read is the window's moment index: the
#: distinct change moments inside a stated window —
#: the twins' period bounds, the flow record's event
#: moments, the lifecycle records' own moments — the
#: scrub's track. Its cost is bounded by the window's
#: population, never by the layer's size: every branch
#: asks only for moments inside the window. The track
#: stands capped at ``_TRACK_CAP`` moments; a window
#: denser than the cap answers its first cap of
#: moments and states the bound in its frame, so a
#: reader narrows the window rather than ride a
#: silently shortened track.
#:
#: The second read is the as-of state at one moment:
#: per twinned table, the version whose period
#: contains the moment, each branch keyed on the
#: twin's identity-and-moment, never a scan of the
#: present; the event records bounded at the moment;
#: the standing derivations restated at the moment
#: over those inputs, in the standing bindings' own
#: shapes, so the page renders a past frame through
#: the same pictures it renders the live one. The
#: composed document is a derivation stored nowhere.
#:
#: The ruled limits stand stated, not cured. Replay
#: reaches exactly as far as the twins stand — whole
#: for ninety days, folded after, and the folded form
#: is what replays past the fold; the index's frame
#: carries the record's earliest standing moment and
#: the window's standing against the ninety-day line,
#: so the page states the reach rather than imply it.
#: A table with no twin has no past state: the
#: members named in ``_ABSENT`` ride empty in every
#: frame and the frame states each absence in plain
#: words, beside the direction supply's standing —
#: the periods overlapping the window, and whether
#: streamed direction stands recorded inside them.
#: The direction texts themselves ride only the
#: serve's credentialed leg, through the ingress
#: route's own replay read (``domainingress``'
#: ``replay_texts``): a text inside a recorded period
#: replays, one outside every period never rides a
#: replay answer at any moment, and the frame states
#: the exclusion in the same form as a twinless
#: table's absence.

_TRACK_CAP = 1000

#: The twinned tables (the schema's own census): the
#: only tables whose past states stand.
_TWINNED = (
    "workers",
    "issues",
    "pull_requests",
    "assignments",
    "assignment_shadow",
    "chains",
    "chain_legs",
    "chain_joints",
)

#: The members a replay frame cannot carry, each
#: with its absence stated in plain words — the
#: frame's own text, printed by the page as it
#: stands. The members ride empty in the state so
#: no picture breaks against their absence; the
#: statement is what keeps the empty picture from
#: reading as a standing that stood empty then.
_ABSENT = (
    {
        "member": "triggers",
        "why": "the triggers' past standings do not stand — "
               "their table carries no history twin, and "
               "their success stamps are overwritten in "
               "place, so no earlier standing stands to "
               "replay",
    },
    {
        "member": "conditions",
        "why": "the standing conditions are a derivation "
               "over the record as it stands at the asking, "
               "and no as-of form of them stands — the "
               "frame's blocked reading stands on the flag "
               "stops it carries",
    },
    {
        "member": "condition_kinds",
        "why": "the condition kinds count the standing "
               "conditions, and share their absence",
    },
    {
        "member": "surface_activity",
        "why": "the surface activity derives over the "
               "surface registry's rows as they stand, "
               "and the registry's past state stands "
               "nowhere",
    },
)


def _timed(timings: dict, branch: str, read):
    """One branch's read, timed where it stands: the
    branch's milliseconds land in ``timings`` under
    its name, rounded to the tenth, and the read's
    rows pass through untouched."""
    started = time.perf_counter()
    rows = read()
    timings[branch] = round((time.perf_counter() - started) * 1000.0, 1)
    return rows


def _wired(rows) -> list[dict]:
    return [
        {key: _wire(value) for key, value in row.items()}
        for row in rows
    ]


def _periods_overlapping(db, start, end) -> list[dict]:
    """The recorded livestream periods overlapping a
    window (GR #3212, statement 118): a period
    overlaps where it starts before the window ends
    and closes after the window starts, an open
    period closing never. The record is the mode's
    whole standing; the replay reads judge against
    it and against nothing else."""
    return _dict_rows(
        db,
        """
        SELECT id, started_at, ended_at, route
        FROM livestream_periods
        WHERE started_at < %(end)s
          AND (ended_at IS NULL OR ended_at > %(start)s)
        ORDER BY started_at, id
        """,
        {"start": start, "end": end},
    )


def read_replay_index(db, start: datetime, end: datetime) -> dict:
    """The window's moment index and its frame (GR
    #3216): the distinct change moments standing
    inside ``[start, end)`` across the twins, the
    flow record, and the lifecycle records — the
    scrub's track — with the frame the page states
    beside the track: the record's reach against
    the window, the periods overlapping it, the
    direction supply's standing inside it, and the
    absences every frame carries. Each branch is
    timed; the timings ride the answer."""
    timings: dict = {}
    params = {"start": start, "end": end}

    def twin_moments():
        branches = []
        for table in _TWINNED:
            branches.append(
                f"SELECT lower(sys_period) AS at FROM {table} "
                f"UNION ALL SELECT lower(sys_period) FROM {table}_history "
                f"UNION ALL SELECT upper(sys_period) FROM {table}_history")
        sql = (
            "SELECT DISTINCT at FROM ("
            + " UNION ALL ".join(branches)
            + ") bounds WHERE at >= %(start)s AND at < %(end)s"
        )
        return _dict_rows(db, sql, params)

    def flow_moments():
        return _dict_rows(
            db,
            """
            SELECT at FROM (
                SELECT created_at AS at FROM deliveries
                UNION ALL SELECT delivered_at FROM deliveries
                UNION ALL SELECT occurred_at FROM surface_observations
                UNION ALL SELECT entered_at FROM wake_entries
                UNION ALL SELECT disposed_at FROM wake_entries
            ) events
            WHERE at >= %(start)s AND at < %(end)s
            """,
            params,
        )

    def record_moments():
        return _dict_rows(
            db,
            """
            SELECT at FROM (
                SELECT started_at AS at FROM work_records
                UNION ALL SELECT finished_at FROM work_records
                UNION ALL SELECT fired_at FROM notices
                UNION ALL SELECT created_at FROM sanitized_texts
                UNION ALL SELECT stopped_at FROM flag_stops
                UNION ALL SELECT cleared_at FROM flag_stops
                UNION ALL SELECT started_at FROM livestream_periods
                UNION ALL SELECT ended_at FROM livestream_periods
                UNION ALL SELECT acted_at FROM user_interactions
                UNION ALL SELECT at FROM surface_enrolments
            ) moments
            WHERE at >= %(start)s AND at < %(end)s
            """,
            params,
        )

    found = set()
    for branch, read in (
        ("twins", twin_moments),
        ("flow", flow_moments),
        ("records", record_moments),
    ):
        for row in _timed(timings, branch, read):
            if row["at"] is not None:
                found.add(row["at"])
    ordered = sorted(found)
    bounded = len(ordered) > _TRACK_CAP
    track = ordered[:_TRACK_CAP]

    def reach():
        branches = " UNION ALL ".join(
            f"SELECT lower(sys_period) AS at FROM {table} "
            f"UNION ALL SELECT lower(sys_period) FROM {table}_history"
            for table in _TWINNED
        )
        rows = _dict_rows(
            db, f"SELECT min(at) AS earliest FROM ({branches}) bounds")
        return rows[0]["earliest"] if rows else None

    earliest = _timed(timings, "reach", reach)
    periods = _wired(_timed(
        timings, "periods",
        lambda: _periods_overlapping(db, start, end)))

    def streamed_texts():
        rows = _dict_rows(
            db,
            """
            SELECT count(*)::integer AS standing
            FROM sanitized_texts t
            WHERE t.created_at >= %(start)s AND t.created_at < %(end)s
              AND EXISTS (
                  SELECT 1 FROM livestream_periods p
                  WHERE t.created_at >= p.started_at
                    AND (p.ended_at IS NULL
                         OR t.created_at < p.ended_at))
            """,
            params,
        )
        return rows[0]["standing"] if rows else 0

    streamed = _timed(timings, "direction", streamed_texts)
    asked_at = datetime.now(timezone.utc)
    fold_line = asked_at - timedelta(days=90)
    frame = {
        "record_from": _wire(earliest),
        "window_before_record": bool(
            earliest is not None and start < earliest),
        "crosses_fold": bool(start < fold_line),
        "fold_line": _wire(fold_line),
        "periods": periods,
        "direction": {
            "periods_in_window": len(periods),
            "streamed_texts_in_window": streamed,
        },
        "absent": [dict(entry) for entry in _ABSENT],
        "track_bounded": bounded,
        "track_cap": _TRACK_CAP,
    }
    return {
        "window": {"from": _wire(start), "to": _wire(end)},
        "moments": [_wire(moment) for moment in track],
        "frame": frame,
        "timings": timings,
    }


#: The as-of prelude: the standing workers derivation
#: (``standing_workers`` over ``standing_worker_movements``,
#: the current set, the scene) restated at one moment.
#: Every input stands as it stood at the moment — the
#: twin versions effective then, the enrolment records
#: latest by then, the registry's revocation judged at
#: the moment, the traces bounded at the moment, the
#: head the moment's own — and every rule is the
#: standing view's own rule, read at the moment instead
#: of the asking. The branches that need a worker's
#: desk (the board's claimed-by desk) include the same
#: prelude and join the same derivation, so a frame's
#: faces agree with each other by construction.
_AT_PRELUDE = f"""
WITH RECURSIVE
w_at AS (
    SELECT * FROM workers WHERE sys_period @> %(m)s::timestamptz
    UNION ALL
    SELECT * FROM workers_history WHERE sys_period @> %(m)s::timestamptz
),
i_at AS (
    SELECT * FROM issues WHERE sys_period @> %(m)s::timestamptz
    UNION ALL
    SELECT * FROM issues_history WHERE sys_period @> %(m)s::timestamptz
),
p_at AS (
    SELECT * FROM pull_requests WHERE sys_period @> %(m)s::timestamptz
    UNION ALL
    SELECT * FROM pull_requests_history
    WHERE sys_period @> %(m)s::timestamptz
),
a_at AS (
    SELECT * FROM assignments WHERE sys_period @> %(m)s::timestamptz
    UNION ALL
    SELECT * FROM assignments_history
    WHERE sys_period @> %(m)s::timestamptz
),
se_latest AS (
    SELECT DISTINCT ON (surface) surface, standing, at, source
    FROM surface_enrolments WHERE at <= %(m)s
    ORDER BY surface, at DESC, id DESC
),
dp_at AS (
    SELECT desk_name, parent_surface FROM (
        SELECT DISTINCT ON (desk_name)
               desk_name, parent_surface, standing
        FROM desk_parents WHERE stated_at <= %(m)s
        ORDER BY desk_name, stated_at DESC, id DESC
    ) latest WHERE standing = 'stated'
),
pm_at AS (
    SELECT parent_surface, mode FROM (
        SELECT DISTINCT ON (parent_surface) parent_surface, mode
        FROM desk_parent_modes WHERE stated_at <= %(m)s
        ORDER BY parent_surface, stated_at DESC, id DESC
    ) latest
),
oi_at AS (
    SELECT desk_name FROM (
        SELECT DISTINCT ON (desk_name) desk_name, standing
        FROM desk_opt_ins WHERE stated_at <= %(m)s
        ORDER BY desk_name, stated_at DESC, id DESC
    ) latest WHERE standing = 'opted-in'
),
ex_at AS (
    SELECT desk_name FROM (
        SELECT DISTINCT ON (desk_name) desk_name, standing
        FROM desk_exclusions WHERE stated_at <= %(m)s
        ORDER BY desk_name, stated_at DESC, id DESC
    ) latest WHERE standing = 'excluded'
),
enrolled_desks_at AS (
    SELECT l.desk_name, l.parent_surface,
           COALESCE(pm.mode, 'opt-in') AS mode
    FROM dp_at l
    LEFT JOIN pm_at pm ON pm.parent_surface = l.parent_surface
    WHERE EXISTS (
        SELECT 1 FROM se_latest latest
        JOIN surfaces parent ON parent.key = latest.surface
        WHERE latest.surface = l.parent_surface
          AND (parent.revoked_at IS NULL OR parent.revoked_at > %(m)s)
          AND latest.standing IN ('enrolled', 'renewed')
    )
    AND NOT EXISTS (
        SELECT 1 FROM ex_at x WHERE x.desk_name = l.desk_name)
    AND (COALESCE(pm.mode, 'opt-in') = 'automatic'
         OR EXISTS (
             SELECT 1 FROM oi_at o WHERE o.desk_name = l.desk_name))
),
chain AS (
    SELECT id AS worker_id, id AS ancestor_id, parent_id
    FROM w_at
    UNION ALL
    SELECT c.worker_id, w.id, w.parent_id
    FROM chain c JOIN w_at w ON w.id = c.parent_id
),
roots AS (
    SELECT worker_id, ancestor_id AS root_id
    FROM chain WHERE parent_id IS NULL
),
desks AS MATERIALIZED (
    SELECT d.id, d.name
    FROM w_at d
    WHERE d.parent_id IS NULL
      AND EXISTS (SELECT 1 FROM enrolled_desks_at e
                  WHERE e.desk_name = d.name)
),
root_rows AS (
    SELECT DISTINCT r.root_id, rd.name AS root_name
    FROM roots r
    JOIN w_at rd ON rd.id = r.root_id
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
    WHERE j.started_at <= %(m)s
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
    WHERE o.desk <> '' AND o.occurred_at <= %(m)s
    ORDER BY o.worker, o.occurred_at DESC, o.id DESC
),
repo_first_assign AS (
    SELECT DISTINCT ON (a.repository_id) a.repository_id,
           a.id AS assign_id, a.root_worker_id
    FROM a_at a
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
    JOIN i_at i ON i.repository_id = repo.id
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
    JOIN desks d ON rr.root_name LIKE d.name || ' %%'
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
job_m AS (
    SELECT worker_id,
           max(CASE WHEN finished_at IS NOT NULL
                         AND finished_at <= %(m)s
                    THEN finished_at ELSE started_at END) AS m
    FROM work_records WHERE started_at <= %(m)s
    GROUP BY worker_id
),
claim_m AS (
    SELECT claimed_by AS worker_id,
           max(claimed_at) AS claimed_m,
           max(updated_at) AS updated_m
    FROM i_at WHERE claimed_by IS NOT NULL
    GROUP BY claimed_by
),
stop_m AS (
    SELECT worker_id,
           max(CASE WHEN cleared_at IS NOT NULL
                         AND cleared_at <= %(m)s
                    THEN cleared_at ELSE stopped_at END) AS m
    FROM flag_stops WHERE stopped_at <= %(m)s
    GROUP BY worker_id
),
pr_m AS (
    SELECT x.worker_id, max(x.updated_at) AS m
    FROM (
        SELECT p.worker_id AS worker_id, p.updated_at
        FROM p_at p WHERE p.worker_id IS NOT NULL
        UNION ALL
        SELECT j.worker_id, p.updated_at
        FROM work_records j
        JOIN p_at p ON p.id = j.pull_request_id
        WHERE j.pull_request_id IS NOT NULL
          AND j.started_at <= %(m)s
    ) x GROUP BY x.worker_id
),
queue_m AS (
    SELECT worker_id,
           max(GREATEST(queued_at,
               CASE WHEN started_at IS NOT NULL
                         AND started_at <= %(m)s
                    THEN started_at ELSE queued_at END,
               CASE WHEN finished_at IS NOT NULL
                         AND finished_at <= %(m)s
                    THEN finished_at ELSE queued_at END)) AS m
    FROM resource_queue
    WHERE worker_id IS NOT NULL AND queued_at <= %(m)s
    GROUP BY worker_id
),
obs_m AS (
    SELECT worker AS name, max(occurred_at) AS m
    FROM surface_observations WHERE occurred_at <= %(m)s
    GROUP BY worker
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
    FROM w_at w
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
),
worker_stale AS (
    SELECT mv.worker_id, mv.last_movement,
           (w.standing = 'open'
            AND NOT EXISTS (
                SELECT 1 FROM flag_stops f
                WHERE f.worker_id = w.id
                  AND f.stopped_at <= %(m)s
                  AND (f.cleared_at IS NULL
                       OR f.cleared_at > %(m)s))
            AND h.head_moment - mv.last_movement
                > interval '{int(STALE_AGE_SECONDS)} seconds') AS stale
    FROM movements mv
    CROSS JOIN head h
    JOIN w_at w ON w.id = mv.worker_id
),
worker_prs AS (
    SELECT h.worker_id, p.id AS pr_id, p.repository_id,
           p.number, p.updated_at,
           (p.checks <> '{{}}'::jsonb AND NOT EXISTS (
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
        FROM p_at p0
        WHERE p0.state = 'open' AND p0.worker_id IS NOT NULL
        UNION
        SELECT j.worker_id, j.pull_request_id
        FROM work_records j
        WHERE j.started_at <= %(m)s
          AND (j.finished_at IS NULL OR j.finished_at > %(m)s)
          AND j.pull_request_id IS NOT NULL
    ) h
    JOIN p_at p ON p.id = h.pr_id AND p.state = 'open'
),
rq AS (
    SELECT DISTINCT ON (q.worker_id) q.worker_id,
           q.queue || ' queue'
           || COALESCE(', ' || NULLIF(q.kind, ''), '')
           || ', ' || (CASE WHEN q.started_at IS NOT NULL
                                 AND q.started_at <= %(m)s
                            THEN 'started' ELSE 'queued' END) AS obj
    FROM resource_queue q
    WHERE q.worker_id IS NOT NULL
      AND q.queued_at <= %(m)s
      AND (q.finished_at IS NULL OR q.finished_at > %(m)s)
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
    JOIN i_at i ON i.id = j.issue_id
    JOIN repositories r2 ON r2.id = i.repository_id
    WHERE j.started_at <= %(m)s
      AND (j.finished_at IS NULL OR j.finished_at > %(m)s)
    ORDER BY j.worker_id, j.started_at DESC
),
standing_at AS (
    SELECT w.id, w.name, w.kind, w.standing, w.current_item,
           w.parent_id, w.level,
           r.desk_id, d.name AS desk_name,
           w.direction_relay_id,
           (w.direction_relay_id IS NOT NULL) AS direction_requested,
           w.exit_state,
           w.alive, w.last_seen,
           ws.stale,
           CASE WHEN ws.stale THEN ws.last_movement END AS stale_since,
           ws.last_movement,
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
    FROM w_at w
    JOIN resolved r ON r.worker_id = w.id
    LEFT JOIN w_at d ON d.id = r.desk_id
    JOIN worker_stale ws ON ws.worker_id = w.id
    LEFT JOIN rq ON rq.worker_id = w.id
    LEFT JOIN wp_open ON wp_open.worker_id = w.id
    LEFT JOIN wp_done ON wp_done.worker_id = w.id
    LEFT JOIN open_job ON open_job.worker_id = w.id
),
obs_at AS (
    SELECT w.worker AS worker,
           w.last_movement_at AS last_movement_at,
           CASE life.kind
               WHEN 'finished' THEN 'finished'
               WHEN 'started' THEN 'standing'
               ELSE 'observed'
           END AS state,
           life.occurred_at AS state_at,
           act.summary AS current_act,
           act.occurred_at AS current_act_at,
           started.label AS label,
           desk.desk AS desk,
           started.issue_ref AS issue_ref
    FROM (
        SELECT worker, MAX(occurred_at) AS last_movement_at,
               MIN(occurred_at) AS first_movement_at
        FROM surface_observations WHERE occurred_at <= %(m)s
        GROUP BY worker
    ) w
    LEFT JOIN LATERAL (
        SELECT kind, occurred_at
        FROM surface_observations
        WHERE worker = w.worker AND occurred_at <= %(m)s
          AND kind IN ('started', 'finished')
        ORDER BY occurred_at DESC, id DESC
        LIMIT 1
    ) life ON true
    LEFT JOIN LATERAL (
        SELECT summary, occurred_at
        FROM surface_observations
        WHERE worker = w.worker AND occurred_at <= %(m)s
          AND kind IN ('screen', 'activity')
        ORDER BY occurred_at DESC, id DESC
        LIMIT 1
    ) act ON true
    LEFT JOIN LATERAL (
        SELECT label, issue_ref
        FROM surface_observations
        WHERE worker = w.worker AND occurred_at <= %(m)s
          AND kind = 'started'
        ORDER BY occurred_at DESC, id DESC
        LIMIT 1
    ) started ON true
    LEFT JOIN LATERAL (
        SELECT desk
        FROM surface_observations
        WHERE worker = w.worker AND occurred_at <= %(m)s
          AND desk <> ''
        ORDER BY occurred_at DESC, id DESC
        LIMIT 1
    ) desk ON true
    WHERE NOT EXISTS (
        SELECT 1 FROM private_marks pm
        WHERE pm.name = w.worker
          AND pm.marked_at <= w.first_movement_at)
),
current_at AS (
    SELECT sw.id, sw.name, sw.kind, sw.standing, sw.current_item,
           sw.parent_id, sw.level, sw.desk_id, sw.desk_name,
           sw.direction_relay_id, sw.direction_requested,
           sw.exit_state, sw.stale, sw.stale_since,
           sw.last_movement, sw.quiet_kind, sw.quiet_object,
           (so.worker IS NOT NULL) AS observed,
           so.state AS surface_state,
           so.current_act AS current_act,
           so.current_act_at AS current_act_at,
           sw.alive, sw.last_seen, sw.door,
           sw.assignment_steps, sw.assignment_routing
    FROM standing_at sw
    LEFT JOIN obs_at so ON so.worker = sw.name
    WHERE sw.standing <> 'finished'
      AND sw.desk_id IS NOT NULL
    UNION ALL
    SELECT NULL, so.worker, '', 'open',
           NULLIF(so.issue_ref, ''), NULL, NULL,
           d.id, d.name,
           NULL, false, NULL, false, NULL,
           so.last_movement_at, NULL, NULL,
           true, so.state, so.current_act, so.current_act_at,
           NULL, NULL, NULL, NULL, NULL
    FROM obs_at so
    JOIN desks d
      ON d.name = CASE so.desk
         WHEN 'DepthDriver HQ' THEN 'DepthDriver'
         WHEN 'WDB hub' THEN 'WhatDwellsBelow'
         WHEN 'WhatDwellsBelow hub'
             THEN 'WhatDwellsBelow'
         WHEN 'Orchestrator' THEN 'Main Chat'
         ELSE so.desk END
    WHERE so.state <> 'finished'
      AND NOT EXISTS (
          SELECT 1 FROM standing_at w2
          WHERE w2.name = so.worker
            AND w2.standing <> 'finished')
)
"""


def _workers_at(db, moment, timings) -> list[dict]:
    """The scene's workers as they stood at the moment:
    the prelude's current set under the scene binding's
    own filter and in its own column shape — open, not
    stale (a desk head stands by its assignment even
    when its tree stands silent), and placeable (an id
    and a desk name)."""
    rows = _timed(
        timings, "workers",
        lambda: _dict_rows(
            db,
            _AT_PRELUDE
            + """
            SELECT c.id, c.name, c.kind, c.standing,
                   c.parent_id, c.desk_name, c.current_item,
                   c.last_movement, c.stale, c.stale_since,
                   c.quiet_kind, c.quiet_object, c.door,
                   c.assignment_steps, c.assignment_routing
            FROM current_at c
            WHERE c.standing = 'open'
              AND (c.stale IS NOT TRUE OR c.kind = 'desk')
              AND c.id IS NOT NULL
              AND c.desk_name IS NOT NULL
              AND c.desk_name <> ''
            ORDER BY c.id
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _issues_at(db, moment, timings) -> list[dict]:
    """The board's issues as they stood at the moment:
    the twin versions effective then, in the standing
    board binding's shape — the claim standing from
    the claim view's own rule over the moment's
    assignments, the claimer's name and desk from the
    moment's workers derivation — under the board's
    tail judged against the moment rather than the
    asking, and the board view's own filter over it."""
    rows = _timed(
        timings, "issues",
        lambda: _dict_rows(
            db,
            _AT_PRELUDE
            + """
            , claim_at AS (
                SELECT i.id AS issue_id,
                       (i.claimed_by IS NOT NULL) AS is_claimed,
                       (i.state = 'open'
                        AND i.claimed_by IS NULL
                        AND i.blocked_by IS NULL
                        AND NOT EXISTS (
                            SELECT 1 FROM issue_labels l
                            WHERE l.issue_id = i.id
                              AND l.label IN ('audit', 'blind'))
                        AND EXISTS (
                            SELECT 1 FROM a_at a
                            WHERE a.repository_id IS NULL
                               OR a.repository_id
                                  = i.repository_id)
                       ) AS can_claim
                FROM i_at i
            )
            SELECT i.id, r.owner AS repo_owner,
                   r.name AS repo_name, i.number, i.title,
                   i.state, i.milestone, c.is_claimed,
                   i.claimed_by, h.name AS claimed_by_name,
                   hw.desk_name AS claimed_by_desk_name,
                   i.claimed_at
            FROM i_at i
            JOIN repositories r ON r.id = i.repository_id
            LEFT JOIN w_at h ON h.id = i.claimed_by
            LEFT JOIN standing_at hw ON hw.id = i.claimed_by
            JOIN claim_at c ON c.issue_id = i.id
            WHERE (i.state <> 'closed'
                   OR COALESCE(i.closed_at, i.updated_at)
                      > %(m)s::timestamptz - INTERVAL '24 hours'
                   OR (i.closed_at IS NULL
                       AND i.updated_at IS NULL))
              AND (i.state = 'open' OR c.is_claimed)
            ORDER BY i.id
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _pull_requests_at(db, moment, timings) -> list[dict]:
    """The board's pull requests as they stood at the
    moment: the twin versions effective then standing
    open, in the standing board binding's shape."""
    rows = _timed(
        timings, "pull_requests",
        lambda: _dict_rows(
            db,
            """
            SELECT r.owner AS repo_owner, r.name AS repo_name,
                   p.number, p.title, p.state
            FROM (
                SELECT * FROM pull_requests
                WHERE sys_period @> %(m)s::timestamptz
                UNION ALL
                SELECT * FROM pull_requests_history
                WHERE sys_period @> %(m)s::timestamptz
            ) p
            JOIN repositories r ON r.id = p.repository_id
            WHERE p.state = 'open'
            ORDER BY r.owner, r.name, p.number
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


#: The twin CTE for one table, standing alone in a
#: branch that needs only that table's versions.
def _twin_cte(table: str, alias: str) -> str:
    return (
        f"{alias} AS ("
        f" SELECT * FROM {table} WHERE sys_period @> %(m)s::timestamptz"
        f" UNION ALL SELECT * FROM {table}_history"
        f" WHERE sys_period @> %(m)s::timestamptz )"
    )


def _flag_stops_at(db, moment, timings) -> list[dict]:
    """The flag stops open at the moment: their rows'
    own lifecycle moments carry the standing — stopped
    by the moment, and not cleared by it — with the
    worker's name read from the twin version effective
    then, in the standing binding's shape."""
    rows = _timed(
        timings, "flag_stops",
        lambda: _dict_rows(
            db,
            "WITH " + _twin_cte("workers", "w_at") + """
            SELECT f.id, f.worker_id, w.name AS worker_name,
                   f.species, f.act, f.tree, f.stopped_at,
                   true AS open
            FROM flag_stops f
            LEFT JOIN w_at w ON w.id = f.worker_id
            WHERE f.stopped_at <= %(m)s
              AND (f.cleared_at IS NULL OR f.cleared_at > %(m)s)
            ORDER BY f.id
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _queue_at(db, moment, timings) -> list[dict]:
    """The queue lane as it stood at the moment: the
    rows that had queued by it and not finished by it,
    their state derived from their own moments (a row
    started by the moment stands started, else queued;
    a start the moment had not reached does not
    stand), in the standing lane binding's shape."""
    rows = _timed(
        timings, "queue",
        lambda: _dict_rows(
            db,
            "WITH " + _twin_cte("workers", "w_at") + ", "
            + _twin_cte("issues", "i_at") + """
            SELECT q.id, q.queue,
                   CASE WHEN q.started_at IS NOT NULL
                             AND q.started_at <= %(m)s
                        THEN 'started' ELSE 'queued' END AS state,
                   w.name AS worker_name, q.kind,
                   CASE WHEN q.started_at <= %(m)s
                        THEN q.started_at END AS started_at,
                   i.number AS issue_number
            FROM resource_queue q
            LEFT JOIN w_at w ON w.id = q.worker_id
            LEFT JOIN i_at i ON i.id = q.issue_id
            WHERE q.queued_at <= %(m)s
              AND (q.finished_at IS NULL OR q.finished_at > %(m)s)
            ORDER BY q.id
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _work_records_at(db, moment, timings) -> list[dict]:
    """The completed set as it stood at the moment:
    the Jobs finished by it, newest first, under the
    standing window's own bound — the names and titles
    read from the twin versions effective then, in
    the standing window binding's shape."""
    rows = _timed(
        timings, "work_records",
        lambda: _dict_rows(
            db,
            "WITH " + _twin_cte("workers", "w_at") + ", "
            + _twin_cte("issues", "i_at") + ", "
            + _twin_cte("pull_requests", "p_at") + """
            SELECT r.owner AS repo_owner, r.name AS repo_name,
                   COALESCE(i.number, p.number) AS number,
                   COALESCE(i.title, p.title) AS title,
                   w.name AS worker_name,
                   j.desk, j.door, j.finished_at, j.outcome
            FROM work_records j
            JOIN w_at w ON w.id = j.worker_id
            LEFT JOIN i_at i ON i.id = j.issue_id
            LEFT JOIN p_at p ON p.id = j.pull_request_id
            JOIN repositories r
              ON r.id = COALESCE(i.repository_id, p.repository_id)
            WHERE j.finished_at IS NOT NULL
              AND j.finished_at <= %(m)s
            ORDER BY j.finished_at DESC, j.id DESC
            LIMIT 100
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _flow_at(db, moment, timings) -> list[dict]:
    """The flow as it stood at the moment: the standing
    view's three event branches with every stage
    bounded at the moment — a delivery stands at its
    writing where the writing stands by the moment,
    and at its delivery only where the delivery does;
    a movement stands where it was recorded by the
    moment, under the view's own private-marks
    scoping; a wake entry at its entering, and at its
    disposition only where the disposition stands by
    the moment — under the view's own bounds restated
    at the moment (each branch its newest twenty-five
    stages by the moment, the window its newest
    sixty)."""
    rows = _timed(
        timings, "flow",
        lambda: _dict_rows(
            db,
            """
            SELECT stream, kind, stage, at, desk, actor,
                   subject, gist, detail, id
            FROM (
                SELECT 'delivery'::text AS stream, d.kind AS kind,
                       'written'::text AS stage, d.created_at AS at,
                       d.desk, d.sender AS actor,
                       d.addressee AS subject, d.summary AS gist,
                       COALESCE(NULLIF(d.ask, ''),
                           CASE WHEN d.refs = '{}'::jsonb THEN ''
                                ELSE d.refs::text END, '') AS detail,
                       d.id
                FROM deliveries d
                WHERE d.created_at <= %(m)s
                ORDER BY d.created_at DESC, d.id DESC
                LIMIT 25
            ) flow_written
            UNION ALL
            SELECT stream, kind, stage, at, desk, actor, subject,
                   gist, detail, id
            FROM (
                SELECT 'delivery'::text AS stream, d.kind AS kind,
                       'delivered'::text AS stage,
                       d.delivered_at AS at,
                       d.desk AS desk, d.sender AS actor,
                       d.addressee AS subject, d.summary AS gist,
                       COALESCE(NULLIF(d.ask, ''),
                           CASE WHEN d.refs = '{}'::jsonb THEN ''
                                ELSE d.refs::text END, '') AS detail,
                       d.id AS id
                FROM deliveries d
                WHERE d.delivered_at IS NOT NULL
                  AND d.delivered_at <= %(m)s
                ORDER BY d.delivered_at DESC, d.id DESC
                LIMIT 25
            ) flow_delivered
            UNION ALL
            SELECT stream, kind, stage, at, desk, actor, subject,
                   gist, detail, id
            FROM (
                SELECT 'movement'::text AS stream, o.kind AS kind,
                       o.kind AS stage, o.occurred_at AS at,
                       o.desk AS desk, o.worker AS actor,
                       o.issue_ref AS subject,
                       COALESCE(NULLIF(o.label, ''), o.summary)
                           AS gist,
                       o.summary AS detail, o.id AS id
                FROM surface_observations o
                WHERE o.occurred_at <= %(m)s
                  AND NOT EXISTS (
                      SELECT 1 FROM private_marks pm
                      WHERE pm.name = o.worker
                        AND pm.marked_at <= (
                            SELECT min(o2.occurred_at)
                            FROM surface_observations o2
                            WHERE o2.worker = o.worker))
                ORDER BY o.occurred_at DESC, o.id DESC
                LIMIT 25
            ) flow_movements
            UNION ALL
            SELECT stream, kind, stage, at, desk, actor, subject,
                   gist, detail, id
            FROM (
                SELECT 'wake'::text AS stream, we.kind AS kind,
                       'entered'::text AS stage,
                       we.entered_at AS at,
                       ''::text AS desk, ''::text AS actor,
                       we.subject AS subject, we.subject AS gist,
                       CASE WHEN we.refs = '{}'::jsonb THEN ''
                            ELSE we.refs::text END AS detail,
                       we.id AS id
                FROM wake_entries we
                WHERE we.entered_at <= %(m)s
                ORDER BY we.entered_at DESC, we.id DESC
                LIMIT 25
            ) flow_wakes
            UNION ALL
            SELECT stream, kind, stage, at, desk, actor, subject,
                   gist, detail, id
            FROM (
                SELECT 'wake'::text AS stream, we.kind AS kind,
                       we.disposition AS stage,
                       we.disposed_at AS at,
                       ''::text AS desk, ''::text AS actor,
                       we.subject AS subject, we.subject AS gist,
                       we.disposition_reason AS detail,
                       we.id AS id
                FROM wake_entries we
                WHERE we.disposed_at IS NOT NULL
                  AND we.disposed_at <= %(m)s
                ORDER BY we.disposed_at DESC, we.id DESC
                LIMIT 25
            ) flow_disposed
            ORDER BY at DESC, stream, id DESC
            LIMIT 60
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _notices_at(db, moment, timings) -> list[dict]:
    """The notices as they stood at the moment: the
    standing composition (GR #3027) bounded at the
    moment — the layer's record tail fired by it and
    the design schema's own tail fired by it where
    that schema stands, in one stream, newest first,
    under the standing window of 200."""
    def read():
        layer = _dict_rows(
            db,
            """
            SELECT id, channel, payload, fired_at,
                   'domain' AS source
            FROM notices
            WHERE fired_at <= %(m)s
            ORDER BY fired_at DESC, id DESC
            LIMIT 200
            """,
            {"m": moment},
        )
        rows = [
            {key: _wire(value) for key, value in row.items()}
            for row in layer
        ]
        stands = _dict_rows(
            db, "SELECT to_regclass('design.notices')"
                " IS NOT NULL AS stands")[0]["stands"]
        if stands:
            design_rows = _dict_rows(
                db,
                """
                SELECT id, channel, payload, fired_at,
                       'design' AS source
                FROM design.notices
                WHERE fired_at <= %(m)s
                ORDER BY fired_at DESC, id DESC
                LIMIT 200
                """,
                {"m": moment},
            )
            rows.extend(
                {key: _wire(value) for key, value in row.items()}
                for row in design_rows)
            rows.sort(
                key=lambda row: (row["fired_at"], row["id"]),
                reverse=True)
            rows = rows[:200]
        return rows

    return _timed(timings, "notices", read)


def _corrections_at(db, moment, timings):
    """The corrections as they stood at the moment:
    the window's newest five corrections fired by it,
    and the kinds counted over every correction fired
    by it — the standing views' shapes over the
    moment's record."""
    window = _timed(
        timings, "corrections",
        lambda: _dict_rows(
            db,
            """
            SELECT kind, ground, corrected_at
            FROM reconciler_corrections
            WHERE corrected_at <= %(m)s
            ORDER BY corrected_at DESC, id DESC
            LIMIT 5
            """,
            {"m": moment},
        ),
    )
    kinds = _timed(
        timings, "correction_kinds",
        lambda: _dict_rows(
            db,
            """
            SELECT kind, count(*)::integer AS standing
            FROM reconciler_corrections
            WHERE corrected_at <= %(m)s
            GROUP BY kind
            ORDER BY kind
            """,
            {"m": moment},
        ),
    )
    return _wired(window), _wired(kinds)


def _figures_at(db, moment, timings) -> list[dict]:
    """The figures as they stood at the moment: the
    standing view's flag counts over the texts
    recorded by the moment."""
    rows = _timed(
        timings, "figures",
        lambda: _dict_rows(
            db,
            """
            SELECT u.flag AS flag, count(*)::integer AS hits
            FROM sanitized_texts s
            CROSS JOIN LATERAL unnest(s.flags) AS u(flag)
            WHERE s.created_at <= %(m)s
            GROUP BY u.flag
            ORDER BY u.flag
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _enrolments_at(db, moment, timings) -> list[dict]:
    """The enrolment standing as it stood at the
    moment: the latest record per surface by the
    moment, the registry's revocation judged at the
    moment (a stamp the moment had not reached does
    not stand in the frame), a host's stamp deriving
    its personas with it — the standing view's own
    derivation read at the moment."""
    rows = _timed(
        timings, "enrolments",
        lambda: _dict_rows(
            db,
            """
            SELECT latest.surface,
                   CASE WHEN COALESCE(own_revoked.revoked_at,
                                      host_revoked.revoked_at)
                             IS NOT NULL
                        THEN 'revoked' ELSE latest.standing
                   END AS standing,
                   COALESCE(own_revoked.revoked_at,
                            host_revoked.revoked_at,
                            latest.at) AS at,
                   latest.source,
                   types.name AS kind,
                   own.shape AS shape,
                   own.host AS host
            FROM (SELECT DISTINCT ON (surface)
                         surface, standing, at, source
                  FROM surface_enrolments
                  WHERE at <= %(m)s
                  ORDER BY surface, at DESC, id DESC) latest
            JOIN surfaces own ON own.key = latest.surface
            LEFT JOIN surfaces host ON host.key = own.host
            LEFT JOIN surface_types types ON types.id = own.type_id
            LEFT JOIN LATERAL (
                SELECT CASE WHEN own.revoked_at <= %(m)s
                            THEN own.revoked_at END AS revoked_at
            ) own_revoked ON true
            LEFT JOIN LATERAL (
                SELECT CASE WHEN host.revoked_at <= %(m)s
                            THEN host.revoked_at END AS revoked_at
            ) host_revoked ON true
            ORDER BY latest.surface
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _presence_at(db, moment, timings) -> list[dict]:
    """The user's presence as it stood at the moment:
    the latest interaction per subject, surface, and
    desk by the moment, from the interactions record
    alone — the standing view's own derivation read
    at the moment."""
    rows = _timed(
        timings, "presence",
        lambda: _dict_rows(
            db,
            """
            SELECT COALESCE(registry.login, latest.subject)
                       AS "user",
                   latest.surface AS surface,
                   latest.desk AS desk,
                   latest.source_ref AS last_act,
                   latest.acted_at AS at,
                   latest.source AS source
            FROM (
                SELECT DISTINCT ON (i.subject, i.surface, i.desk)
                       i.subject, i.surface, i.desk,
                       i.source_ref, i.acted_at, i.source
                FROM user_interactions i
                WHERE i.acted_at <= %(m)s
                ORDER BY i.subject, i.surface, i.desk,
                         i.acted_at DESC, i.id DESC
            ) latest
            JOIN surfaces registry ON registry.key = latest.subject
            ORDER BY latest.acted_at DESC
            """,
            {"m": moment},
        ),
    )
    return _wired(rows)


def _extents_at(workers, flag_stops) -> dict:
    """The standing extent over the frame's own
    workers, in the extent view's terms: the working
    class (not a desk, not stale, under no open flag
    stop the frame carries), the desks, and the
    stopped class — counted over the frame's rows
    exactly as the view counts over the scene's."""
    stopped_ids = {
        row["worker_id"] for row in flag_stops
        if row.get("worker_id") is not None
    }
    workers_count = 0
    desks = 0
    stopped = 0
    for row in workers:
        if row.get("kind") == "desk":
            desks += 1
        elif row.get("id") in stopped_ids:
            stopped += 1
        elif row.get("stale") is not True:
            workers_count += 1
    return {
        "workers": workers_count,
        "desks": desks,
        "stopped": stopped,
    }


def read_replay_state(db, moment: datetime) -> dict:
    """The page's state as it stood at ``moment`` (GR
    #3216): the as-of document in the standing answer's
    shape — each member the moment's rows in its
    binding's shape, the absent members riding empty
    and named in the frame, the presentation's
    generation the moment itself (the frame's version:
    the page's as-of line reads the moment it stands
    at), and the replay frame beside the state: the
    moment, the period standing at it where one
    stands, the direction supply's standing at it,
    the absences, and every branch's timing."""
    timings: dict = {}
    state: dict = {}
    state["workers"] = _workers_at(db, moment, timings)
    state["issues"] = _issues_at(db, moment, timings)
    state["pull_requests"] = _pull_requests_at(db, moment, timings)
    state["flag_stops"] = _flag_stops_at(db, moment, timings)
    state["triggers"] = []
    state["queue"] = _queue_at(db, moment, timings)
    state["work_records"] = _work_records_at(db, moment, timings)
    state["conditions"] = []
    state["condition_kinds"] = []
    corrections, correction_kinds = _corrections_at(
        db, moment, timings)
    state["corrections"] = corrections
    state["correction_kinds"] = correction_kinds
    state["figures"] = _figures_at(db, moment, timings)
    state["flow"] = _flow_at(db, moment, timings)
    state["enrolments"] = _enrolments_at(db, moment, timings)
    state["surface_activity"] = []
    state["presence"] = _presence_at(db, moment, timings)
    state["notices"] = _notices_at(db, moment, timings)
    state["extents"] = _extents_at(
        state["workers"], state["flag_stops"])
    for member in ("triggers", "conditions", "condition_kinds",
                   "surface_activity"):
        timings[member] = 0.0

    def period_at():
        return _dict_rows(
            db,
            """
            SELECT id, started_at, ended_at, route
            FROM livestream_periods
            WHERE started_at <= %(m)s
              AND (ended_at IS NULL OR ended_at > %(m)s)
            ORDER BY started_at, id
            """,
            {"m": moment},
        )

    covering = _timed(timings, "periods", period_at)
    frame = {
        "at": _wire(moment),
        "period": _wired(covering[:1])[0] if covering else None,
        "direction": {
            "in_period": bool(covering),
        },
        "absent": [dict(entry) for entry in _ABSENT],
        "timings": timings,
    }
    return {
        "state": state,
        "presentation": {"generation": _wire(moment)},
        "replay": frame,
    }
