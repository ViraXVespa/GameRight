"""The read layer (GR #1767): the settled SQL design's
composition, standing where the standing projection
stood.

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper). Its read form
runs in two storeys, and the distinction between them
is the Author's own correction (2026-12-22, verbatim:
"Well... Nothing should have to rebuild on draw...
Does python not have MVVM or something?"):

- **The views are the model-side composition.** A
  plain view is the one-read composition — the query
  runs at read time over the live tables, so it cannot
  go stale and there is nothing to maintain. This is
  the form the Author directed in December and the
  journal system retired: ``standing_state`` composing
  workers, items (their claim state read off the issue
  rows), pull requests, triggers, flag stops, the
  finished Jobs, the resource panel, and figures in
  one SELECT, with per-panel views beneath it where a
  panel reads alone.
- **The prepared presentation state is what a surface
  draws from.** The ViewModel in the pattern's terms:
  materialized views over the composition, held ready
  and refreshed when the model changes, so a draw is a
  bind to prepared state, never a computation.
  Relations — the desk/Orchestrator/worker relations
  the assignments table names — are placed in the
  prepared state at refresh, read from the table that
  dictates them, not reconstructed from the parentage
  chain for display.

The refresh is the database's own machinery, not a
fold beside the writes. PostgreSQL cannot refresh a
materialized view inside the transaction whose change
it would carry, so the mechanism is the design's own
notification shape: a trigger on each composed table
fires ``pg_notify`` with a small key payload — the
table's name — at commit, and a listener in the
serve's neighbourhood (:class:`PresentationRefresher`)
wakes on the notice and refreshes. The refresh is the
database recomputing its own view definitions; no
Python code derives any row of the prepared state.
Each refresh stands recorded in
``presentation_refreshes`` — its generation, its
moment, and the keys that drove it — so a surface (and
a test) reads the refresh's own record to know the
prepared state moved, never a timing.

The serve's compositions stand here as the reads the
serve answers from: :func:`read_state` (the prepared
state whole, in one request, with the refresh record
that stands under it), :func:`read_panel` (one panel
of the prepared state), :func:`read_census` (the
census as a query — indexed aggregates over the
domain tables, no maintained count anywhere), and
:func:`pr_verdict` (one pull request's verdict
composed from its row's ``checks`` — the per-run facts
the write side lands on the row, judged with the
house's green vocabulary). Every one of them answers
from this layer alone: no journal, no projection.

What stands here is the layer and its proofs only: no
writer fills these tables (the write side is
GR #1765), no consumer is re-homed onto the reads
(GR #1768), the page build that draws from the
prepared state is GR #1732's — it resumes against this
build, and the tie stands recorded on both faces — and
nothing here touches a live deployment. The draft's
four open questions stand open; this build settles
none of them. The census carries no materialized
count: no count in this layer has been measured hot,
and the draft names a materialized count an exception
to be stated where measurement names it — none has.

The notification set is the tables the composition
reads. ``samples`` stands outside it by design: the
series is a sibling read with its own cadence, not a
panel of the composed state, and a sample's landing
changes nothing a draw binds.

The work_records panel (GR #1786) completes the
composition as landed: the settled design names the
Job's record — worker, item, desk and door as they
stood, started and finished, outcome, proof — as
what the Board's recently-completed tab reads, and
the panel stands in its siblings' form, one row per
finished Job, newest finish first: its plain view,
its prepared panel, its member in the composed
document. GR #1732's tab binds the member as it
stands; no page change rides this build.

The noticing (GR #1822) stands in this layer as two
further panels and a mark on the worker row:

- **The conditions** (``standing_conditions``): the
  standings the reconciler exists for — the four
  conditions its branches picture, stated in the
  corrected audit's plain words, and the launcher's
  death condition beside them — each standing
  instance one row, countable and named, whether or
  not the corresponding branch can see it. A
  condition is a fact about the record as it stands,
  not a count of a pass's firings: the branch-visible
  forms (a holder standing finished in the tables)
  and the audit's proved unseen forms (a holder gone
  in the world, its row standing open) stand in the
  one view, each row's ground stating which form it
  is.
- **The corrections** (``standing_corrections``): the
  reconciler's own corrections, persisted by the
  pass in its correction's transaction
  (``reconciler_corrections``), carried newest first
  with their grounds — the shrinkage of the
  reconciler's reason to exist, readable at a glance.
- **The aged standing on the worker row**: a worker
  standing open with no sign of life carries the
  fold's stale mark (GR #1365, carried into this
  layer below) on its row — ``stale``, with
  ``stale_since`` its last movement — and a died
  worker's row carries its ``exit_state``. The page
  consumes both from the row as the layer states
  them and derives neither (GR #1818's boundary,
  closed by this build).

The relay (GR #1821) stands in the composition in the
same form: the workers panel carries the flag the
asking worker stands under — ``direction_relay_id``,
and the parked state derived from it in the claims
idiom under the Author's settled name,
``direction_requested`` — and the relay panel carries
the exchanges themselves, one row per entry, the
unanswered standing open. A worker parked on an
unanswered relay stands in the prepared document for
exactly as long as its wait stands, by construction:
the flag is a column on the row the panel already
composes, and the entry is a row in the panel beside
it. No second surface carries the wait.

The wake surface (GR #1855) stands in the
composition in the same form: the wake panel carries
the orchestrator's wake rows as they stand — class,
subject, the named row's ref, the refs the
occasioning write carried, the disposition the row
ended in or its standing open — and the composed
document carries the panel as its ``wake_entries``
member. The wake itself stands nowhere here: it is
the notice on the wake channel, and this layer
carries only the record it ends in, as the card's
correction states.

The current set (GR #1843): the composed document's
workers member and the workers panel carry the
current set alone — ``standing_current_workers``, the
standing workers whose standing is not finished. A
finished worker dissolves out of the composition at
its finish's refresh; the current set is the open
set, with the died standing beside the open (the
launcher's death is its own standing, consumed where
it stands by the noticing and the revival rule — it
dissolves on its own disposition, never on the
finish's key). The dissolution is a composition act,
not a deletion: the finished record stands whole in
the workers table and its versions in the history
twin, and ``standing_workers`` stands unfiltered
beneath the current set as the by-id composition —
the holder joins, the merged-PR routing, the claims
read and the relay's desk membership read a finished
row's desk and name off it, for claims and routings
whose holder has finished are standing facts of the
record, not members of the current set. What the
page's fold needs of a finished holder — its desk,
for a claimed item whose holder no longer stands in
the scene — the issue's own member carries instead:
``standing_issues`` states the holder's desk beside
its name (``claimed_by_desk_name``), read off the
same by-id composition.

The stamp and the refresh's survival (GR #1891):
the worker row carries its last movement on every
row — ``last_movement``, the newest trace the
movements view reads — not only under the stale
mark, so the flag's basis stands on the row beside
the flag and a consumer prices the quiet as the
duration it is, from the stamp, never as a verdict
standing alone. The stamp's carriage and the
quiet's ground (GR #1931): the movements view reads
the traces the house's waits leave in this record —
its pull requests' and claimed issues' own
updated_at, its host-queue rows — beside the traces
it always read, and the worker row states the
quiet's ground beside the stamp (``quiet_kind``,
``quiet_object``: the wait's kind and its object,
in the order the waits bind), so a wait the record
can see is movement, and a quiet with no trace
states what it is waiting on instead of rendering
as a bare flag over working work. And the refresh that recomposes
this state is built to survive its own occasions:
a panel the database refuses because it does not
stand at that moment — the read layer's own
re-application drops and recreates panels as a
standing, lawful act — defers, its cycle's record
naming the deferral, and the keys that drove the
cycle stand pending until a refresh completes
whole; the serve's refresher loop re-stands its
ear after any failure of the cycle, and refreshes
on the stand, because notices fired while no ear
stood are lost by the channel's nature. The census
defect this cured stood in the open on the card:
the prepared state froze at one re-application
while the tables and the plain views read
truthfully on, and one document priced the house
wrong in both directions at once — living seats
absent, a finished seat standing.
"""

