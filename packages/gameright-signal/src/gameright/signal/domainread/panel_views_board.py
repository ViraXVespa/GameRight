from __future__ import annotations


_PANEL_VIEW_PART_1 = (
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
)
