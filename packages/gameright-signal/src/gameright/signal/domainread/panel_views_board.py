from __future__ import annotations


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
       (e.disposition IS NULL) AS open,
       CASE
           WHEN e.kind IN ('seat-unrefilled', 'claim-refused')
               THEN 'record'
           WHEN e.kind = 'outside-pr' THEN author.author_surface
           WHEN e.kind = 'worker-stopped'
                AND e.refs ->> 'form' = 'flag-stop'
                THEN author.author_surface
           WHEN e.kind = 'worker-stopped'
                AND e.refs ->> 'form' = 'relay' THEN
               (SELECT tw.desk_name FROM standing_workers tw
                JOIN workers tr ON tr.id = tw.desk_id
                WHERE tw.name = e.refs ->> 'target'
                  AND tr.kind = 'desk'
                ORDER BY tw.id LIMIT 1)
           WHEN e.kind = 'worker-stopped' THEN
               COALESCE(
                   (SELECT ww.desk_name FROM standing_workers ww
                    JOIN workers wr ON wr.id = ww.desk_id
                    WHERE ww.id = e.worker_id AND wr.kind = 'desk'),
                   seatfb.desk_name)
           WHEN e.kind = 'blocker-card'
                AND e.refs ? 'blocked_by_number' THEN
               CASE WHEN (
                   SELECT bow.name FROM assignments ba
                   JOIN workers bow
                     ON bow.id = ba.root_worker_id
                   WHERE ba.repository_id = (
                       SELECT bi.repository_id FROM issues bi
                       JOIN repositories br
                         ON br.id = bi.repository_id
                       WHERE br.owner || '/' || br.name
                             = e.refs ->> 'blocked_by_repo'
                         AND bi.number
                             = (e.refs ->> 'blocked_by_number')::int)
                      OR ba.repository_id IS NULL
                   ORDER BY (ba.repository_id IS NULL), ba.id
                   LIMIT 1)
               IS DISTINCT FROM (
                   SELECT ow.name FROM assignments oa
                   JOIN workers ow ON ow.id = oa.root_worker_id
                   WHERE oa.repository_id = i.repository_id
                      OR oa.repository_id IS NULL
                   ORDER BY (oa.repository_id IS NULL), oa.id
                   LIMIT 1)
               THEN author.author_surface
               ELSE (
                   SELECT ow.name FROM assignments oa
                   JOIN workers ow ON ow.id = oa.root_worker_id
                   WHERE oa.repository_id = i.repository_id
                      OR oa.repository_id IS NULL
                   ORDER BY (oa.repository_id IS NULL), oa.id
                   LIMIT 1)
               END
           WHEN e.kind IN ('blocker-card', 'principal-comment',
                           'grouping-discharged') THEN
               (SELECT ow.name FROM assignments oa
                JOIN workers ow ON ow.id = oa.root_worker_id
                WHERE oa.repository_id = i.repository_id
                   OR oa.repository_id IS NULL
                ORDER BY (oa.repository_id IS NULL), oa.id
                LIMIT 1)
           WHEN e.kind = 'standing-condition'
                AND e.refs ->> 'escalated' IN ('main', 'author')
                THEN author.author_surface
           WHEN e.kind = 'standing-condition'
                AND e.worker_id IS NOT NULL THEN
               COALESCE(
                   (SELECT ww.desk_name FROM standing_workers ww
                    JOIN workers wr ON wr.id = ww.desk_id
                    WHERE ww.id = e.worker_id AND wr.kind = 'desk'),
                   seatfb.desk_name)
           WHEN e.kind = 'standing-condition'
                AND e.pull_request_id IS NOT NULL THEN
               (SELECT ow.name FROM assignments oa
                JOIN workers ow ON ow.id = oa.root_worker_id
                WHERE oa.repository_id = p.repository_id
                   OR oa.repository_id IS NULL
                ORDER BY (oa.repository_id IS NULL), oa.id
                LIMIT 1)
           ELSE NULL
       END AS consumer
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
) seatfb ON true""",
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
)
