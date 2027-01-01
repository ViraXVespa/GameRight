from __future__ import annotations


import importlib
import pkgutil
from .wake_route_declare import WakeRoute


#: The wake view's routing CASE, composed by
#: discovery (GR #2207's ledger, entry 12;
#: built by GR #2468): every `wake_route_*`
#: module in this package declares its
#: branches (its module-level ROUTES, each a
#: wake_route_declare.WakeRoute: its place in
#: the CASE's standing order and its WHEN…THEN
#: text whole); the composition reads them in
#: declared order and composes the CASE at
#: view-build. The hand-kept CASE this replaces
#: was re-keyed by every routing landing — GR
#: #2184's re-derivation built it and GR
#: #2201's escalation branch re-keyed it hours
#: later — against the file every board view
#: neighbours. A routing landing now declares
#: its branch in its own module and touches
#: nothing here; a duplicate or missing place
#: refuses the import loudly, never silently
#: in the view.
def _discover_routes() -> tuple[WakeRoute, ...]:
    package = importlib.import_module(__package__)
    found = []
    for info in pkgutil.iter_modules(package.__path__):
        if not info.name.startswith("wake_route_"):
            continue
        if info.name == "wake_route_declare":
            continue
        module = importlib.import_module(
            f".{info.name}", __package__)
        found.extend(module.ROUTES)
    return _compose_routes(tuple(found))


def _compose_routes(
        routes: tuple[WakeRoute, ...]) -> tuple[WakeRoute, ...]:
    """The declarations, judged as they compose: a
    place taken twice or skipped, or a branch whose
    text does not open with its WHEN, refuses the
    import loudly — a misdeclared branch fails at
    the composition, never silently in the view."""
    orders = [route.order for route in routes]
    if sorted(orders) != list(range(1, len(routes) + 1)):
        raise ValueError(
            "the wake routes do not stand in an "
            f"unbroken standing order: {sorted(orders)}")
    for route in routes:
        if not route.sql.startswith("WHEN "):
            raise ValueError(
                f"wake route {route.order} does not "
                "open with its WHEN")
    return tuple(sorted(routes, key=lambda r: r.order))


def _compose_case(routes: tuple[WakeRoute, ...]) -> str:
    """The CASE the declarations compose: each
    branch's text re-indented under the CASE's
    column, the standing ELSE NULL closing it —
    the composed text is the hand-kept CASE's,
    byte for byte."""
    branches = []
    for route in routes:
        branches.append("\n".join(
            "           " + line
            for line in route.sql.split("\n")))
    return (
        "       CASE\n"
        + "\n".join(branches)
        + "\n           ELSE NULL\n"
        + "       END AS consumer")


_WAKE_CASE = _compose_case(_discover_routes())


#: The history window's tail (GR #2420, slice 4):
#: the standing views behind the issues and
#: pull-request panels carry open rows whole and
#: terminal rows — closed issues, closed or merged
#: pull requests — only within this tail of their
#: terminal stamp. The Board's Recently-closed
#: view reaches terminal items whose last work
#: movement stands within the hour; the tail
#: stands a day past that reach, so a row outlives
#: every view that can draw it and every
#: wake-driven reader that acts on its close. The
#: store stands untouched — the window bounds the
#: read, never the record.
_HISTORY_TAIL = "24 hours"


_WAKE_VIEW_HEAD = """CREATE OR REPLACE VIEW standing_wake_entries AS
WITH standing_workers AS MATERIALIZED
    (SELECT * FROM standing_workers)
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
       (e.disposition IS NULL) AS open,
"""