from __future__ import annotations

from gameright.core.watchverdict import GREEN_CONCLUSIONS

#: The notification channel the composed tables'
#: changes fire on: a wake-up carrying a key (the
#: changed table's name), never the record.
CHANNEL = "gameright_presentation"

#: The series read's bound, in the journal series'
#: standing form (standing.SERIES_MAX_POINTS): past it
#: the points stride, first and last kept.
_SERIES_MAX_POINTS = 1440

#: The tables the composition reads — the notification
#: set. A write to any of them fires the channel at
#: commit; the prepared state refreshes on the wake.
NOTIFIED_TABLES: tuple[str, ...] = (
    "repositories",
    "workers",
    "issues",
    "issue_labels",
    "pull_requests",
    "assignments",
    "resource_queue",
    "worktree_queue",
    "work_records",
    "triggers",
    "trigger_fires",
    "flag_stops",
    "sanitized_texts",
    "deliveries",
    "reconciler_corrections",
    "relay_entries",
    "wake_entries",
    "surface_observations",
)

#: The stale age (GR #1365's weighing, carried into
#: this layer from the fold that derived it): an open
#: worker whose last movement stands more than this
#: many seconds behind the record's head moment — the
#: latest movement the workers' record carries — shows
#: no sign of life. The weighing stands as the fold
#: recorded it: the longest silence a live seat showed
#: between its own movements was some forty minutes,
#: and the witness finding's entries stood nine to
#: eleven hours; two hours stands three times the one
#: and well under the other. The mark is a function of
#: the record's contents — the head is the record's own
#: latest movement, never the wall clock — so the
#: prepared state changes only when the record does,
#: and a movement landing on the worker un-ages it at
#: the next refresh: a read of the present, never a
#: sentence on the past.
STALE_AGE_SECONDS = 7200.0

_NOTIFY_FUNCTION = """CREATE OR REPLACE FUNCTION domainread_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_presentation', TG_TABLE_NAME);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql"""


def _notify_trigger(table: str) -> str:
    return (
        f"DROP TRIGGER IF EXISTS domainread_notify ON {table};\n"
        f"CREATE TRIGGER domainread_notify "
        f"AFTER INSERT OR UPDATE OR DELETE ON {table} "
        f"FOR EACH STATEMENT EXECUTE FUNCTION domainread_notify()"
    )


# ----------------------------------------------------------------
# The views: the model-side composition.
#
# A desk is the workers table's root row, and a
# worker's desk is read by the parentage walk here —
# the chain is lineage, read where lineage is the
# question. The relations a surface draws, though,
# stand in standing_relations, read from the
# assignments table that dictates them.
#
# standing_groupings is the layer's grouping view
# (GR #1826, the Author's ruling of 2026-12-22): a
# prepared grouping assignment is authored once, on
# the board — an umbrella issue whose sub-issues are
# the grouping's members, triage's standing family
# form — and the write side already derives the
# parentage and the labels from that record, one-way,
# exactly as it derives the issues themselves. The
# view composes the projection the seat-refill draw
# reads: one row per umbrella, its members counted by
# standing, and its readiness read off its own record
# — the umbrella carrying triage's unready naming
# (the label grouping:unready, domainassign's word)
# stands unready; its absence is the prepared
# standing. No grouping is authored in this layer;
# the view derives, and the board remains the one
# source of truth.

