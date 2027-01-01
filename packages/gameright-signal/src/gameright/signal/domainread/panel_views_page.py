from __future__ import annotations


#: The page's bindings (GR #2776): the views the
#: signal page's pictures bind, in the Author's
#: principle — the models for the page's View Models
#: are the db itself. Each binding stands on the
#: prepared panel it reads (the layer's own form:
#: ``standing_current_workers`` and ``standing_doors``
#: already stand on prepared panels), and carries in
#: its definition the two things the retired Python
#: projection used to carry at compose time: the
#: picture's columns, named; and the picture's bound,
#: where the picture reads a window and not the
#: record. The standing views beneath keep the whole
#: record for their other readers; a binding is the
#: picture's shape stated once, in the layer, and
#: the serve's public read places the bindings' rows
#: under the answer untouched.
_PANEL_VIEW_PART_5 = (
    (
        # The scene's set: the workers the page
        # draws — standing open, not stale, and
        # placeable (an id and a desk name, the
        # placement the scene itself reads) — over
        # the current set's prepared panel. The
        # panel keeps every standing row; the scene
        # is this subset, stated here. A desk head
        # stands in the set by its assignment even
        # when its tree stands silent (GR #2871:
        # the desk set is the declared set, GR
        # #2808 — a quiet desk is hidden by the
        # page's reveal, not dropped by the layer),
        # its stale flag stated on its row; the
        # not-stale term binds the seats.
        "standing_scene_workers",
        """CREATE OR REPLACE VIEW standing_scene_workers AS
SELECT w.id, w.name, w.kind, w.standing, w.parent_id,
       w.desk_name, w.current_item, w.last_movement,
       w.stale, w.stale_since, w.quiet_kind,
       w.quiet_object, w.door,
       w.assignment_steps, w.assignment_routing
FROM standing_current_workers w
WHERE w.standing = 'open'
  AND (w.stale IS NOT TRUE OR w.kind = 'desk')
  AND w.id IS NOT NULL
  AND w.desk_name IS NOT NULL AND w.desk_name <> ''""",
    ),
    (
        # The notices record's tail (GR #3027): the
        # layer's own notices, newest first, bounded
        # at the standing window — the read's cost
        # bounded by the window, never by the
        # stream's size. The design schema's record
        # composes into the same member at the read
        # (reads.read_page_state), under its own
        # jurisdiction: one stream on the page, two
        # records at rest.
        "standing_notices",
        """CREATE OR REPLACE VIEW standing_notices AS
SELECT id, channel, payload, fired_at, 'domain' AS source
FROM notices
ORDER BY fired_at DESC, id DESC
LIMIT 200""",
    ),
    (
        # The open flag stops over their panel:
        # every read on the page reads open stops
        # only; a cleared stop is history the
        # signed route keeps. The view stands ahead
        # of the extent below, whose stopped class
        # reads it (GR #3016).
        "standing_open_flag_stops",
        """CREATE OR REPLACE VIEW standing_open_flag_stops AS
SELECT f.id, f.worker_id, f.worker_name, f.species,
       f.act, f.tree, f.stopped_at, f.open
FROM standing_flag_stops f
WHERE f.open""",
    ),
    (
        # The standing extent the Work panel states:
        # the standing classes, counted once, here
        # (GR #3016). The scene's set above is the
        # rows the page draws; this row is the count
        # every figure on the page binds — the Work
        # panel's headline and the serve's own
        # sampler alike (GR #2008's stated form: the
        # sampler's set is the set the page's counts
        # bind). Before this cure the extent counted
        # the scene's rows whole — desks and
        # flag-stopped seats inside a figure labelled
        # workers standing — while the sampler
        # counted the working class (open, not stale,
        # not stopped, GR #1351's grouping term), and
        # the page stated 12 and 0 for one fact in
        # one minute. The classes stand stated
        # separately now: workers (the working
        # class), desks (the declared desk set),
        # stopped (standing seats under an open flag
        # stop, in neither working class, GR #1693).
        "standing_worker_extent",
        """CREATE OR REPLACE VIEW standing_worker_extent AS
SELECT count(*) FILTER (
           WHERE w.kind IS DISTINCT FROM 'desk'
             AND w.stale IS NOT TRUE
             AND NOT EXISTS (
                 SELECT 1 FROM standing_open_flag_stops f
                 WHERE f.worker_id = w.id)
       )::integer AS workers,
       count(*) FILTER (
           WHERE w.kind = 'desk')::integer AS desks,
       count(*) FILTER (
           WHERE w.kind IS DISTINCT FROM 'desk'
             AND EXISTS (
                 SELECT 1 FROM standing_open_flag_stops f
                 WHERE f.worker_id = w.id)
       )::integer AS stopped
FROM standing_scene_workers w""",
    ),
    (
        # The Board's open tab: open rows (the
        # Board's draws and counts) and claimed rows
        # of any state (the scene's items, the
        # panel's claimed count) over the issues
        # panel, whose own window (GR #2420, slice
        # 4) already bounds the terminal tail. A
        # closed unclaimed row is drawn nowhere and
        # counted nowhere; it does not travel.
        "standing_board_issues",
        """CREATE OR REPLACE VIEW standing_board_issues AS
SELECT i.id, i.repo_owner, i.repo_name, i.number,
       i.title, i.state, i.milestone, i.is_claimed,
       i.claimed_by, i.claimed_by_name,
       i.claimed_by_desk_name, i.claimed_at
FROM standing_issues i
WHERE i.state = 'open' OR i.is_claimed""",
    ),
    (
        # The scene's pull requests: the open rows
        # over their panel — the page counts open
        # pull requests and resolves a worker's work
        # in hand against the member; no merged or
        # closed row is drawn.
        "standing_board_pull_requests",
        """CREATE OR REPLACE VIEW standing_board_pull_requests AS
SELECT p.repo_owner, p.repo_name, p.number,
       p.title, p.state
FROM standing_pull_requests p
WHERE p.state = 'open'""",
    ),
    (
        # The queue lane: the standing states over
        # the resource panel — a started entry is
        # the lane's tenant, the queued stand
        # staged; a finished or failed row is drawn
        # nowhere.
        "standing_queue_lanes",
        """CREATE OR REPLACE VIEW standing_queue_lanes AS
SELECT q.id, q.queue, q.state, q.worker_name,
       q.kind, q.started_at, q.issue_number
FROM standing_resource_entries q
WHERE q.state IN ('started', 'queued')""",
    ),
    (
        # The Board's completed tab: the newest
        # hundred finished over the work records
        # panel. The bound is this definition's —
        # the tab draws recently completed work,
        # a current window, never the history; the
        # standing view keeps the whole record.
        "standing_work_window",
        """CREATE OR REPLACE VIEW standing_work_window AS
SELECT repo_owner, repo_name, number, title,
       worker_name, desk, door, finished_at, outcome
FROM standing_work_records
ORDER BY finished_at DESC, id DESC
LIMIT 100""",
    ),
    (
        # The noticing's kinds: one row per
        # standing condition kind over the
        # conditions panel — its standing count
        # and the span its instances stand over.
        # The picture states the noticing whole in
        # kind and count from this view; the
        # instances it names stand in the window
        # below.
        "standing_condition_kinds",
        """CREATE OR REPLACE VIEW standing_condition_kinds AS
SELECT condition, count(*)::integer AS standing,
       min(since) AS oldest, max(since) AS newest
FROM standing_conditions
GROUP BY condition""",
    ),
    (
        # The noticing's window: the newest ten
        # instances of each kind over the
        # conditions panel, in the condition row's
        # own shape. The bound is this definition's
        # — ten named instances per kind, however
        # many stand; the kind's view above states
        # how many stand, and the full set stands
        # behind the signed route.
        "standing_conditions_window",
        """CREATE OR REPLACE VIEW standing_conditions_window AS
SELECT condition, "table", row_id, key, ground, since
FROM (
    SELECT c.condition, c."table", c.row_id, c.key,
           c.ground, c.since,
           row_number() OVER (
               PARTITION BY c.condition
               ORDER BY c.since DESC, c.row_id DESC
           ) AS place
    FROM standing_conditions c
) ranked
WHERE place <= 10""",
    ),
    (
        # The corrections' kinds: one row per kind
        # over the corrections panel, with its
        # standing count — the panel's counts read
        # this view; the grounds it draws stand in
        # the window below.
        "standing_correction_kinds",
        """CREATE OR REPLACE VIEW standing_correction_kinds AS
SELECT kind, count(*)::integer AS standing
FROM standing_corrections
GROUP BY kind""",
    ),
    (
        # The chain's flow (GR #2798): the signals
        # themselves, moving — one row per stage of
        # the record's own traffic, in one event
        # shape. Three branches of the layer's own
        # record, no new store and no second
        # derivation: a delivery stands at its
        # writing and again at its delivery (the
        # lifecycle its row carries); a worker
        # movement stands as the Monitor recorded it
        # (the surface_observations rows, each an
        # event with its moment); a wake entry
        # stands at its entering and at its
        # disposition where one stands. The private
        # sphere's rule stands in the movement
        # branch in its own view's terms (GR #2793):
        # a worker whose mark stands at or before
        # its earliest observation contributes no
        # movement, the scoping
        # standing_surface_observations states,
        # carried per row. The rows carry the
        # zoom rule's levels in their own columns
        # (GR #2803): the gist — the item's standing
        # viewer line (a delivery's summary, a
        # movement's label, a wake's subject) — and
        # the detail, the fuller stored text of the
        # same item (a delivery's ask, a movement's
        # summary, a wake's disposition reason);
        # the page binds the level its zoom names.
        # The bound is this definition's: each
        # branch contributes its newest twenty-five
        # stages and the window carries the newest
        # sixty overall — the flow as it stands and
        # just moved, never the history, which
        # stands behind the signed read.
        "standing_flow_window",
        """CREATE OR REPLACE VIEW standing_flow_window AS
SELECT stream, kind, stage, at, desk, actor, subject,
       gist, detail, id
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
    ORDER BY d.created_at DESC, d.id DESC
    LIMIT 25
) flow_written
UNION ALL
SELECT stream, kind, stage, at, desk, actor, subject,
       gist, detail, id
FROM (
    SELECT 'delivery'::text AS stream, d.kind AS kind,
           'delivered'::text AS stage, d.delivered_at AS at,
           d.desk AS desk, d.sender AS actor,
           d.addressee AS subject, d.summary AS gist,
           COALESCE(NULLIF(d.ask, ''),
               CASE WHEN d.refs = '{}'::jsonb THEN ''
                    ELSE d.refs::text END, '') AS detail,
           d.id AS id
    FROM deliveries d
    WHERE d.delivered_at IS NOT NULL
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
           COALESCE(NULLIF(o.label, ''), o.summary) AS gist,
           o.summary AS detail, o.id AS id
    FROM surface_observations o
    WHERE NOT EXISTS (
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
           'entered'::text AS stage, we.entered_at AS at,
           ''::text AS desk, ''::text AS actor,
           we.subject AS subject, we.subject AS gist,
           CASE WHEN we.refs = '{}'::jsonb THEN ''
                ELSE we.refs::text END AS detail,
           we.id AS id
    FROM wake_entries we
    ORDER BY we.entered_at DESC, we.id DESC
    LIMIT 25
) flow_wakes
UNION ALL
SELECT stream, kind, stage, at, desk, actor, subject,
       gist, detail, id
FROM (
    SELECT 'wake'::text AS stream, we.kind AS kind,
           we.disposition AS stage, we.disposed_at AS at,
           ''::text AS desk, ''::text AS actor,
           we.subject AS subject, we.subject AS gist,
           we.disposition_reason AS detail, we.id AS id
    FROM wake_entries we
    WHERE we.disposed_at IS NOT NULL
    ORDER BY we.disposed_at DESC, we.id DESC
    LIMIT 25
) flow_disposed
ORDER BY at DESC, stream, id DESC
LIMIT 60""",
    ),
    (
        # The corrections' window: the newest five
        # over the corrections panel — the panel's
        # drawn set, as a definition.
        "standing_corrections_window",
        """CREATE OR REPLACE VIEW standing_corrections_window AS
SELECT kind, ground, corrected_at
FROM standing_corrections
ORDER BY corrected_at DESC, id DESC
LIMIT 5""",
    ),
)