_WAKE_VIEW_TAIL = """
FROM wake_entries e
LEFT JOIN issues i ON i.id = e.issue_id
LEFT JOIN repositories ir ON ir.id = i.repository_id
LEFT JOIN pull_requests p ON p.id = e.pull_request_id
LEFT JOIN repositories pr ON pr.id = p.repository_id
LEFT JOIN workers w ON w.id = e.worker_id
LEFT JOIN LATERAL (
    SELECT owner AS author_surface
    FROM repositories
    GROUP BY owner
    ORDER BY count(*) DESC, owner
    LIMIT 1
) author ON true
LEFT JOIN LATERAL (
    SELECT CASE
        WHEN w.name ~ '^main-[0-9]+-'
            THEN author.author_surface
        ELSE (
            SELECT ow.name FROM issues fi
            JOIN repositories fr ON fr.id = fi.repository_id
            JOIN assignments fa
              ON fa.repository_id = fi.repository_id
            JOIN workers ow ON ow.id = fa.root_worker_id
            WHERE fr.owner = author.author_surface
              AND fr.name = COALESCE(
                  CASE
                      WHEN w.name ~ '^dd-[0-9]+-' THEN 'DepthDriver'
                      WHEN w.name ~ '^gr-[0-9]+-' THEN 'GameRight'
                      WHEN w.name ~ '^wdb-[0-9]+-'
                          THEN 'WhatDwellsBelow'
                  END,
                  (regexp_match(COALESCE(e.refs ->> 'tree', ''),
                      'worktrees/([^/]+)/[0-9]+-'))[1])
              AND fi.number = COALESCE(
                  (regexp_match(COALESCE(w.name, ''),
                      '^(?:dd|gr|wdb)-([0-9]+)-'))[1]::int,
                  (regexp_match(COALESCE(e.refs ->> 'tree', ''),
                      'worktrees/[^/]+/([0-9]+)-'))[1]::int)
            ORDER BY fa.id LIMIT 1)
    END AS desk_name
) seatfb ON true"""