_PANEL_VIEWS: tuple[tuple[str, str], ...] = (
    (
        # A worker's movements, and the aged standing
        # read off them (GR #1822): the last movement is
        # the newest trace the worker leaves anywhere in
        # the record — its row's own current version,
        # its Jobs' starts and finishes, its claims'
        # taken-ats, its flag stops' stops and clears —
        # and the head is the record's own latest such
        # movement. A worker shows no sign of life when
        # it stands open, is no desk or Orchestrator root
        # (the assignments table names the roots, and a
        # root's silence is its standing, as the fold's
        # job holders stood outside its aging), stands
        # under no open flag stop (a stopped worker never
        # ages, GR #1693: the stop explains the silence),
        # and its last movement stands more than the
        # stale age behind the head. The trace set is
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
WITH movements AS (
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
                   WHERE i.claimed_by = w.id), lower(w.sys_period))
           ) AS last_movement
    FROM workers w
),
head AS (
    SELECT max(last_movement) AS head_moment FROM movements
)
SELECT m.worker_id, m.last_movement, h.head_moment,
       (w.standing = 'open'
        AND NOT EXISTS (
            SELECT 1 FROM assignments a
            WHERE a.root_worker_id = w.id)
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
        # standing is its own statement.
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
               SELECT 1 FROM jsonb_each(p.checks) e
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
       END AS quiet_object
FROM workers w
JOIN roots r ON r.worker_id = w.id
JOIN workers d ON d.id = r.desk_id
JOIN standing_worker_movements mv ON mv.worker_id = w.id""",
    ),
    (
        # The current set (GR #1843): the standing
        # workers the composed current state carries —
        # every standing but the finished. A finished
        # worker dissolves out of the composition; the
        # died stand beside the open until their own
        # disposition. standing_workers stands whole
        # beneath this view as the by-id composition
        # the joins read (the holder's desk, a merged
        # PR's worker, the relay's desk membership):
        # those derivations name finished rows for
        # standing facts, and are not the current set.
        "standing_current_workers",
        """CREATE OR REPLACE VIEW standing_current_workers AS
SELECT *
FROM standing_workers
WHERE standing <> 'finished'""",
    ),
    (
        "standing_relay_entries",
        """CREATE OR REPLACE VIEW standing_relay_entries AS
SELECT e.id,
       e.from_worker_id, f.name AS from_worker_name,
       e.target_worker_id, t.name AS target_worker_name,
       e.message, e.answer,
       e.answered_by, a.name AS answered_by_name,
       e.asked_at, e.answered_at,
       (e.answered_at IS NULL) AS open
FROM relay_entries e
JOIN workers f ON f.id = e.from_worker_id
JOIN workers t ON t.id = e.target_worker_id
LEFT JOIN workers a ON a.id = e.answered_by""",
    ),
    (
        # The orchestrator's wake surface (GR #1855):
        # the wake rows as they stand — each entry's
        # class, its subject in plain words, the row it
        # names stated as its natural ref beside its
        # key, the refs the occasioning write carried,
        # and its disposition, with the standing rows
        # (no disposition yet) marked open. The panel
        # is the record main's retriage cites; the wake
        # itself is the channel's notice, and stands
        # nowhere in this layer.
        "standing_wake_entries",
        """CREATE OR REPLACE VIEW standing_wake_entries AS
SELECT e.id, e.kind, e.subject,
       e.issue_id,
       CASE WHEN i.id IS NOT NULL THEN
           ir.owner || '/' || ir.name || '#' || i.number END
           AS issue_ref,
       e.pull_request_id,
       CASE WHEN p.id IS NOT NULL THEN
           pr.owner || '/' || pr.name || '#' || p.number END
           AS pull_request_ref,
       e.worker_id, w.name AS worker_name,
       e.relay_id, e.refs, e.entered_at,
       e.disposition, e.disposition_reason, e.disposed_at,
       (e.disposition IS NULL) AS open
FROM wake_entries e
LEFT JOIN issues i ON i.id = e.issue_id
LEFT JOIN repositories ir ON ir.id = i.repository_id
LEFT JOIN pull_requests p ON p.id = e.pull_request_id
LEFT JOIN repositories pr ON pr.id = p.repository_id
LEFT JOIN workers w ON w.id = e.worker_id""",
    ),
    (
        # The holder's desk stands on the issue's own
        # member beside its name (GR #1843): read off
        # the by-id composition, so a claimed item
        # whose holder has finished — and so stands
        # outside the current set the document carries
        # — still states the desk it was claimed under.
        "standing_issues",
        """CREATE OR REPLACE VIEW standing_issues AS
SELECT i.id, i.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       i.number, i.title, i.state, i.blocked_by, i.milestone,
       i.claimed_by, h.name AS claimed_by_name, i.claimed_at,
       c.is_claimed, c.can_claim,
       COALESCE((
           SELECT array_agg(l.label ORDER BY l.label)
           FROM issue_labels l WHERE l.issue_id = i.id
       ), '{}'::text[]) AS labels,
       hw.desk_name AS claimed_by_desk_name
FROM issues i
JOIN repositories r ON r.id = i.repository_id
LEFT JOIN workers h ON h.id = i.claimed_by
LEFT JOIN standing_workers hw ON hw.id = i.claimed_by
JOIN issue_claim c ON c.issue_id = i.id""",
    ),
    (
        "standing_pull_requests",
        """CREATE OR REPLACE VIEW standing_pull_requests AS
SELECT p.id, p.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       p.number, p.title, p.state, p.head,
       p.worker_id, w.name AS worker_name,
       p.checks
FROM pull_requests p
JOIN repositories r ON r.id = p.repository_id
LEFT JOIN workers w ON w.id = p.worker_id""",
    ),
    (
        "standing_groupings",
        """CREATE OR REPLACE VIEW standing_groupings AS
SELECT u.id, u.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       u.number, u.title, u.state, u.milestone,
       COALESCE((
           SELECT array_agg(l.label ORDER BY l.label)
           FROM issue_labels l WHERE l.issue_id = u.id
       ), '{}'::text[]) AS labels,
       NOT EXISTS (
           SELECT 1 FROM issue_labels l
           WHERE l.issue_id = u.id AND l.label = 'grouping:unready'
       ) AS ready,
       (count(m.id))::integer AS members,
       (count(m.id) FILTER (WHERE m.state = 'open'))::integer
           AS open_members,
       (count(m.id) FILTER (WHERE m.claimed_by IS NOT NULL))::integer
           AS claimed_members
FROM issues u
JOIN repositories r ON r.id = u.repository_id
JOIN issues m ON m.parent_id = u.id
GROUP BY u.id, r.owner, r.name""",
    ),
    (
        # The house order's standing form (GR #1558):
        # an order is a board-authored record — an
        # issue carrying triage's house-order label —
        # and this view derives its terms one-way from
        # that record, as standing_groupings derives a
        # grouping's: the pool it constrains seating to
        # (the board labels its pool: labels name), the
        # desks it scopes (an empty scope is the
        # house), its named exceptions, the board
        # labels whose emptying lifts it, its mechanics
        # read off its body's field line, and whether
        # it stands — open, and no lift label it names
        # standing emptied. Its own closing is the
        # other lift and reads the same way: a closed
        # order does not stand. No order is authored in
        # this layer; the view derives, and the board
        # remains the one source of truth.
        "standing_orders",
        """CREATE OR REPLACE VIEW standing_orders AS
SELECT o.id, o.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       o.number, o.title, o.state,
       COALESCE((
           SELECT array_agg(substr(l.label, 6) ORDER BY l.label)
           FROM issue_labels l
           WHERE l.issue_id = o.id AND l.label LIKE 'pool:%'
       ), '{}'::text[]) AS pool,
       COALESCE((
           SELECT array_agg(substr(l.label, 7) ORDER BY l.label)
           FROM issue_labels l
           WHERE l.issue_id = o.id AND l.label LIKE 'scope:%'
       ), '{}'::text[]) AS scope,
       COALESCE((
           SELECT array_agg(substr(l.label, 8) ORDER BY l.label)
           FROM issue_labels l
           WHERE l.issue_id = o.id AND l.label LIKE 'except:%'
       ), '{}'::text[]) AS exceptions,
       COALESCE((
           SELECT array_agg(substr(l.label, 6) ORDER BY l.label)
           FROM issue_labels l
           WHERE l.issue_id = o.id AND l.label LIKE 'lift:%'
       ), '{}'::text[]) AS lift,
       (regexp_match(o.body,
           '(?m)^Mechanics:[[:space:]]*([A-Za-z0-9-]+)'))[1]
           AS mechanics,
       lower(o.sys_period) AS authored_at,
       (o.state = 'open' AND NOT EXISTS (
           SELECT 1 FROM issue_labels l
           WHERE l.issue_id = o.id AND l.label LIKE 'lift:%'
             AND NOT EXISTS (
                 SELECT 1 FROM issues i2
                 JOIN issue_labels l2 ON l2.issue_id = i2.id
                 WHERE i2.state = 'open'
                   AND l2.label = substr(l.label, 6))
       )) AS standing
FROM issues o
JOIN repositories r ON r.id = o.repository_id
WHERE EXISTS (
    SELECT 1 FROM issue_labels l
    WHERE l.issue_id = o.id AND l.label = 'house-order')""",
    ),
    (
        "standing_triggers",
        """CREATE OR REPLACE VIEW standing_triggers AS
SELECT t.id, t.name, t.config, t.last_success_at,
       (SELECT count(*)::integer FROM trigger_fires f
        WHERE f.trigger_id = t.id) AS failed_fires,
       (SELECT max(f.fired_at) FROM trigger_fires f
        WHERE f.trigger_id = t.id) AS last_fire_at
FROM triggers t""",
    ),
    (
        "standing_flag_stops",
        """CREATE OR REPLACE VIEW standing_flag_stops AS
SELECT f.id, f.worker_id, w.name AS worker_name,
       f.species, f.act, f.tree, f.stopped_at, f.cleared_at,
       (f.cleared_at IS NULL) AS open
FROM flag_stops f
JOIN workers w ON w.id = f.worker_id""",
    ),
    (
        "standing_work_records",
        """CREATE OR REPLACE VIEW standing_work_records AS
SELECT j.id,
       j.worker_id, w.name AS worker_name,
       j.issue_id, j.pull_request_id,
       r.owner AS repo_owner, r.name AS repo_name,
       COALESCE(i.number, p.number) AS number,
       COALESCE(i.title, p.title) AS title,
       j.desk, j.door, j.started_at, j.finished_at,
       j.outcome, j.proof
FROM work_records j
JOIN workers w ON w.id = j.worker_id
LEFT JOIN issues i ON i.id = j.issue_id
LEFT JOIN pull_requests p ON p.id = j.pull_request_id
JOIN repositories r
  ON r.id = COALESCE(i.repository_id, p.repository_id)
WHERE j.finished_at IS NOT NULL
ORDER BY j.finished_at DESC, j.id DESC""",
    ),
    (
        "standing_resource_entries",
        """CREATE OR REPLACE VIEW standing_resource_entries AS
SELECT q.id, q.queue, q.kind, q.state,
       q.worker_id, w.name AS worker_name,
       q.issue_id, i.number AS issue_number,
       i.repository_id AS issue_repository_id,
       q.queued_at, q.started_at, q.finished_at, q.error
FROM resource_queue q
LEFT JOIN workers w ON w.id = q.worker_id
LEFT JOIN issues i ON i.id = q.issue_id""",
    ),
    (
        "standing_worktree_entries",
        """CREATE OR REPLACE VIEW standing_worktree_entries AS
SELECT q.id, q.name, q.path,
       q.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       q.preparation, q.state, q.job_id,
       q.prepped_at, q.taken_at
FROM worktree_queue q
JOIN repositories r ON r.id = q.repository_id""",
    ),
    (
        "standing_figures",
        """CREATE OR REPLACE VIEW standing_figures AS
SELECT u.flag AS flag, count(*)::integer AS hits
FROM sanitized_texts s
CROSS JOIN LATERAL unnest(s.flags) AS u(flag)
GROUP BY u.flag""",
    ),
    (
        "standing_relations",
        """CREATE OR REPLACE VIEW standing_relations AS
SELECT a.id, a.root_worker_id, w.name AS root_name,
       a.name, a.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       a.door, a.seat_cap
FROM assignments a
JOIN workers w ON w.id = a.root_worker_id
LEFT JOIN repositories r ON r.id = a.repository_id""",
    ),
    (
        # The Surface Monitor's standing observation
        # stands before the conditions view in this
        # tuple: the conditions' unclosed-end branch
        # (GR #1951) reads it, and a view's references
        # must stand before it is created.
        # The Surface Monitor's standing observation
        # (GR #1957): one row per observed worker — its
        # last movement (the newest observation of any
        # kind), its current act (the newest screen, or
        # activity where no screen stands), and its
        # lifecycle state read off the newest lifecycle
        # observation: finished where a finish stands
        # latest, standing where a start does, observed
        # where movements stand with no lifecycle row
        # yet. The desk, label, and issue reference ride
        # the newest started observation, where one
        # stands. This is the member the page's dynamic
        # components read: a seat's status as an
        # observation, not a stamp.
        "standing_surface_observations",
        """CREATE OR REPLACE VIEW standing_surface_observations AS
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
       started.desk AS desk,
       started.issue_ref AS issue_ref
FROM (
    SELECT worker, MAX(occurred_at) AS last_movement_at
    FROM surface_observations
    GROUP BY worker
) w
LEFT JOIN LATERAL (
    SELECT kind, occurred_at
    FROM surface_observations
    WHERE worker = w.worker
      AND kind IN ('started', 'finished')
    ORDER BY occurred_at DESC, id DESC
    LIMIT 1
) life ON true
LEFT JOIN LATERAL (
    SELECT summary, occurred_at
    FROM surface_observations
    WHERE worker = w.worker
      AND kind IN ('screen', 'activity')
    ORDER BY occurred_at DESC, id DESC
    LIMIT 1
) act ON true
LEFT JOIN LATERAL (
    SELECT label, desk, issue_ref
    FROM surface_observations
    WHERE worker = w.worker AND kind = 'started'
    ORDER BY occurred_at DESC, id DESC
    LIMIT 1
) started ON true""",
    ),
    (
        # The noticing's conditions (GR #1822): one row
        # per standing instance — the condition's name
        # in the audit's plain words, the table and row
        # it stands on, the row's natural key, its ground
        # in plain words (stating which form the instance
        # presents: the branch's pictured form, or the
        # audit's proved unseen form), and the moment the
        # ground dates from. The four reconciler
        # conditions read the holder's or the worker's
        # standing whole — finished in the tables, died
        # under the launcher, or open with no sign of
        # life — so an instance stands readable in this
        # view whether or not the corresponding branch's
        # narrower query can see it. The death condition
        # stands in its two forms beside them: the
        # launcher's write (a died row, its exit state in
        # the ground), and the bounded form for the
        # runtime's own seat-spawning, which the house
        # cannot wrap from inside — an open row with no
        # sign of life, noticed by reading, as the card's
        # split states. The order's branch stands beside
        # them (GR #1558): a Job standing open, opened
        # inside a standing order's window, naming work
        # outside its pool — nonconformance as a
        # derivation over the standing state, in the
        # same noticing form. The standing-conditions
        # slice (GR #1945–#1948, GR #1951) adds four
        # branches in the same form: a heavy-cpu queue
        # entry standing started past its class's bound
        # (heavy-job-overrun — the job's age as the
        # system's fact, not a discovery); the composed
        # census standing unrefreshed past its bound
        # behind the domain's movement
        # (census-disagreement — its count form is
        # evaluated by the reconciler's pass, since this
        # view stands before the prepared panels it
        # would count); a seat quiet past the family's
        # bound whose row states no ground — the
        # local-course remainder, which states no wait
        # (quiet-seat-residue, GR #1947's narrowed role:
        # the residue the machinery missed, GR #1950
        # its ground truth); and a seat whose end stands
        # observed in the surface member while its row
        # stands open (unclosed-end — the close the
        # reconciler performs under GR #1951, standing
        # here as the machinery-owed record until the
        # pass closes it). GR #1948's generated-class
        # condition stands retired by GR #1929's
        # landing and is deliberately absent: the
        # automated course carries that class now, and
        # the retirement stands recorded on its card.
        "standing_conditions",
        """CREATE OR REPLACE VIEW standing_conditions AS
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
SELECT 'stranded-resource', 'resource_queue', q.id, q.queue,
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
SELECT 'census-disagreement', 'presentation_state',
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
       || ' — the surface member reads it finished at '
       || so.last_movement_at::text
       || ' — while its row stands open; the close is'
       || ' machinery-owed (GR #1951)',
       so.last_movement_at
FROM workers w
JOIN standing_surface_observations so ON so.worker = w.name
WHERE w.standing = 'open' AND so.state = 'finished'""",
    ),
    (
        # The noticing's other half: the reconciler's
        # corrections as they stand persisted (GR
        # #1822), newest first, each with its ground —
        # the pass's activity as standing state, not a
        # firing count.
        "standing_corrections",
        """CREATE OR REPLACE VIEW standing_corrections AS
SELECT c.id, c.kind, c.table_name AS "table", c.row_id,
       c.ground, c.corrected_at
FROM reconciler_corrections c
ORDER BY c.corrected_at DESC, c.id DESC""",
    ),
    (
        # The status packet's issue window (GR #1845).
        # These rows are not folded into standing_state:
        # a body does not belong on the diagnostic page.
        # The packet reads this view directly.
        "standing_status_issues",
        """CREATE OR REPLACE VIEW standing_status_issues AS
SELECT i.id,
       r.owner AS repo_owner, r.name AS repo_name,
       i.number, i.title, i.state,
       i.opened_at, i.closed_at, i.body
FROM issues i
JOIN repositories r ON r.id = i.repository_id""",
    ),
    (
        "standing_status_pull_requests",
        """CREATE OR REPLACE VIEW standing_status_pull_requests AS
SELECT p.id,
       r.owner AS repo_owner, r.name AS repo_name,
       p.number, p.title, p.state,
       p.opened_at, p.merged_at,
       COALESCE((
           SELECT array_agg(f.path ORDER BY f.path)
           FROM pull_request_files f
           WHERE f.pull_request_id = p.id
       ), '{}'::text[]) AS files
FROM pull_requests p
JOIN repositories r ON r.id = p.repository_id""",
    ),
    (
        "standing_status_documents",
        """CREATE OR REPLACE VIEW standing_status_documents AS
SELECT d.id,
       r.owner AS repo_owner, r.name AS repo_name,
       d.path, d.body, d.sha, d.read_at
FROM repo_documents d
JOIN repositories r ON r.id = d.repository_id""",
    ),
)

#: The one-read composition: the whole standing state
#: as one jsonb document, in one SELECT — the form the
#: Author directed in December, restored. The view
#: always stands exactly one row; its ``panel`` column
#: is the row's own key, the column the prepared
#: state's unique index stands on.
STANDING_STATE_VIEW = """CREATE OR REPLACE VIEW standing_state AS
SELECT 'state'::text AS panel,
    jsonb_build_object(
        'workers', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_current_workers v), '[]'::jsonb),
        'issues', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_issues v), '[]'::jsonb),
        'groupings', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_groupings v), '[]'::jsonb),
        'pull_requests', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_pull_requests v), '[]'::jsonb),
        'triggers', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_triggers v), '[]'::jsonb),
        'flag_stops', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_flag_stops v), '[]'::jsonb),
        'work_records', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.finished_at DESC, v.id DESC)
            FROM standing_work_records v), '[]'::jsonb),
        'resources', jsonb_build_object(
            'queue', COALESCE((
                SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
                FROM standing_resource_entries v), '[]'::jsonb),
            'worktrees', COALESCE((
                SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
                FROM standing_worktree_entries v), '[]'::jsonb)),
        'figures', COALESCE((
            SELECT jsonb_object_agg(v.flag, v.hits)
            FROM standing_figures v), '{}'::jsonb),
        'relations', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_relations v), '[]'::jsonb),
        'conditions', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.condition, v."table", v.row_id)
            FROM standing_conditions v), '[]'::jsonb),
        'corrections', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.corrected_at DESC, v.id DESC)
            FROM standing_corrections v), '[]'::jsonb),
        'relay_entries', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_relay_entries v), '[]'::jsonb),
        'wake_entries', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_wake_entries v), '[]'::jsonb),
        'surface_observations', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.worker)
            FROM standing_surface_observations v), '[]'::jsonb)
    ) AS state"""

# ----------------------------------------------------------------
# The prepared presentation state: materialized views
# over the composition, and the refresh's own record.

_REFRESH_TABLE = """CREATE TABLE IF NOT EXISTS presentation_refreshes (
    generation BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    refreshed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    keys TEXT[] NOT NULL DEFAULT '{}',
    form TEXT NOT NULL DEFAULT ''
)"""

#: The prepared state's panels: the materialized
#: view's name, the view it prepares, and the column
#: its unique index stands on — the index a concurrent
#: refresh requires, on a real column of the view.
PANELS: tuple[tuple[str, str, str], ...] = (
    # The workers panel prepares the current set
    # (GR #1843), not the whole by-id composition:
    # its name stands in the standing form while its
    # source is the current-set view above.
    ("presentation_workers", "standing_current_workers", "id"),
) + tuple(
    (f"presentation_{name.removeprefix('standing_')}", name, key)
    for name, key in (
        ("standing_issues", "id"),
        ("standing_groupings", "id"),
        ("standing_orders", "id"),
        ("standing_pull_requests", "id"),
        ("standing_triggers", "id"),
        ("standing_flag_stops", "id"),
        ("standing_work_records", "id"),
        ("standing_resource_entries", "id"),
        ("standing_worktree_entries", "id"),
        ("standing_figures", "flag"),
        ("standing_relations", "id"),
        ("standing_conditions", 'condition, "table", row_id'),
        ("standing_corrections", "id"),
        ("standing_relay_entries", "id"),
        ("standing_wake_entries", "id"),
        ("standing_surface_observations", "worker"),
    )
) + (("presentation_state", "standing_state", "panel"),)

#: Panel names a surface asks for, in standing order.
PANEL_NAMES: tuple[str, ...] = tuple(
    name.removeprefix("presentation_") for name, _, _ in PANELS
)

#: The one panel whose standing order is not its key:
#: the key stands under the prepared state's unique
#: index, but the panel reads newest finish first —
#: the order its view carries and the composed
#: document's member aggregates in.
_PANEL_ORDERS: dict[str, str] = {
    "work_records": "finished_at DESC, id DESC",
    "corrections": "corrected_at DESC, id DESC",
}


def _matview(name: str, source: str, key: str) -> str:
    return (
        f"CREATE MATERIALIZED VIEW IF NOT EXISTS {name} "
        f"AS SELECT * FROM {source} WITH DATA;\n"
        f"CREATE UNIQUE INDEX IF NOT EXISTS {name}_key "
        f"ON {name} ({key})"
    )


#: Prepared panels whose source view's shape a build
#: has changed since the panel first stood (GR #1821):
#: the workers panel gains the relay flag's columns,
#: appended at its view's end as a standing view's
#: replacement requires, and the composed document
#: gains the relay member. GR #1843 changes two more:
#: the workers panel's source becomes the current-set
#: view, and the issues view gains the holder's desk
#: column at its end, so the issues panel re-states
#: with it. A materialized view stands as first built
#: — it has no OR REPLACE form, and a refresh
#: recomputes its own stored query — so a build that
#: changes a panel view's shape re-states that
#: panel's prepared form in the same act, by name:
#: in the read layer's acts the drop and the create
#: stand together in the panel's own act, so the
#: panel is never absent to a reader while it
#: rebuilds. On a fresh database the drops are
#: no-ops; on a standing one they are the shape
#: change's whole adoption act, and the refresh that
#: follows any write rebuilds the data the drop let
#: go.
_RESTATE_PANELS: tuple[str, ...] = (
    "presentation_workers",
    "presentation_issues",
    "presentation_state",
)


#: The read layer's acts, in standing order: the
#: notification machinery, the panel views, the
#: one-read composition, the refresh's record — each
#: statement its own act — and the prepared state
#: built over the composition, one panel per act, a
#: shape-changed panel's drop standing in its own
#: act beside its rebuild (:data:`_RESTATE_PANELS`).
#: The statements are idempotent re-statements, as
#: the schema's own are — a materialized view stands
#: as first built (it has no OR REPLACE form), its
#: definition the view it prepares, which re-states;
#: a panel a build reshapes is dropped and rebuilt
#: by name, in its act.
#:
#: The acts are the lock shape (GR #1889): the
#: application commits each act before the next
#: begins, so no transaction holds one statement's
#: locks while asking for the next's. The form this
#: replaces — every statement in one transaction,
#: committed once at the end — held an exclusive
#: lock on every relation it touched across the
#: prepared panels' builds, which on a populated
#: corpus are the minutes; the serve's standing
#: refresher, refreshing one panel, holds that
#: panel's source in share while its next panel's
#: refresh waits on a view the application already
#: replaced inside its uncommitted transaction, and
#: the two lock orders crossed — the database chose
#: the application, twice, on the full re-pull's
#: runs against the live database (GR #1889's
#: specimens). In the acts' form a reader waiting on
#: the act in flight holds nothing the act waits on,
#: and the crossing has no second order to form.
READ_ACTS: tuple[tuple[str, ...], ...] = (
    ((_NOTIFY_FUNCTION,),)
    + tuple((_notify_trigger(table),) for table in NOTIFIED_TABLES)
    + ((_REFRESH_TABLE,),)
    + tuple((sql,) for _, sql in _PANEL_VIEWS)
    + ((STANDING_STATE_VIEW,),)
    + tuple(
        (
            (
                f"DROP MATERIALIZED VIEW IF EXISTS {name}",
                _matview(name, source, key),
            )
            if name in _RESTATE_PANELS
            else (_matview(name, source, key),)
        )
        for name, source, key in PANELS
    )
)

#: The read layer's statements, flattened from its
#: acts in standing order — the set a reader counts;
#: the application executes the acts, not this list.
READ_STATEMENTS: tuple[str, ...] = tuple(
    statement for act in READ_ACTS for statement in act
)


def apply_read_layer(db) -> None:
    """Stand the read layer on a Postgres connection
    holding the domain schema: the acts of
    :data:`READ_ACTS`, in order, each committed before
    the next begins (GR #1889) — a failure rolls its
    own act back and leaves the acts before it
    standing, where the one-transaction form this
    replaces rolled the whole standing back; the
    statements are idempotent re-statements, so a
    re-run completes the layer, and the refresh
    record stands only with the completed standing,
    as it did. The prepared state is built WITH DATA
    as it stands, and its first refresh record stands
    with it, so a record underlies every prepared
    state a surface draws. The connection is the
    caller's; this build stands no store of its own
    over it."""
    try:
        for act in READ_ACTS:
            for statement in act:
                db.execute(statement)
            db.commit()
        db.execute(
            "INSERT INTO presentation_refreshes (keys, form)"
            " VALUES (%s, 'build')",
            (["apply"],),
        )
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise


# ----------------------------------------------------------------
# The refresh act.


def refresh_presentation(db, keys=()) -> dict:
    """Refresh the prepared state whole, and record the
    refresh: every materialized view recomputed by the
    database from its own definition — concurrently, so
    a draw never waits on the refresh — the panels
    first and the composed state last, then the
    refresh's record standing in
    ``presentation_refreshes`` with the keys that drove
    it. Returns the record as it stands, with the
    panels this cycle deferred named in its
    ``deferred`` — empty when the refresh completed
    whole.

    The connection must stand in autocommit: a
    concurrent refresh runs outside any transaction,
    as the mechanism requires. A view whose concurrent
    refresh the database refuses (its unique index
    disturbed) falls back to the plain form, and the
    record names the fallback — the prepared state
    still stands current, and the record says how it
    got there. A view that does not stand at this
    moment (undefined-table: the read layer's own
    re-application drops and recreates the panels it
    reshapes, and a cycle in flight across the drop
    meets the gap) defers instead of failing the
    cycle: the remaining panels refresh, the record's
    form names the deferral, and the caller's pending
    keys stand for the retry that recomposes the
    panel when it stands again (GR #1891 — the frozen
    census stood on a cycle this class ended)."""
    keys = sorted({str(key) for key in keys})
    form = "concurrent"
    deferred: list[str] = []
    for name, _, _ in PANELS:
        try:
            db.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {name}")
        except Exception as exc:
            state = getattr(exc, "sqlstate", None)
            if state == "42P01":
                deferred.append(name)
                continue
            if state != "55000":
                raise
            form = "plain"
            try:
                db.execute(f"REFRESH MATERIALIZED VIEW {name}")
            except Exception as exc2:
                if getattr(exc2, "sqlstate", None) != "42P01":
                    raise
                deferred.append(name)
    if deferred:
        form = "deferred"
    row = db.execute(
        "INSERT INTO presentation_refreshes (keys, form)"
        " VALUES (%s, %s)"
        " RETURNING generation, refreshed_at, keys, form",
        (keys, form),
    ).fetchone()
    return {
        "generation": row[0],
        "refreshed_at": row[1],
        "keys": list(row[2]),
        "form": row[3],
        "deferred": deferred,
    }


class PresentationRefresher:
    """The refresh's standing form in the serve's
    neighbourhood: a listener on the notification
    channel, waking on the writes' notices and
    refreshing the prepared state they name.

    The refresher owns its connection and stands it in
    autocommit — listening and concurrent refresh both
    live outside transactions. Notices accumulate as
    keys between cycles: a burst of writes under one
    wake is one refresh, its record naming every table
    the burst touched. The cycle is the caller's to
    drive (the serve's loop, a test, a command): poll
    for notices, then refresh what stands pending.

    The pending keys stand until a refresh completes
    whole (GR #1891): a cycle the database defers —
    a panel not standing at that moment — leaves its
    keys standing for the next cycle's retry, and a
    cycle that fails outright leaves them standing
    too, its error the caller's to survive. Nothing a
    failed or deferred cycle carried is cleared."""

    def __init__(self, db):
        db.autocommit = True
        self.db = db
        self._pending: set[str] = set()

    def listen(self) -> None:
        """Stand the listener on the channel."""
        self.db.execute(f"LISTEN {CHANNEL}")

    def mark(self, *keys: str) -> None:
        """Stand keys pending without a notice: a
        (re)stand of the ear (the serve's loop, on its
        first stand and every recovery) marks its
        stand, so the state recomposes whole — notices
        fired while no ear stood are lost by the
        channel's nature, and the stand's refresh is
        what closes that window. The refresh's record
        carries the mark among its keys, naming why it
        ran."""
        self._pending.update(str(key) for key in keys)

    def poll(self, timeout: float = 0.0) -> list[str]:
        """Collect the notices standing on the channel,
        waiting up to ``timeout`` seconds for the first:
        their keys join the pending set, and the keys
        this call gathered stand returned."""
        gathered = []
        for notice in self.db.notifies(timeout=timeout):
            gathered.append(notice.payload)
            self._pending.add(notice.payload)
        return gathered

    @property
    def pending(self) -> list[str]:
        """The keys standing unrefreshed."""
        return sorted(self._pending)

    def refresh_pending(self) -> dict | None:
        """Refresh the prepared state for the keys
        standing pending, if any stand: the refresh's
        record, or None when no notice has landed since
        the last refresh. The keys clear only when the
        refresh completes whole — a deferred cycle
        keeps them standing for the retry."""
        if not self._pending:
            return None
        record = refresh_presentation(self.db, self._pending)
        if not record["deferred"]:
            self._pending.clear()
        return record


# ----------------------------------------------------------------
# The serve's compositions: reads from this layer alone.


def _dict_rows(db, sql: str, params=()) -> list[dict]:
    from psycopg.rows import dict_row

    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def read_state(db) -> dict:
    """The prepared state whole, in one request: the
    composed document a surface draws, with the refresh
    record standing under it — the generation and
    moment of the refresh that prepared what is drawn,
    and the keys that drove it. One query against the
    materialized layer; the read path computes
    nothing."""
    rows = _dict_rows(
        db,
        """
        SELECT p.state AS state,
               r.generation AS generation,
               r.refreshed_at AS refreshed_at,
               r.keys AS keys, r.form AS form
        FROM presentation_state p
        LEFT JOIN LATERAL (
            SELECT generation, refreshed_at, keys, form
            FROM presentation_refreshes
            ORDER BY generation DESC LIMIT 1
        ) r ON true
        """,
    )
    row = rows[0]
    return {
        "state": row["state"],
        "presentation": {
            "generation": row["generation"],
            "refreshed_at": row["refreshed_at"],
            "keys": list(row["keys"] or []),
            "form": row["form"],
        },
    }


def read_series(db, now: float, window_seconds: float = 600.0) -> dict:
    """The samples series in the page's shape, read from
    the ``samples`` table (GR #1818, the truth pass): the
    sibling read with its own cadence — not a panel of
    the composed state, and no part of ``read_state``'s
    document. The serve writes one sample row at every
    state read (the figures the monitors state: the
    open, parented workers and their desks, at the
    read's moment); this read answers the standing
    window's rows in the journal series' standing shape
    (``t0``, ``t1``, ``pts`` of ``t``/``desks``/
    ``workers``/``users``), striding past the bound so
    the read stays bounded however dense the reads
    stand. An empty window answers its frame: the
    window's span with no points in it."""
    rows = _dict_rows(
        db,
        """
        SELECT extract(epoch from at) AS at, desks, workers, users
        FROM samples
        WHERE at > to_timestamp(%s) AND at <= to_timestamp(%s)
        ORDER BY at, id
        """,
        (now - window_seconds, now),
    )
    pts = [
        {
            "t": float(row["at"]) * 1000.0,
            "desks": int(row["desks"] or 0),
            "workers": int(row["workers"] or 0),
            "users": int(row["users"] or 0),
        }
        for row in rows
    ]
    if len(pts) > _SERIES_MAX_POINTS:
        stride = -(-len(pts) // _SERIES_MAX_POINTS)
        bounded = pts[::stride]
        if bounded[-1] is not pts[-1]:
            bounded.append(pts[-1])
        pts = bounded
    return {
        "t0": pts[0]["t"] if pts else (now - window_seconds) * 1000.0,
        "t1": pts[-1]["t"] if pts else now * 1000.0,
        "pts": pts,
    }


def read_panel(db, panel: str) -> list[dict]:
    """One panel of the prepared state, read alone:
    the panel's rows as they stand prepared, in their
    standing order. A panel the layer does not hold is
    a plain-words refusal, never an empty read."""
    panels = {
        name.removeprefix("presentation_"): (name, key)
        for name, _, key in PANELS
    }
    entry = panels.get(panel)
    if entry is None:
        raise ValueError(
            f"no panel stands named {panel!r} — the panels are "
            + ", ".join(PANEL_NAMES)
        )
    matview, key = entry
    order = _PANEL_ORDERS.get(panel, key)
    return _dict_rows(db, f"SELECT * FROM {matview} ORDER BY {order}")


def read_census(db) -> dict:
    """The census as a query: counts over the domain
    tables, composed in one SELECT of indexed
    aggregates — no maintained count stands anywhere
    in this layer, and no materialized count either:
    none has been measured hot, and the design names
    that exception where measurement names it."""
    rows = _dict_rows(
        db,
        """
        SELECT jsonb_build_object(
            'workers', jsonb_build_object(
                'total', (SELECT count(*) FROM workers),
                'open', (SELECT count(*) FROM workers
                         WHERE standing = 'open'),
                'finished', (SELECT count(*) FROM workers
                             WHERE standing = 'finished'),
                'died', (SELECT count(*) FROM workers
                         WHERE standing = 'died')),
            'issues', jsonb_build_object(
                'total', (SELECT count(*) FROM issues),
                'open', (SELECT count(*) FROM issues
                         WHERE state = 'open'),
                'claimed', (SELECT count(*) FROM issues
                            WHERE claimed_by IS NOT NULL)),
            'pull_requests', jsonb_build_object(
                'total', (SELECT count(*) FROM pull_requests),
                'open', (SELECT count(*) FROM pull_requests
                         WHERE state = 'open'),
                'merged', (SELECT count(*) FROM pull_requests
                           WHERE state = 'merged')),
            'triggers', jsonb_build_object(
                'total', (SELECT count(*) FROM triggers),
                'failed_fires', (SELECT count(*) FROM trigger_fires)),
            'flag_stops', jsonb_build_object(
                'total', (SELECT count(*) FROM flag_stops),
                'open', (SELECT count(*) FROM flag_stops
                         WHERE cleared_at IS NULL)),
            'relay', jsonb_build_object(
                'total', (SELECT count(*) FROM relay_entries),
                'open', (SELECT count(*) FROM relay_entries
                         WHERE answered_at IS NULL),
                'parked', (SELECT count(*) FROM workers
                           WHERE direction_relay_id IS NOT NULL)),
            'figures', COALESCE((
                SELECT jsonb_object_agg(v.flag, v.hits)
                FROM standing_figures v), '{}'::jsonb),
            'resource_queue', COALESCE((
                SELECT jsonb_object_agg(s.state, s.n)
                FROM (SELECT state, count(*) AS n
                      FROM resource_queue GROUP BY state) s),
                '{}'::jsonb),
            'worktree_queue', COALESCE((
                SELECT jsonb_object_agg(s.state, s.n)
                FROM (SELECT state, count(*) AS n
                      FROM worktree_queue GROUP BY state) s),
                '{}'::jsonb),
            'samples', (SELECT count(*) FROM samples),
            'reconciler', jsonb_build_object(
                'corrections',
                    (SELECT count(*) FROM reconciler_corrections),
                'conditions', COALESCE((
                    SELECT jsonb_object_agg(s.condition, s.n)
                    FROM (SELECT condition, count(*) AS n
                          FROM standing_conditions
                          GROUP BY condition) s),
                    '{}'::jsonb))
        ) AS census
        """,
    )
    return rows[0]["census"]


def pr_verdict(db, owner: str, name: str, number: int) -> dict:
    """One pull request's verdict, composed from its
    row in this layer: the per-run facts the write side
    lands on the row's ``checks`` (check name -> state,
    conclusion, updated_at, and the head the run ran
    on — the design's form: checks live on the pull
    request row, there is no checks table), judged
    with the house's green vocabulary.

    The judged set is the standing head's own runs
    (GR #1899): a fact carrying a head is judged only
    where that head is the row's; a fact carrying none
    — every fact landed before the carriage named it —
    judges as the row's, the transitional form, so a
    standing row's verdict survives the carriage's
    landing and tightens as its facts re-land. A row
    naming no head derives ``unknown`` with its ground
    stated: a verdict over checks that cannot be
    attributed to a head is a verdict about nothing
    that stands, and the row never reads green by
    default.

    The verdict's states, in the standing words: a PR
    the layer holds no row for is ``unknown`` — no
    verdict is derived, and it never reads as a silent
    green; a head whose checks stand empty or partly
    unsettled is ``unsettled`` — the wait is the
    verdict; every run settled with a conclusion
    outside the green set is ``red``, naming the
    failing runs; every run settled green is ``green``.
    The row's own facts (its state, its head, the
    worker holding it) ride the answer as they stand,
    and the answer carries the standing output form's
    members beside them — ``status`` (PASS only on
    green), the judged checks' ``table``, and
    ``fields`` — so the watcher's serve form renders
    this composition exactly as the canonical read
    renders its own."""
    rows = _dict_rows(
        db,
        """
        SELECT p.id, p.state, p.head, p.title, p.checks,
               w.name AS worker_name
        FROM pull_requests p
        JOIN repositories r ON r.id = p.repository_id
        LEFT JOIN workers w ON w.id = p.worker_id
        WHERE r.owner = %s AND r.name = %s AND p.number = %s
        """,
        (owner, name, number),
    )
    ref = f"{owner}/{name}#{number}"
    if not rows:
        return {
            "state": "unknown",
            "status": "FAIL",
            "repo": f"{owner}/{name}",
            "number": number,
            "table": [],
            "fields": {"state": "unknown"},
            "lines": [
                f"PR verify: no verdict derived for {ref} — "
                "the read layer holds no row for it."
            ],
        }
    row = rows[0]
    head = str(row["head"] or "")
    checks = row["checks"] or {}
    carried = [
        {
            "name": check_name,
            "state": str(fact.get("state", "")),
            "conclusion": fact.get("conclusion"),
            "updated_at": str(fact.get("updated_at", "")),
            "head_sha": str(fact.get("head_sha") or ""),
        }
        for check_name, fact in sorted(checks.items())
    ]
    if not head:
        return {
            "state": "unknown",
            "status": "FAIL",
            "repo": f"{owner}/{name}",
            "number": number,
            "pr_state": row["state"],
            "merged": row["state"] == "merged",
            "head": row["head"],
            "title": row["title"],
            "worker": row["worker_name"],
            "checks": carried,
            "pending": [],
            "failing": [],
            "table": [],
            "fields": {"state": "unknown"},
            "lines": [
                f"PR verify: no verdict derived for {ref} — "
                "its row names no head, so the checks it "
                "carries cannot be attributed to one."
            ],
        }
    runs = [
        run for run in carried
        if not run["head_sha"] or run["head_sha"] == head
    ]
    pending = [run["name"] for run in runs if run["state"] != "completed"]
    failing = [
        run["name"]
        for run in runs
        if run["state"] == "completed"
        and run["conclusion"] not in GREEN_CONCLUSIONS
    ]
    if not runs:
        verdict = "unsettled"
        line = (
            f"PR verify: {ref} stands unsettled — "
            "no checks stand on its row for its standing head."
        )
    elif pending:
        verdict = "unsettled"
        line = (
            f"PR verify: {ref} stands unsettled — "
            f"waiting on {', '.join(pending)}."
        )
    elif failing:
        verdict = "red"
        line = (
            f"PR verify: {ref} stands red — "
            f"failing: {', '.join(failing)}."
        )
    else:
        verdict = "green"
        line = f"PR verify: {ref} stands green — {len(runs)} runs settled."
    table = ["PR verify: judged checks: name, status, conclusion"]
    for run in runs:
        conclusion = run["conclusion"]
        if conclusion is None:
            conclusion = "none"
        table.append(f"{run['name']}\t{run['state']}\t{conclusion}")
    return {
        "state": verdict,
        "status": "PASS" if verdict == "green" else "FAIL",
        "repo": f"{owner}/{name}",
        "number": number,
        "pr_state": row["state"],
        "merged": row["state"] == "merged",
        "head": row["head"],
        "title": row["title"],
        "worker": row["worker_name"],
        "checks": runs,
        "pending": pending,
        "failing": failing,
        "table": table,
        "fields": {
            "state": verdict,
            "checks": len(runs),
            "pending": len(pending),
            "failing": len(failing),
        },
        "lines": [line],
    }
