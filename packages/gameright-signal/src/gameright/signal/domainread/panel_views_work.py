from __future__ import annotations
from .conditions_sql import _CONDITIONS_VIEW


_PANEL_VIEW_PART_2 = (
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
        # A standing row is read under the clearance's
        # current form (GR #2277): a row stamped under
        # the retired value — an approval stop closed
        # on the owner's word, written as the form —
        # presents no form here, and presents the fact
        # the value carried as the given-word record.
        # The row itself stands as written; the read
        # carries the form.
        "standing_flag_stops",
        """CREATE OR REPLACE VIEW standing_flag_stops AS
SELECT f.id, f.worker_id, w.name AS worker_name,
       f.species, f.act, f.tree, f.stopped_at, f.cleared_at,
       (f.cleared_at IS NULL) AS open,
       CASE
           WHEN f.clearance = 'author-word' THEN NULL
           ELSE f.clearance
       END AS clearance,
       CASE
           WHEN f.clearance = 'author-word' THEN 'given'
           ELSE f.owner_word
       END AS owner_word,
       CASE
           WHEN f.cleared_at IS NULL THEN 'held'
           WHEN resumed.at IS NOT NULL THEN 'released'
           ELSE 'cleared'
       END AS hold_state,
       resumed.at AS resumed_at
FROM flag_stops f
JOIN workers w ON w.id = f.worker_id
LEFT JOIN LATERAL (
    SELECT MIN(so.occurred_at) AS at
    FROM surface_observations so
    WHERE so.worker = w.name
      AND f.cleared_at IS NOT NULL
      AND so.occurred_at > f.cleared_at
) resumed ON true""",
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
        # The private sphere widened to the queue's
        # rows (GR #2942, the Author's ruling 2026-12-30,
        # design statement 75): a marked course's take
        # stands in the queue's machinery — the tree is
        # held, the course runs — and this standing read
        # presents it anonymized: where a private mark
        # stands under the row's worker name (the row's
        # own key to the marks table; a queue row carries
        # no agent id), the presented name is the constant
        # 'private-take' (rows stand distinguished by the
        # presented id, this panel's key) and the path is
        # withheld — any true path can carry the course
        # name in its segments, and the machinery reads
        # the true path from the base table, which stands
        # unchanged: the sphere governs what the chain
        # shows, not the layer's own bookkeeping. The
        # scoping is the name match alone, with its
        # ground: the take and the mark are one dispatch
        # act — the row is born in the act that states
        # the mark, under the marked name itself — so no
        # pre-mark take stands under a course's own
        # worker name for the never-retroactive rule to
        # protect, and a row anonymizes in every state
        # it carries the worker (taken, spent), for as
        # long as the mark stands. A prepped row carries
        # no worker and never anonymizes; an unmarked
        # row presents exactly as it stands.
        "standing_worktree_entries",
        """CREATE OR REPLACE VIEW standing_worktree_entries AS
SELECT q.id,
       CASE WHEN EXISTS (
           SELECT 1 FROM private_marks pm
           WHERE pm.name = q.worker)
           THEN 'private-take' ELSE q.name END AS name,
       CASE WHEN EXISTS (
           SELECT 1 FROM private_marks pm
           WHERE pm.name = q.worker)
           THEN NULL ELSE q.path END AS path,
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
        # yet. The label and issue reference ride the
        # newest started observation, where one stands.
        # The desk rides the newest observation that
        # states one (GR #2825): every movement carries
        # the Monitor's desk statement, and the lineage
        # cure lands in that statement as movements
        # land — a seat whose started observation
        # predates the cure states its desk from its
        # later movements, not from the stale start.
        # This is the member the page's dynamic
        # components read: a seat's status as an
        # observation, not a stamp.
        #
        # The private sphere's exclusion stands in this
        # view's own form (GR #2793): a worker whose
        # name carries a private mark at or before its
        # earliest observation stands nowhere here — the
        # serve's derivation honoring the mark itself,
        # beside the landing points' checks, so a
        # post-mark standing never surfaces in this
        # member (nor in the current set's observed
        # branch, which reads this view's prepared
        # panel) even against a landing that missed its
        # check. The scoping is the mark's
        # never-retroactive rule in the view's own
        # terms: a worker whose earliest observation
        # predates its mark is pre-mark history, and
        # stands exactly as it stands.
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
       desk.desk AS desk,
       started.issue_ref AS issue_ref
FROM (
    SELECT worker, MAX(occurred_at) AS last_movement_at,
           MIN(occurred_at) AS first_movement_at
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
    SELECT label, issue_ref
    FROM surface_observations
    WHERE worker = w.worker AND kind = 'started'
    ORDER BY occurred_at DESC, id DESC
    LIMIT 1
) started ON true
LEFT JOIN LATERAL (
    SELECT desk
    FROM surface_observations
    WHERE worker = w.worker AND desk <> ''
    ORDER BY occurred_at DESC, id DESC
    LIMIT 1
) desk ON true
WHERE NOT EXISTS (
    SELECT 1 FROM private_marks pm
    WHERE pm.name = w.worker
      AND pm.marked_at <= w.first_movement_at)""",
    ),
    (
        # The current set (GR #1843), joined to the
        # Monitor's observation (GR #2177): the
        # standing workers the composed current state
        # carries — every standing but the finished —
        # with seat existence derived from the
        # observation, in the Q2 settlement's form
        # (GR #1724: observation primary, the reported
        # path the named fallback). The view stands
        # here, after the standing observation it
        # joins, as a view's references require.
        #
        # The reported branch is GR #1843's set whole:
        # a row the reported path wrote (a dispatch's
        # start emission, an assignment, a launcher
        # write), enriched where an observation of the
        # same name stands — the observation's state,
        # its current act and the act's moment ride
        # the row's end, and the row's `observed` mark
        # states the observation stands. The reported
        # row is never the gate: it enriches where it
        # stands (its label's lineage, its parent, its
        # issue anchor stand on the row itself), and
        # a seat it never named stands beside it.
        #
        # The observed branch is one row per observed
        # worker the reported branch does not carry:
        # existence from the observation alone, marked
        # observed, standing open, its current act the
        # observation's, its item the started row's
        # issue reference where one stands, its desk
        # joined where the observation's stated desk
        # names a standing desk row (canonicalized
        # through the standing vocabulary, as the
        # reported path's join reads it) — and the
        # reported record's idiom (the row's id, its
        # parent and level, its quiet ground, its
        # relay, its exit state) standing null, because
        # the observation states none of it and the row
        # claims none. The join key is the worker name,
        # the form the conditions view already states
        # for its unclosed-end branch: an observation
        # and an emission row of the same name are one
        # worker.
        #
        # The set carries no root population (GR
        # #2825): a worker whose desk no record assigns
        # — the reported row the resolution leaves
        # deskless, the observed name whose stated desk
        # names no standing desk row — does not stand
        # here at all. It stands in the conditions
        # picture under worker-desk-unresolved, as the
        # derivation defect it is, until a record
        # assigns it: desk-less is not a category a
        # worker can stand in, and this set is the
        # document's workers.
        # A name the two paths key differently (the
        # desks' slug emissions against the feed's
        # agent ids) stands as both — the record never
        # states they are one seat, and the view does
        # not guess.
        #
        # A finished observation dissolves out of the
        # set on the finish's own key, as a finished
        # row does (GR #1843); a name whose reported
        # row finished while its observation stands
        # unfinished surfaces on the observed branch —
        # observation is primary for existence, and the
        # row's finish is the reported path's claim.
        # standing_workers stands whole beneath this
        # view as the by-id composition the joins read
        # (the holder's desk, a merged PR's worker, the
        # relay's desk membership): those derivations
        # name finished rows for standing facts, and
        # are not the current set.
        #
        # The row's liveness stamp (GR #2239) rides
        # the reported branch from the row itself;
        # the observed branch states it null — its
        # workers stand without a row, and where a
        # row stands the reported branch carries the
        # name. Since the Monitor's sink stands a row
        # up at a worker's first landed movement, the
        # observed branch's remaining population is
        # the movements landed before the stamp stood
        # and the names the two paths key differently.
        #
        # The worker's standing door rides the
        # reported branch at the view's end (GR
        # #2011): the door stated on its open
        # lifecycle, as the writer carries it on the
        # row — a statement, never a derivation, and
        # the observed branch states NULL for it,
        # because the observation supply carries no
        # door: a worker carrying no door stands
        # ungrouped, the absence stated, not papered
        # over, in the design of record's form.
        #
        # The observation member stands on the
        # prepared observations panel (GR #2551, the
        # workers leg): both branches join
        # presentation_surface_observations, never
        # the observations view, so the Monitor's
        # derivation — the lateral probes per
        # observed worker over the observations
        # table — stands paid once, in its own
        # panel, in the cycle that prepared it, and
        # this view reads the prepared rows, as the
        # composed state reads the panels. The
        # panel's generation is the cycle's own: an
        # observations key scopes both panels into
        # a cycle, and the observations panel
        # stands first in it (the panels' order in
        # panels.py), so the rows this view reads
        # in a refresh are the rows that cycle
        # prepared.
        #
        # The observed branch's desk join takes the
        # desks set's form (GR #2929): the desk test
        # stands computed once per query as the
        # desks set and the branch joins it, as
        # standing_workers' resolution does — the
        # per-row form re-evaluated the test over
        # the workers table for every observed row.
        "standing_current_workers",
        """CREATE OR REPLACE VIEW standing_current_workers AS
WITH desks AS MATERIALIZED (
    SELECT d.id, d.name
    FROM workers d
    WHERE d.kind = 'desk'
       OR EXISTS (SELECT 1 FROM assignments a
                  WHERE a.root_worker_id = d.id)
       OR EXISTS (SELECT 1 FROM workers c
                  WHERE c.parent_id = d.id)
)
SELECT w.id, w.name, w.kind, w.standing, w.current_item,
       w.parent_id, w.level, w.desk_id, w.desk_name,
       w.direction_relay_id, w.direction_requested,
       w.exit_state, w.stale, w.stale_since,
       w.last_movement, w.quiet_kind, w.quiet_object,
       (so.worker IS NOT NULL) AS observed,
       so.state AS surface_state,
       so.current_act AS current_act,
       so.current_act_at AS current_act_at,
       w.alive, w.last_seen, w.door
FROM standing_workers w
LEFT JOIN presentation_surface_observations so
  ON so.worker = w.name
WHERE w.standing <> 'finished'
  AND w.desk_id IS NOT NULL
UNION ALL
SELECT NULL, so.worker, '', 'open',
       NULLIF(so.issue_ref, ''), NULL, NULL,
       d.id, d.name,
       NULL, false, NULL, false, NULL,
       so.last_movement_at, NULL, NULL,
       true, so.state, so.current_act, so.current_act_at,
       NULL, NULL, NULL
FROM presentation_surface_observations so
JOIN desks d
  ON d.name = CASE so.desk
     WHEN 'DepthDriver HQ' THEN 'DepthDriver'
     WHEN 'WDB hub' THEN 'WhatDwellsBelow'
     WHEN 'WhatDwellsBelow hub' THEN 'WhatDwellsBelow'
     WHEN 'Orchestrator' THEN 'Main Chat'
     ELSE so.desk END
WHERE so.state <> 'finished'
  AND NOT EXISTS (
      SELECT 1 FROM standing_workers w
      WHERE w.name = so.worker
        AND w.standing <> 'finished')""",
    ),
    (
        # The doors/jobs axis (GR #2011): one row per
        # door standing in the record, in the desk's
        # band it stands in — who is at the door (the
        # current set's workers, by the door stated on
        # their open lifecycle), the parked among them
        # (standing on the relay, the record's parked
        # form), the open engagements at it (the open
        # Jobs' references, from the Jobs' own rows,
        # where the door also stands), and the seat
        # cap where an assignment names the door for
        # that desk's root. The view derives from the
        # standing record alone: no door stands here
        # that no lifecycle stated, and a door no
        # standing worker states stands nowhere —
        # there is no derived door, in the design of
        # record's form. Grouping is per desk, as the
        # board's banding is: two desks may carry a
        # door of the same name, and each band is its
        # own row.
        #
        # The axis stands on the prepared workers
        # panel (GR #2617): its standing-at read
        # takes the current set from the panel, not
        # the live view, so the current set's
        # derivation stands paid once, in the
        # workers panel's own refresh, and this
        # view reads the prepared rows — the panel's
        # generation is the cycle's own, the workers
        # panel standing before the doors panel in
        # the panels' order, as the current set's
        # generation is for the workers panel.
        "standing_doors",
        """CREATE OR REPLACE VIEW standing_doors AS
WITH standing_at AS (
    SELECT w.id AS worker_id, w.desk_id, w.desk_name,
           w.door, w.name AS worker_name,
           (w.direction_relay_id IS NOT NULL) AS parked
    FROM presentation_workers w
    WHERE w.door IS NOT NULL AND w.door <> ''
),
open_jobs AS (
    SELECT s.desk_name, s.door,
           r.owner || '/' || r.name || '#' ||
               COALESCE(i.number, p.number) AS ref
    FROM work_records j
    JOIN standing_at s ON s.worker_id = j.worker_id
    LEFT JOIN issues i ON i.id = j.issue_id
    LEFT JOIN pull_requests p ON p.id = j.pull_request_id
    JOIN repositories r
      ON r.id = COALESCE(i.repository_id, p.repository_id)
    WHERE j.finished_at IS NULL
)
SELECT s.door, s.desk_name,
       array_agg(DISTINCT s.worker_name) AS workers,
       COALESCE(array_agg(DISTINCT s.worker_name)
           FILTER (WHERE s.parked), '{}'::text[]) AS parked,
       COALESCE((
           SELECT array_agg(j.ref ORDER BY j.ref)
           FROM open_jobs j
           WHERE j.desk_name = s.desk_name
             AND j.door = s.door), '{}'::text[]) AS jobs,
       (SELECT max(a.seat_cap) FROM assignments a
        WHERE a.root_worker_id = s.desk_id
          AND a.door = s.door) AS seat_cap
FROM standing_at s
GROUP BY s.door, s.desk_name, s.desk_id""",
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
        # A twelfth branch (GR #2134): a wake entry
        # undisposed past its hour stands as
        # wake-undisposed, its ground naming its kind,
        # subject, and age. A further branch
        # (GR #2182): a seat silent past the hour
        # against an open course stands as
        # open-course-silence, in its two legs — the
        # stall (a start observed, no finish, the last
        # act aged) and the never-stood (a row claimed,
        # the feed stating no act for it, its ground
        # naming a divergence, not a death) — keyed on
        # the observed feed joined to the course, where
        # the set's other worker conditions key on the
        # reported row. A further branch
        # (GR #2326): a desk_queue take standing past
        # the hour with no finish stands as
        # stranded-take — the course's claim in the
        # queue's own table, in the silence family's
        # terms (a take standing past its bound, not a
        # session ended; no store the layer reads
        # states one), pictured under its own kind
        # beside stranded-worktree and
        # stranded-resource: the take path derives no
        # worker row for the pass to fire on, and a
        # take is not a seat stop to escalate — its
        # consumer is the desk by reading, its cure
        # the desk's own acts, the finish or the hold.
        # The retired record classes
        # (GR #2184 — seat-unrefilled, claim-refused)
        # stand outside the branch: their rows are
        # records, complete as written, and do not age
        # into a consumer's picture. The responses the kinds
        # carry (GR #2046, stated per kind in the
        # noticing's design record): the pass fires
        # heavy-job-overrun, census-disagreement,
        # quiet-seat-residue, stale-course, and
        # open-course-silence; the
        # pass corrects unclosed-end and the finished
        # forms of the four reconciler conditions;
        # the rest stand pictured only, each with a
        # named consumer — died-unexpectedly (the
        # desk's revival rule; a death by a write path
        # already fires its own wake there), the four
        # conditions' died and aged forms (pictured
        # under the death), order-nonconformance (a
        # judgement, taken by a reader), and
        # wake-undisposed (the wakes' own consumers;
        # firing it would write a wake about a wake).
        # The adoption's branch stands beside them as
        # the thirteenth (GR #2048): the schema's
        # standing record carrying a fingerprint the
        # deployed code does not carry
        # (schema-unadopted — a schema amendment landed
        # but unadopted; pictured, not fired, its
        # consumer the desk by reading and its cure
        # the adoption act itself).
        "standing_conditions",
        _CONDITIONS_VIEW,
    ),
    (
        # The verification standings (GR #1579): one
        # row per issue carrying a verification
        # entry, its standing derived from the newest
        # entry and its outcome — never stored, read
        # at the asking, as every derivation in this
        # layer stands. in-verification: the newest
        # entry carries no outcome yet; verified: it
        # passed, full — the issue's closure in this
        # derivation; partially-verified: it passed,
        # partial — the landed part verified, the
        # issue standing on the remainder the row
        # carries; returned: it failed, the issue
        # back with the work. The issues table's own
        # state is the platform's mirror and is not
        # restated here: this view is the layer's
        # word on where a landed issue stands.
        "standing_issue_verifications",
        """CREATE OR REPLACE VIEW standing_issue_verifications AS
SELECT i.id AS issue_id, i.repository_id, i.number,
       v.id AS entry_id, v.pull_request_id,
       v.partial, v.remainder, v.entered_at,
       v.outcome, v.outcome_at, v.outcome_by,
       CASE
           WHEN v.outcome IS NULL THEN 'in-verification'
           WHEN v.outcome = 'failed' THEN 'returned'
           WHEN v.partial THEN 'partially-verified'
           ELSE 'verified'
       END AS standing
FROM issues i
JOIN LATERAL (
    SELECT * FROM issue_verifications e
    WHERE e.issue_id = i.id
    ORDER BY e.entered_at DESC, e.id DESC
    LIMIT 1
) v ON true""",
    ),
)