_PANEL_VIEW_PART_1 = (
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
        #
        # The consumer each row states (GR #2184, the
        # routing re-derived from the ledger on
        # GR #2165): the surface was main's by
        # construction, every class inheriting the
        # orchestrator as its consumer; the derivation
        # now keys each row to the desk whose act it
        # is — the owning desk of the subject it
        # names, in the BoardRouter's standing
        # derivation (the assignments relation for a
        # card's or a pull request's repository, the
        # workers composition for a worker), stated
        # here from the base tables, as
        # standing_relations stands later in the
        # views' order than this view. The Author's
        # surface keeps the exception forms (GR
        # #2256): their consumer is the repository
        # owner, the person the rows are for, not a
        # cloud seat's name. Each act is named on
        # GR #2184's face: the genuinely outside
        # opening, the flag stop, and the blocked-by
        # whose blocking card stands under another
        # desk (a cross-desk collision) — and, by
        # GR #2201, the standing condition whose refs
        # carry its escalation, a board red that stood
        # uncleared past its bound past the owning
        # desk. A row written before this correction
        # still carries the token `main`; the view
        # reads that token as the same consumer. The
        # retired classes state `record`: complete as
        # written, awaiting no act. The composition
        # never names a worker its own consumer: where
        # a worker row's parentage chain reaches no
        # desk root (its row stands parentless, the
        # composition's root the worker itself, of no
        # desk kind), the composition derives no desk,
        # and the seat's repo/issue derivation stands
        # as the fallback (GR #2267): the seat's name
        # in the house seat form — the repository
        # shorthand and the card's number — joined
        # through the mirrored issue to its
        # repository, and the assignments relation to
        # the owning desk, the same derivation the
        # card classes read; a `main-` seat to the
        # Author's surface; and, where the name stands
        # outside the seat form, the refs' tree in
        # the worktree path form, its repository
        # segment and leading number joined the same
        # way. A row no form reads states NULL —
        # unrouted in the picture, as it stands.
        #
        # The CASE's branches stand as per-kind
        # declarations (the wake_route_* modules,
        # GR #2468) composed at view-build into
        # _WAKE_CASE between this view's head and
        # tail; the derivation above is the
        # branches' own record, and a routing
        # change lands as a branch in its kind's
        # module, never as an edit here.
        #
        # The branches' desk probes stand on a
        # once-derived pass (GR #3004): three
        # branches read a worker's resolved desk
        # out of standing_workers per row, and the
        # head's materialized pass under that name
        # — its body reads the standing view, and
        # every probe binds the pass — derives the
        # worker set once per read of this view.
        # The unshadowed form re-derived the whole
        # worker derivation inside every probe, and
        # priced the panel out of the read standard
        # (statement 72) on probe multiplicity.
        "standing_wake_entries",
        _WAKE_VIEW_HEAD + _WAKE_CASE + _WAKE_VIEW_TAIL,
    ),
    (
        # The holder's desk stands on the issue's own
        # member beside its name (GR #1843): read off
        # the by-id composition, so a claimed item
        # whose holder has finished — and so stands
        # outside the current set the document carries
        # — still states the desk it was claimed under.
        # The history window stands on this view
        # (GR #2420, slice 4): a row that is not
        # closed stands whole; a closed row stands
        # within the tail of its terminal stamp —
        # its closed_at, with the row's own
        # updated_at standing behind a close the
        # record stamped only there — and a closed
        # row carrying no stamp at all stands,
        # unplaceable in the tail rather than cut
        # by it.
        "standing_issues",
        f"""CREATE OR REPLACE VIEW standing_issues AS
SELECT i.id, i.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       i.number, i.title, i.state, i.blocked_by, i.milestone,
       i.claimed_by, h.name AS claimed_by_name, i.claimed_at,
       c.is_claimed, c.can_claim,
       COALESCE((
           SELECT array_agg(l.label ORDER BY l.label)
           FROM issue_labels l WHERE l.issue_id = i.id
       ), '{{}}'::text[]) AS labels,
       hw.desk_name AS claimed_by_desk_name
FROM issues i
JOIN repositories r ON r.id = i.repository_id
LEFT JOIN workers h ON h.id = i.claimed_by
LEFT JOIN standing_workers hw ON hw.id = i.claimed_by
JOIN issue_claim c ON c.issue_id = i.id
WHERE i.state <> 'closed'
   OR COALESCE(i.closed_at, i.updated_at)
      > now() - INTERVAL '{_HISTORY_TAIL}'
   OR (i.closed_at IS NULL AND i.updated_at IS NULL)""",
    ),
    (
        # The pull requests' standing, under the
        # same history window (GR #2420, slice 4):
        # an open row stands whole; a closed or
        # merged row stands within the tail of its
        # terminal stamp — its merged_at, with the
        # row's own updated_at standing behind a
        # close the record stamped only there (a
        # closed-unmerged row carries no merged_at)
        # — and a terminal row carrying no stamp at
        # all stands, unplaceable in the tail rather
        # than cut by it.
        #
        # The verdict standing (GR #3021): the row's
        # composed verdict stands on the view as data
        # — `verdict`, the composition's state in its
        # standing words (green / red / unsettled /
        # unknown), and `verdict_settled`, the verdict
        # standing settled (green or red) — so a wiring
        # watch can name the settling itself, which
        # until this build it could not: the verdict
        # stood only as a composition a read performed
        # (`domainread.pr_verdict`), never as a field,
        # and the one registered interest in a pull
        # request's settling (GR #3035's) watched the
        # row's `state` standing (merged) instead. The
        # derivation judges the row's checks as
        # pr_verdict judges them, in the conditions
        # family's standing SQL form: the facts the
        # standing head names (a fact naming no head
        # judges as the row's, the transitional form);
        # a completed fact displaced by a same-name
        # fact that started after its completion drops
        # before judging (GR #2923); per name, across
        # suites, a settled failure dominates — the
        # failing and unsettled suites judged, the
        # settled-green set aside — and where no suite
        # fails the newest cluster across suites rules
        # (the cluster rule, GR #2593, over the
        # record's standing slots: the fold already
        # resolved each suite's recency, one run per
        # (name, suite)); the kept set reads unsettled
        # while any kept run stands uncompleted, red
        # where a kept run stands completed outside
        # the green vocabulary (success, skipped,
        # neutral), else green; a row naming no head
        # derives unknown, as the composition does.
        # The parity specimen stands in the read
        # layer's tests: this derivation against
        # pr_verdict's own state over the shapes where
        # the two could disagree. Nothing is stored:
        # the columns derive at read from the row's
        # own record, beside the checks they judge.
        "standing_pull_requests",
        f"""CREATE OR REPLACE VIEW standing_pull_requests AS
SELECT p.id, p.repository_id,
       r.owner AS repo_owner, r.name AS repo_name,
       p.number, p.title, p.state, p.head,
       p.worker_id, w.name AS worker_name,
       p.checks,
       v.verdict,
       (v.verdict IN ('green', 'red')) AS verdict_settled
FROM pull_requests p
JOIN repositories r ON r.id = p.repository_id
LEFT JOIN workers w ON w.id = p.worker_id
CROSS JOIN LATERAL (
    WITH facts AS (
        SELECT n.key AS check_name, e.key AS suite_key,
               e.value ->> 'state' AS run_state,
               e.value ->> 'conclusion' AS conclusion,
               NULLIF(e.value ->> 'started_at', '')
                   ::timestamptz AS started_at,
               NULLIF(e.value ->> 'updated_at', '')
                   ::timestamptz AS updated_at
        FROM jsonb_each(COALESCE(p.checks, '{{}}'::jsonb)) AS n
        CROSS JOIN LATERAL jsonb_each(
            CASE WHEN jsonb_typeof(n.value) = 'object'
                      AND n.value ? 'state'
                 THEN jsonb_build_object('', n.value)
                 WHEN jsonb_typeof(n.value) = 'object'
                 THEN n.value
                 ELSE '{{}}'::jsonb END) AS e
        WHERE COALESCE(e.value ->> 'head_sha', '')
              IN ('', COALESCE(p.head, ''))
    ),
    live AS (
        SELECT f.*
        FROM facts f
        WHERE NOT (
            f.run_state = 'completed'
            AND f.updated_at IS NOT NULL
            AND EXISTS (
                SELECT 1 FROM facts g
                WHERE g.check_name = f.check_name
                  AND g.suite_key <> f.suite_key
                  AND g.started_at IS NOT NULL
                  AND g.started_at > f.updated_at
            )
        )
    ),
    names AS (
        SELECT check_name,
               bool_or(run_state = 'completed'
                       AND COALESCE(conclusion, '')
                           NOT IN ('success', 'skipped',
                                   'neutral')) AS has_failing,
               max(started_at) AS latest_started
        FROM live
        GROUP BY check_name
    ),
    kept AS (
        SELECT l.*
        FROM live l
        JOIN names nm ON nm.check_name = l.check_name
        WHERE CASE
                  WHEN nm.has_failing THEN
                      (l.run_state = 'completed'
                       AND COALESCE(l.conclusion, '')
                           NOT IN ('success', 'skipped',
                                   'neutral'))
                      OR l.run_state <> 'completed'
                  ELSE l.started_at
                       IS NOT DISTINCT FROM nm.latest_started
              END
    )
    SELECT CASE
               WHEN COALESCE(p.head, '') = '' THEN 'unknown'
               WHEN NOT EXISTS (SELECT 1 FROM kept)
                   THEN 'unsettled'
               WHEN EXISTS (SELECT 1 FROM kept
                            WHERE run_state <> 'completed')
                   THEN 'unsettled'
               WHEN EXISTS (SELECT 1 FROM kept
                            WHERE COALESCE(conclusion, '')
                                  NOT IN ('success',
                                          'skipped',
                                          'neutral'))
                   THEN 'red'
               ELSE 'green'
           END AS verdict
) v
WHERE p.state NOT IN ('closed', 'merged')
   OR COALESCE(p.merged_at, p.updated_at)
      > now() - INTERVAL '{_HISTORY_TAIL}'
   OR (p.merged_at IS NULL AND p.updated_at IS NULL)""",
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
        # The chain record's standing form (GR #2575):
        # the composition stands authored in chains /
        # chain_legs / chain_joints — no upstream
        # record carries a chain's order, so unlike
        # the two views above this one derives no
        # composition, only state: each leg's state
        # from the records the leg itself produces
        # (its refs read against issues and
        # pull_requests — terminal when the issue
        # stands closed or the PR stands merged or
        # closed; an open ref claimed reads the leg
        # in course; a ref the layer does not carry
        # stands unresolved in the read, named, never
        # silently landed), and the chain's state
        # from its legs in stated order — clear when
        # every leg stands landed, its current leg
        # the first not landed. One row per chain
        # carrying the whole chain as its document:
        # the read a surface takes the chain up whole
        # by. No state stands on the authored tables;
        # this view is the state's only home.
        "standing_chains",
        """CREATE OR REPLACE VIEW standing_chains AS
WITH leg_refs AS (
    SELECT l.id AS leg_id,
           ref.value AS ref,
           CASE ref.value ->> 'kind'
               WHEN 'issue' THEN (
                   SELECT i.state FROM issues i
                   JOIN repositories r
                     ON r.id = i.repository_id
                   WHERE r.owner || '/' || r.name
                         = ref.value ->> 'repo'
                     AND i.number
                         = (ref.value ->> 'number')::int)
               WHEN 'pull_request' THEN (
                   SELECT p.state FROM pull_requests p
                   JOIN repositories r
                     ON r.id = p.repository_id
                   WHERE r.owner || '/' || r.name
                         = ref.value ->> 'repo'
                     AND p.number
                         = (ref.value ->> 'number')::int)
           END AS standing,
           CASE ref.value ->> 'kind'
               WHEN 'issue' THEN (
                   SELECT i.claimed_by IS NOT NULL
                   FROM issues i
                   JOIN repositories r
                     ON r.id = i.repository_id
                   WHERE r.owner || '/' || r.name
                         = ref.value ->> 'repo'
                     AND i.number
                         = (ref.value ->> 'number')::int)
               WHEN 'pull_request' THEN (
                   SELECT p.worker_id IS NOT NULL
                   FROM pull_requests p
                   JOIN repositories r
                     ON r.id = p.repository_id
                   WHERE r.owner || '/' || r.name
                         = ref.value ->> 'repo'
                     AND p.number
                         = (ref.value ->> 'number')::int)
               ELSE FALSE
           END AS claimed
    FROM chain_legs l
    CROSS JOIN LATERAL
        jsonb_array_elements(l.refs) AS ref(value)
),
leg_states AS (
    SELECT l.id, l.chain_id, l.position, l.name,
           l.subject, l.refs,
           count(fr.standing) AS resolved,
           count(fr.ref) AS total,
           count(*) FILTER (
               WHERE (fr.ref ->> 'kind' = 'issue'
                      AND fr.standing = 'closed')
                  OR (fr.ref ->> 'kind' = 'pull_request'
                      AND fr.standing IN ('merged', 'closed'))
           ) AS terminal,
           count(*) FILTER (
               WHERE fr.claimed AND NOT (
                   (fr.ref ->> 'kind' = 'issue'
                    AND fr.standing = 'closed')
                   OR (fr.ref ->> 'kind' = 'pull_request'
                       AND fr.standing IN ('merged', 'closed')))
           ) AS claimed_open,
           COALESCE(jsonb_agg(jsonb_build_object(
               'kind', fr.ref ->> 'kind',
               'repo', fr.ref ->> 'repo',
               'number', (fr.ref ->> 'number')::int,
               'standing',
                   COALESCE(fr.standing, 'unresolved'),
               'terminal', COALESCE(
                   (fr.ref ->> 'kind' = 'issue'
                    AND fr.standing = 'closed')
                   OR (fr.ref ->> 'kind' = 'pull_request'
                       AND fr.standing IN ('merged', 'closed')),
                   FALSE)
           ) ORDER BY fr.ref ->> 'kind',
                      (fr.ref ->> 'number')::int)
           FILTER (WHERE fr.ref IS NOT NULL), '[]'::jsonb)
               AS ref_standings
    FROM chain_legs l
    LEFT JOIN leg_refs fr ON fr.leg_id = l.id
    GROUP BY l.id, l.chain_id, l.position, l.name,
             l.subject, l.refs
),
legs AS (
    SELECT s.*,
           CASE
               WHEN s.total > 0 AND s.terminal = s.total
                   THEN 'landed'
               WHEN s.terminal > 0 OR s.claimed_open > 0
                   THEN 'in-course'
               ELSE 'unstarted'
           END AS state
    FROM leg_states s
)
SELECT c.id, c.name, c.desk, c.done_condition,
       c.source_ref, c.authored_at,
       (count(g.id))::integer AS legs_total,
       (count(g.id) FILTER (WHERE g.state = 'landed'))::integer
           AS legs_landed,
       CASE
           WHEN count(g.id) > 0
                AND count(g.id) FILTER (
                    WHERE g.state = 'landed') = count(g.id)
               THEN 'clear'
           WHEN count(g.id) FILTER (
                    WHERE g.state IN ('landed', 'in-course')) > 0
               THEN 'in-course'
           ELSE 'unstarted'
       END AS state,
       (SELECT jsonb_build_object(
            'position', cur.position, 'name', cur.name)
        FROM legs cur
        WHERE cur.chain_id = c.id AND cur.state <> 'landed'
        ORDER BY cur.position LIMIT 1) AS current_leg,
       COALESCE((
           SELECT jsonb_agg(jsonb_build_object(
               'position', g.position,
               'name', g.name,
               'subject', g.subject,
               'state', g.state,
               'refs', g.ref_standings)
               ORDER BY g.position)
           FROM legs g WHERE g.chain_id = c.id
       ), '[]'::jsonb) AS legs,
       COALESCE((
           SELECT jsonb_agg(jsonb_build_object(
               'from_position', j.from_position,
               'to_position', j.to_position,
               'kind', j.kind,
               'carries', j.carries)
               ORDER BY j.from_position, j.to_position, j.id)
           FROM chain_joints j WHERE j.chain_id = c.id
       ), '[]'::jsonb) AS joints
FROM chains c
LEFT JOIN legs g ON g.chain_id = c.id
GROUP BY c.id, c.name, c.desk, c.done_condition,
         c.source_ref, c.authored_at""",
    ),
)
