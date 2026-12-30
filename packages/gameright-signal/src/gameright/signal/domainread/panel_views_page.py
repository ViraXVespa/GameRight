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
        # is this subset, stated here.
        "standing_scene_workers",
        """CREATE OR REPLACE VIEW standing_scene_workers AS
SELECT w.id, w.name, w.kind, w.standing, w.parent_id,
       w.desk_name, w.current_item, w.last_movement,
       w.stale, w.stale_since, w.quiet_kind,
       w.quiet_object, w.door
FROM presentation_workers w
WHERE w.standing = 'open'
  AND w.stale IS NOT TRUE
  AND w.id IS NOT NULL
  AND w.desk_name IS NOT NULL AND w.desk_name <> ''""",
    ),
    (
        # The standing extent the Work panel states:
        # the layer's standing-open count over the
        # current set's panel, as one row — the rows
        # that stand stale or unplaceable do not
        # travel the page's route, so the extent the
        # panel states is the db's count, not a
        # reader's arithmetic over a subset.
        "standing_worker_extent",
        """CREATE OR REPLACE VIEW standing_worker_extent AS
SELECT count(*)::integer AS workers
FROM presentation_workers
WHERE standing = 'open'""",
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
FROM presentation_issues i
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
FROM presentation_pull_requests p
WHERE p.state = 'open'""",
    ),
    (
        # The open flag stops over their panel:
        # every read on the page reads open stops
        # only; a cleared stop is history the
        # signed route keeps.
        "standing_open_flag_stops",
        """CREATE OR REPLACE VIEW standing_open_flag_stops AS
SELECT f.id, f.worker_id, f.worker_name, f.species,
       f.act, f.tree, f.stopped_at, f.open
FROM presentation_flag_stops f
WHERE f.open""",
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
FROM presentation_resource_entries q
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
FROM presentation_work_records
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
FROM presentation_conditions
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
    FROM presentation_conditions c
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
FROM presentation_corrections
GROUP BY kind""",
    ),
    (
        # The corrections' window: the newest five
        # over the corrections panel — the panel's
        # drawn set, as a definition.
        "standing_corrections_window",
        """CREATE OR REPLACE VIEW standing_corrections_window AS
SELECT kind, ground, corrected_at
FROM presentation_corrections
ORDER BY corrected_at DESC, id DESC
LIMIT 5""",
    ),
)
