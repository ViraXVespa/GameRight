"""The domain schema (GR #1764): the settled SQL design's
tables, standing in the database's own form.

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper, locked by her word:
"Okay. I think this all makes sense now. Let's lock it in
and see how it lands."). What the journal built — one
generic events table as the record, everything readable
derived from it by a hand-maintained projection — is a
database simulated inside a database. This module is the
other shape, as DDL:

- **Current state is the record**, held in typed domain
  tables — one table per kind of thing, with real columns,
  foreign keys, and CHECKs. A lifecycle is columns and
  timestamps on the row, not a sequence of event names to
  replay.
- **History is the database's own product**: a history
  twin per mutable table (same shape plus the closing of
  its ``sys_period``), written by a BEFORE UPDATE OR
  DELETE trigger in the change's own transaction. "What
  happened, in order" is ``ORDER BY lower(sys_period)``;
  "state as of T" is ``sys_period @> T`` across live and
  history. No replay exists anywhere in this schema.
- **Rules are constraints.** A claim is one holder slot
  on the issue row (``claimed_by`` / ``claimed_at``, a
  pair that stands or falls together); a finished queue
  entry carries both its timestamps; a failed one carries
  its error — each enforced by the database on every
  write path at once, not by a check each writer must
  remember to perform.
- **Derivations are read, never stored.** ``is_claimed``
  and ``can_claim`` stand as expressions in the
  ``issue_claim`` view — computed at read, never a second
  truth standing beside the row they describe.

What stands here is the schema and its proofs only: no
writer, reader, or consumer (the series' later builds —
the write side is GR #1765, claiming and assignment
GR #1766, the read layer GR #1767). The schema stands up
on the flagship's terms — PostgreSQL's native forms
throughout; nothing in it is shaped down for the
afterthought backends, whose inheritance is the draft's
fourth open question and stays open, as do the other
three (the raw intake, history retention — the twins
here carry no retention act — and logical decoding's
adoption condition).

The questioned three: ``deliveries``, ``components``,
and ``evaluations`` entered the draft by inheritance
from the typed store's self-administration, and the
Author marked them questioned (2026-12-22: "I have no
idea what any of these three are or why they exist.").
Of the three, only ``deliveries`` is constructed here —
the design's one settled mechanism names it: the outbox,
the only event-shaped table, rows written in the same
transaction as the work they announce. ``components``
and ``evaluations`` are NOT built: no settled mechanism
in this build names them, and they stand questioned on
GR #1764's face for the recreation to strike or keep.
Building them anyway would settle by construction what
the Author left open.

Parentage is the Author's corrected two-column form: a
relative key (``parent_id``) and a derived level int on
the row — the level derived from the parent's level by
the row's own trigger at insert and at re-parenting. No
recursive walk for the ordinary questions, no maintained
root column, no path type: the key says whose, the level
says how deep. The pair stands on the two tables whose
rows nest: ``workers`` from this build, and ``issues``
— the sub-issue relation is the issue table's nesting,
and its pair was completed by the write side's build
(GR #1765), whose relation events (``sub_issues``) land
on it: the schema as first built gave issue parentage
no home, and a relation the ingress carries cannot land
on a column that does not stand. The completion is the
pattern's own form, stated here so the schema stands in
one module whole. There is no desks table and no claims
table: a desk is the workers table's root row, and the
facts that are really assignment facts (a bound
repository, a seat cap) live in ``assignments``, the
table whose distinct function is dictating the issue
assignment relation and its limits — and which also
names the desks and Orchestrators who are parties to
that relation.

The relay amendment (GR #1821) joins the schema in the
schema's own forms: ``relay_entries``, one row per
exchange between a worker that cannot continue and the
desk it asks — the message, the answer written to the
same row, the answerer, the two moments, the answer
triple standing or falling together as the claim pair
does — and the worker row's ``direction_relay_id``, the
flag the asking worker carries for exactly as long as
its wait stands, null at rest, its parked state derived
at read in the claims idiom (the read layer names the
state ``direction_requested``, the Author's provisional
name settled there). The flag's foreign key is joined
after both tables stand, as the worktree queue's job
reference is: the two tables name each other. A column
joining a table that already stands in a live database
is carried by idempotent ensures in the statements'
standing order below — ``CREATE TABLE IF NOT EXISTS``
cannot add it — so applying the schema to a standing
database and to a fresh one lands the same shape.

The wake amendment (GR #1855) joins in the same
forms: ``wake_entries``, one row per event of the
classes the orchestrator's job turns on, written by
the occasioning write in its own transaction — the
relay entries' append shape, a disposition pair
standing or falling together as the claim pair does.
The wake itself is no row: it is the NOTIFY the
occasioning write fires on the wake channel, and the
row is the record the wake ends in.

The shadow amendment (GR #1187, slice S1 under
GR #1925) joins in the same forms:
``assignment_shadow``, one row per shadow computation
of the assignment record — the would-be seating a
named draw behaviour computed under a savepoint it
rolled back, or the leg it stood on, the pair
standing or falling together as the claim pair does —
and the grading the row's second half carries when
it lands, its triple standing or falling together
likewise. The row is written once and graded once,
so the twin stands beside it: the grading is an
update, and the computation as first written is the
twin's record.

The surface-observation amendment (GR #1957) joins
in the same forms: ``surface_observations``, one row
per movement the Surface Monitor derives from a
surface's own session records — a worker's lifecycle
and current act, provenance observed, keyed by the
Monitor's own source key so the same movement derived
twice lands once. The rows are written once and never
rewritten, so no twin stands beside them; the read
layer derives each worker's standing observation
(newest movement, current act, lifecycle state) from
the rows as they stand.

The standing-conditions amendment (GR #1945–#1948,
GR #1951) joins in the same forms: the wake table's
kind set gains ``standing-condition`` — the
reconciler's firing for a condition that stands in
the read layer's conditions view past its bound —
and its object rule learns the one kind that names
no single row: a census disagreement's object is the
composition itself, carried in the row's subject and
refs, so a standing-condition row may stand with no
object reference where every other kind carries
exactly one. The widening lands on a standing
database by the constraint amendment below, which
replaces the two checks in their widened, named
form; on a fresh database the spec states them.
"""

from __future__ import annotations

import re

#: The closed figure-flags set for ``sanitized_texts``:
#: a value that rides a row as one of a closed set is a
#: flags column on that row, not a table of its own (the
#: Author's correction, GR #1760: "Figure hits should
#: live in sanitized text. You created an entire table
#: for a single flags enum."). The set's first member is
#: the facepalm, named as the journal's own event kind
#: names it; the set grows only by amendment, recorded
#: where the amendment lands.
FIGURE_FLAGS: tuple[str, ...] = ("facepalm",)

_IDENTITY = "BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY"
_PERIOD = "tstzrange NOT NULL DEFAULT tstzrange(clock_timestamp(), NULL, '[)')"

#: One table's spec: its name, its columns as
#: (name, declaration) pairs in standing order, its
#: table-level constraints (live table only — a history
#: twin carries no key, unique, or foreign-key constraint
#: of the live table's, so a past version can never block
#: or be blocked by the present), and whether a history
#: twin stands beside it. A twin is its live table's
#: columns with the identity, key, and reference clauses
#: struck, plus nothing: its ``sys_period`` is the live
#: row's own period, closed by the closing trigger.
TableSpec = dict

TABLES: tuple[TableSpec, ...] = (
    {
        "name": "repositories",
        "columns": (
            ("id", _IDENTITY),
            ("owner", "TEXT NOT NULL"),
            ("name", "TEXT NOT NULL"),
        ),
        "constraints": ("UNIQUE (owner, name)",),
        "twin": False,
    },
    {
        "name": "workers",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL"),
            ("kind", "TEXT NOT NULL DEFAULT ''"),
            ("standing", "TEXT NOT NULL DEFAULT 'open'"),
            ("current_item", "TEXT"),
            # The exit state a died row carries (GR
            # #1822's launcher): how the process the
            # house called ended, stated on the row the
            # death write closes — the pair below stands
            # it exactly on the died rows, nowhere else.
            ("exit_state", "TEXT"),
            ("parent_id", "BIGINT REFERENCES workers(id)"),
            ("level", "INTEGER NOT NULL DEFAULT 0"),
            # The relay flag (GR #1821): the entry the
            # worker stands parked on, null at rest. Its
            # reference joins after both tables stand
            # (the two name each other), in the worktree
            # queue's job-reference form below.
            ("direction_relay_id", "BIGINT"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (standing IN ('open', 'finished', 'died'))",
            "CHECK ((standing = 'died') = (exit_state IS NOT NULL))",
            "CHECK (parent_id IS NULL OR parent_id <> id)",
        ),
        "twin": True,
    },
    {
        # The relay (GR #1821): one row per exchange —
        # a worker that hits something it cannot
        # understand to continue asks its desk here, and
        # the answer is a write to the same row, never a
        # second row: the NOTIFY the waiter hangs on is
        # that row's answer write. The answer triple
        # (the answer, its answerer, its moment) stands
        # or falls together, as the claim pair does. No
        # twin: an exchange is a record that closes, in
        # the flag stops' form — its history is its own
        # row's two moments.
        "name": "relay_entries",
        "columns": (
            ("id", _IDENTITY),
            ("from_worker_id", "BIGINT NOT NULL REFERENCES workers(id)"),
            ("target_worker_id", "BIGINT NOT NULL REFERENCES workers(id)"),
            ("message", "TEXT NOT NULL"),
            ("answer", "TEXT"),
            ("answered_by", "BIGINT REFERENCES workers(id)"),
            ("asked_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("answered_at", "TIMESTAMPTZ"),
        ),
        "constraints": (
            "CHECK ((answer IS NULL) = (answered_at IS NULL))",
            "CHECK ((answered_by IS NULL) = (answered_at IS NULL))",
            "CHECK (answered_at IS NULL OR answered_at >= asked_at)",
        ),
        "twin": False,
    },
    {
        "name": "issues",
        "columns": (
            ("id", _IDENTITY),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("number", "INTEGER NOT NULL"),
            ("title", "TEXT NOT NULL DEFAULT ''"),
            ("state", "TEXT NOT NULL DEFAULT 'open'"),
            ("blocked_by", "BIGINT REFERENCES issues(id)"),
            ("parent_id", "BIGINT REFERENCES issues(id)"),
            ("level", "INTEGER NOT NULL DEFAULT 0"),
            ("milestone", "TEXT NOT NULL DEFAULT ''"),
            ("claimed_by", "BIGINT REFERENCES workers(id)"),
            ("claimed_at", "TIMESTAMPTZ"),
            # The status window's moments (GR #1845). A row
            # written before a delivery carried them stands
            # with both null, and a db read that needs the
            # moment fails named rather than guessing it.
            ("opened_at", "TIMESTAMPTZ"),
            ("closed_at", "TIMESTAMPTZ"),
            ("body", "TEXT NOT NULL DEFAULT ''"),
            # The record's own updated_at, as the
            # platform states it (GR #1802): the
            # watermark a catch-up reads is the newest
            # of these the landed corpus stands at, so
            # the corpus rows carry the fact — written
            # by the write side's upserts, monotonically,
            # from the records themselves.
            ("updated_at", "TIMESTAMPTZ"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "UNIQUE (repository_id, number)",
            "CHECK (blocked_by IS NULL OR blocked_by <> id)",
            "CHECK (parent_id IS NULL OR parent_id <> id)",
            # The claim pair stands or falls together: a
            # holder with no taken-at, or a taken-at with
            # no holder, is not a claim state the row can
            # stand in.
            "CHECK ((claimed_by IS NULL) = (claimed_at IS NULL))",
        ),
        "twin": True,
    },
    {
        "name": "issue_labels",
        "columns": (
            ("issue_id", "BIGINT NOT NULL REFERENCES issues(id) ON DELETE CASCADE"),
            ("label", "TEXT NOT NULL"),
        ),
        "constraints": ("PRIMARY KEY (issue_id, label)",),
        "twin": False,
    },
    {
        "name": "pull_requests",
        "columns": (
            ("id", _IDENTITY),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("number", "INTEGER NOT NULL"),
            ("title", "TEXT NOT NULL DEFAULT ''"),
            ("state", "TEXT NOT NULL DEFAULT 'open'"),
            ("head", "TEXT NOT NULL DEFAULT ''"),
            ("worker_id", "BIGINT REFERENCES workers(id)"),
            ("checks", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("opened_at", "TIMESTAMPTZ"),
            ("merged_at", "TIMESTAMPTZ"),
            # The record's own updated_at, as the
            # platform states it (GR #1802) — the
            # issues table's twin fact; the catch-up's
            # watermark reads the issues table's
            # maximum, and this column keeps the pull
            # request rows' record whole beside it.
            ("updated_at", "TIMESTAMPTZ"),
            ("sys_period", _PERIOD),
        ),
        "constraints": ("UNIQUE (repository_id, number)",),
        "twin": True,
    },
    {
        # A pull request's changed paths, as a delivery
        # stated them (GR #1845). The status door axis
        # reads them from the prepared view; a delivery
        # that carries no file list writes none, and the
        # view then answers an empty list.
        "name": "pull_request_files",
        "columns": (
            ("pull_request_id", "BIGINT NOT NULL REFERENCES pull_requests(id) ON DELETE CASCADE"),
            ("path", "TEXT NOT NULL"),
        ),
        "constraints": ("PRIMARY KEY (pull_request_id, path)",),
        "twin": False,
    },
    {
        # A repo's design documents as the domain holds
        # them (GR #1845): the roadmap text and the door
        # map, keyed by repository and path. The status
        # packet's db read draws the roadmap derivation
        # and the door counts from the view over this
        # table. A path is the repo-relative path
        # (design/roadmap.yaml, design/routes.yaml,
        # design/code-map.md).
        "name": "repo_documents",
        "columns": (
            ("id", _IDENTITY),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("path", "TEXT NOT NULL"),
            ("body", "TEXT NOT NULL"),
            ("sha", "TEXT NOT NULL DEFAULT ''"),
            ("read_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": ("UNIQUE (repository_id, path)",),
        "twin": False,
    },
    {
        # The assignment relation and its limits: which
        # root's workers may take which issues, under what
        # caps — and the naming of the desks and
        # Orchestrators who are parties to it (the
        # Author's answer to the parentage dilemma,
        # GR #1760). A NULL repository_id is the unbound
        # entry: the relation stated without a repository
        # scope. can_claim derives through this table.
        "name": "assignments",
        "columns": (
            ("id", _IDENTITY),
            ("root_worker_id", "BIGINT NOT NULL REFERENCES workers(id)"),
            ("name", "TEXT NOT NULL"),
            ("repository_id", "BIGINT REFERENCES repositories(id)"),
            ("door", "TEXT"),
            ("seat_cap", "INTEGER"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (seat_cap IS NULL OR seat_cap > 0)",
        ),
        "twin": True,
    },
    {
        "name": "resource_queue",
        "columns": (
            ("id", _IDENTITY),
            ("queue", "TEXT NOT NULL"),
            ("kind", "TEXT NOT NULL DEFAULT ''"),
            ("state", "TEXT NOT NULL DEFAULT 'queued'"),
            ("worker_id", "BIGINT REFERENCES workers(id)"),
            ("issue_id", "BIGINT REFERENCES issues(id)"),
            ("queued_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("started_at", "TIMESTAMPTZ"),
            ("finished_at", "TIMESTAMPTZ"),
            ("error", "TEXT"),
        ),
        "constraints": (
            "CHECK (queue IN ('gpu', 'heavy-cpu'))",
            "CHECK (state IN ('queued', 'started', 'finished', 'failed', 'refused'))",
            "CHECK (state <> 'finished' OR (started_at IS NOT NULL AND finished_at IS NOT NULL))",
            "CHECK (state <> 'started' OR started_at IS NOT NULL)",
            "CHECK (state <> 'failed' OR error IS NOT NULL)",
        ),
        "twin": False,
    },
    {
        # An entry stands in this queue only once its
        # preparation is done — preparation is the price
        # of entering a queue, here as table shape. The
        # job_id reference joins work_records after both
        # tables stand (the two name each other: a Job
        # carries the worktree it was sent to, the entry
        # carries the Job that took it).
        "name": "worktree_queue",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL"),
            ("path", "TEXT NOT NULL"),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("preparation", "TEXT NOT NULL DEFAULT ''"),
            ("state", "TEXT NOT NULL DEFAULT 'prepped'"),
            ("job_id", "BIGINT"),
            ("prepped_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("taken_at", "TIMESTAMPTZ"),
        ),
        "constraints": (
            "CHECK (state IN ('prepped', 'taken', 'spent'))",
            "CHECK (state = 'prepped' OR taken_at IS NOT NULL)",
        ),
        "twin": False,
    },
    {
        # The Job's record: one row per engagement,
        # append-shaped — a finished engagement is never
        # edited, only closed (finished_at and outcome
        # stamped together, as the claim pair stands).
        "name": "work_records",
        "columns": (
            ("id", _IDENTITY),
            ("worker_id", "BIGINT NOT NULL REFERENCES workers(id)"),
            ("issue_id", "BIGINT REFERENCES issues(id)"),
            ("pull_request_id", "BIGINT REFERENCES pull_requests(id)"),
            ("desk", "TEXT NOT NULL DEFAULT ''"),
            ("door", "TEXT NOT NULL DEFAULT ''"),
            ("started_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("finished_at", "TIMESTAMPTZ"),
            ("outcome", "TEXT"),
            ("proof", "TEXT"),
            ("resource_queue_id", "BIGINT REFERENCES resource_queue(id)"),
            ("worktree_queue_id", "BIGINT REFERENCES worktree_queue(id)"),
        ),
        "constraints": (
            # The item worked is an issue or a pull
            # request — exactly one.
            "CHECK (num_nonnulls(issue_id, pull_request_id) = 1)",
            "CHECK ((finished_at IS NULL) = (outcome IS NULL))",
        ),
        "twin": False,
    },
    {
        "name": "triggers",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL UNIQUE"),
            ("config", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("last_success_at", "TIMESTAMPTZ"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # Failures are rows; success is a timestamp on
        # the trigger's row (the receipts rule as table
        # shape). There is no row for a firing that
        # succeeded, and no row without its error.
        "name": "trigger_fires",
        "columns": (
            ("id", _IDENTITY),
            ("trigger_id", "BIGINT NOT NULL REFERENCES triggers(id)"),
            ("fired_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("error", "TEXT NOT NULL"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # The reconciler's corrections, persisted as
        # standing state (GR #1822's noticing): one row
        # per correction, written by the reconciler's
        # pass in the same transaction as the correction
        # itself — a correction that stands unrecorded
        # cannot happen. Append-shaped like work_records:
        # a correction is never edited, only read, and
        # the read layer carries the rows as they stand.
        "name": "reconciler_corrections",
        "columns": (
            ("id", _IDENTITY),
            ("kind", "TEXT NOT NULL"),
            ("table_name", "TEXT NOT NULL"),
            ("row_id", "BIGINT NOT NULL"),
            ("ground", "TEXT NOT NULL DEFAULT ''"),
            ("corrected_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        "name": "flag_stops",
        "columns": (
            ("id", _IDENTITY),
            ("worker_id", "BIGINT NOT NULL REFERENCES workers(id)"),
            ("species", "TEXT NOT NULL"),
            ("act", "TEXT NOT NULL DEFAULT ''"),
            ("tree", "TEXT NOT NULL DEFAULT ''"),
            ("stopped_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("cleared_at", "TIMESTAMPTZ"),
        ),
        "constraints": (
            "CHECK (cleared_at IS NULL OR cleared_at >= stopped_at)",
        ),
        "twin": False,
    },
    {
        "name": "samples",
        "columns": (
            ("id", _IDENTITY),
            ("at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("viewers", "INTEGER"),
            ("desks", "INTEGER"),
            ("workers", "INTEGER"),
            ("users", "INTEGER"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # The livestream condensation's output in its
        # own table, read by the page in place of the
        # source rows (GR #1730's direction). The figures
        # live here as a flags value on the row — the
        # closed set above, enforced by the CHECK — and
        # the figures accounting is a count over the rows
        # carrying a value. There is no figure table.
        "name": "sanitized_texts",
        "columns": (
            ("id", _IDENTITY),
            ("source_ref", "TEXT NOT NULL"),
            ("body", "TEXT NOT NULL"),
            ("flags", "TEXT[] NOT NULL DEFAULT '{}'"),
            ("created_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (flags <@ ARRAY["
            + ", ".join(f"'{flag}'" for flag in FIGURE_FLAGS)
            + "]::text[])",
        ),
        "twin": False,
    },
    {
        # The outbox — the one event-shaped table, and a
        # queue, not a record: rows written in the same
        # transaction as the work they announce, relayed,
        # marked delivered, deletable. Built because the
        # design's settled mechanism names it; it stands
        # questioned with its two siblings on the card's
        # face, as the module head records.
        "name": "deliveries",
        "columns": (
            ("id", _IDENTITY),
            ("desk", "TEXT NOT NULL"),
            ("kind", "TEXT NOT NULL"),
            ("summary", "TEXT NOT NULL DEFAULT ''"),
            ("refs", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("created_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("delivered_at", "TIMESTAMPTZ"),
        ),
        "constraints": (),
        "twin": False,
    },
    {
        # The orchestrator's wake surface (GR #1855):
        # one row per event of the classes main's job
        # turns on, written by the occasioning write in
        # its own transaction — the rows are the record
        # each wake ends in, and the wake itself is the
        # NOTIFY the write fires on the wake channel
        # (domainwake). Append-shaped in the relay
        # entries' form, no twin: a row closes on itself,
        # by its disposition — acted, or no-act with its
        # reason — the disposition triple standing or
        # falling together as the claim pair does, and a
        # no-act without its reason refused here. The
        # row names its subject by the foreign key its
        # class carries, exactly one: a card event its
        # issue, an outside opening its pull request, a
        # stop its worker (a relay stop its entry
        # beside the worker), an unrefilled seat the
        # worker whose finish freed it, a grouping's
        # discharge its umbrella issue (GR #1890).
        "name": "wake_entries",
        "columns": (
            ("id", _IDENTITY),
            ("kind", "TEXT NOT NULL"),
            ("subject", "TEXT NOT NULL DEFAULT ''"),
            ("issue_id", "BIGINT REFERENCES issues(id)"),
            ("pull_request_id", "BIGINT REFERENCES pull_requests(id)"),
            ("worker_id", "BIGINT REFERENCES workers(id)"),
            ("relay_id", "BIGINT REFERENCES relay_entries(id)"),
            ("refs", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("entered_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("disposition", "TEXT"),
            ("disposition_reason", "TEXT NOT NULL DEFAULT ''"),
            ("disposed_at", "TIMESTAMPTZ"),
        ),
        "constraints": (
            "CONSTRAINT wake_entries_kind_check"
            " CHECK (kind IN ('blocker-card', 'outside-pr',"
            " 'worker-stopped', 'seat-unrefilled',"
            " 'grouping-discharged', 'standing-condition'))",
            "CONSTRAINT wake_entries_object_check"
            " CHECK (num_nonnulls(issue_id, pull_request_id,"
            " worker_id) = 1 OR (kind = 'standing-condition'"
            " AND num_nonnulls(issue_id, pull_request_id,"
            " worker_id) <= 1))",
            "CHECK (disposition IS NULL OR"
            " disposition IN ('acted', 'no-act'))",
            "CHECK ((disposition IS NULL) = (disposed_at IS NULL))",
            "CHECK (disposition <> 'no-act'"
            " OR length(disposition_reason) > 0)",
        ),
        "twin": False,
    },
    {
        # The assignment record's shadow half (GR
        # #1187, slice S1): one row per shadow
        # computation — a named draw behaviour's
        # would-be seating, computed by the refill
        # consumer at a finish it answers, under a
        # savepoint it always rolled back, so no claim,
        # worktree, Job, or delivery of the computation
        # stands anywhere; the row is the computation's
        # only standing write. The pick and the leg
        # stand or fall together, as the claim pair
        # does: a seating's account in the pick, or the
        # leg in the assignment act's own vocabulary
        # with the member it names. The grading is the
        # row's second half, landed against the next
        # seating that stands for the desk: its class,
        # its words, and its moment, the triple
        # standing or falling together likewise. The
        # grading updates the row, so the twin stands
        # beside it, as it stands beside every row the
        # layer rewrites.
        "name": "assignment_shadow",
        "columns": (
            ("id", _IDENTITY),
            ("experiment", "TEXT NOT NULL"),
            ("desk", "TEXT NOT NULL DEFAULT ''"),
            ("freed_worker_id", "BIGINT REFERENCES workers(id)"),
            ("seat_worker_id", "BIGINT REFERENCES workers(id)"),
            ("grouping_issue_id", "BIGINT REFERENCES issues(id)"),
            ("member_issue_id", "BIGINT REFERENCES issues(id)"),
            ("pick", "JSONB"),
            ("leg", "TEXT"),
            ("computed_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("grade", "TEXT"),
            ("grade_detail", "TEXT NOT NULL DEFAULT ''"),
            ("graded_at", "TIMESTAMPTZ"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (num_nonnulls(pick, leg) = 1)",
            "CHECK ((grade IS NULL) = (graded_at IS NULL))",
        ),
        "twin": True,
    },
    {
        # The Surface Monitor's derived movements
        # (GR #1957): one row per movement, keyed by
        # the Monitor's own source key — the same
        # movement derived by two polls, or by the
        # Monitor and the runtime adapter's observed
        # path, lands once, as the journal's dedupe
        # landed it once. The worker is the Monitor's
        # key (the session the spawn record joined),
        # not a workers-table row: observation precedes
        # any seating record, and the read layer joins
        # the two by name where a surface draws them
        # together. Written once, never rewritten.
        "name": "surface_observations",
        "columns": (
            ("id", _IDENTITY),
            ("worker", "TEXT NOT NULL"),
            ("kind", "TEXT NOT NULL"),
            ("summary", "TEXT NOT NULL DEFAULT ''"),
            ("label", "TEXT NOT NULL DEFAULT ''"),
            ("desk", "TEXT NOT NULL DEFAULT ''"),
            ("issue_ref", "TEXT NOT NULL DEFAULT ''"),
            ("occurred_at", "TIMESTAMPTZ NOT NULL"),
            ("source_key", "TEXT NOT NULL UNIQUE"),
            ("observed_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (kind IN ('started', 'finished',"
            " 'activity', 'screen'))",
        ),
        "twin": False,
    },
)

#: Every live table's name, in standing order.
TABLE_NAMES: tuple[str, ...] = tuple(spec["name"] for spec in TABLES)

#: The twinned tables' names, and their twins'.
TWINNED: tuple[str, ...] = tuple(
    spec["name"] for spec in TABLES if spec["twin"]
)
HISTORY_TABLES: tuple[str, ...] = tuple(
    f"{name}_history" for name in TWINNED
)

_REFERENCE = re.compile(r"\s+REFERENCES\s+[a-z_]+\([a-z_]+\)(\s+ON\s+DELETE\s+CASCADE)?")


def _twin_decl(decl: str) -> str:
    """A live column's declaration as its twin carries
    it: the identity and key clauses struck, the
    reference struck (a past version answers to no
    present row), the type, nullability, default, and
    column checks standing."""
    out = decl.replace("GENERATED BY DEFAULT AS IDENTITY ", "")
    out = out.replace(" PRIMARY KEY", "")
    out = _REFERENCE.sub("", out)
    out = out.replace(" UNIQUE", "")
    return out


def _create_table(spec: TableSpec) -> str:
    parts = [f"{name} {decl}" for name, decl in spec["columns"]]
    parts.extend(spec["constraints"])
    body = ",\n    ".join(parts)
    return (
        f"CREATE TABLE IF NOT EXISTS {spec['name']} (\n    {body}\n)"
    )


def _create_twin(spec: TableSpec) -> str:
    parts = [
        f"{name} {_twin_decl(decl)}" for name, decl in spec["columns"]
    ]
    body = ",\n    ".join(parts)
    return (
        f"CREATE TABLE IF NOT EXISTS {spec['name']}_history (\n"
        f"    {body}\n)"
    )


def _closing_function(spec: TableSpec) -> str:
    """The twin's closing trigger function for one
    table: on UPDATE or DELETE, the old version closes
    into the twin — its period's upper bound stamped
    with the change's own moment — in the change's own
    transaction; on UPDATE the new version's period
    opens at the same moment, so live and history tile
    the row's life with no gap and no overlap. The
    period's clock is ``clock_timestamp()``, never
    ``now()``: ``now()`` is the transaction's timestamp,
    and two versions of a row closed inside one
    transaction would collapse into a single empty
    range — each change carries its own moment, so the
    wall clock is the honest one here."""
    name = spec["name"]
    cols = [col for col, _ in spec["columns"]]
    select = ", ".join(
        "tstzrange(lower(OLD.sys_period), clock_timestamp(), '[)')"
        if col == "sys_period"
        else f"OLD.{col}"
        for col in cols
    )
    return f"""CREATE OR REPLACE FUNCTION domainschema_close_{name}()
RETURNS trigger AS $$
BEGIN
    INSERT INTO {name}_history ({", ".join(cols)})
    SELECT {select};
    IF TG_OP = 'UPDATE' THEN
        NEW.sys_period := tstzrange(clock_timestamp(), NULL, '[)');
        RETURN NEW;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql"""


def _closing_trigger(spec: TableSpec) -> str:
    name = spec["name"]
    return (
        f"DROP TRIGGER IF EXISTS {name}_history_close ON {name};\n"
        f"CREATE TRIGGER {name}_history_close "
        f"BEFORE UPDATE OR DELETE ON {name} "
        f"FOR EACH ROW EXECUTE FUNCTION domainschema_close_{name}()"
    )


#: The parentage derivation: the level is the parent's
#: level plus one, derived by the row's own trigger at
#: insert and whenever the parent changes — the derived
#: half of the Author's two-column form. A root stands
#: at 0. The foreign key itself refuses a parent that
#: does not stand; the trigger's read can therefore
#: trust the row it finds.
_PARENTAGE_FUNCTION = """CREATE OR REPLACE FUNCTION domainschema_workers_level()
RETURNS trigger AS $$
BEGIN
    IF NEW.parent_id IS NULL THEN
        NEW.level := 0;
    ELSE
        SELECT level + 1 INTO NEW.level
        FROM workers WHERE id = NEW.parent_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql"""

_PARENTAGE_TRIGGER = (
    "DROP TRIGGER IF EXISTS workers_parentage ON workers;\n"
    "CREATE TRIGGER workers_parentage "
    "BEFORE INSERT OR UPDATE OF parent_id ON workers "
    "FOR EACH ROW EXECUTE FUNCTION domainschema_workers_level()"
)

#: The same derivation on the issue table (completed by
#: GR #1765, in the workers pair's own form): a
#: sub-issue's level is its parent issue's level plus
#: one, derived at insert and at re-parenting, so the
#: nesting the ``sub_issues`` relation events carry
#: lands as the pattern states it — the key says whose,
#: the level says how deep.
_ISSUES_PARENTAGE_FUNCTION = """CREATE OR REPLACE FUNCTION domainschema_issues_level()
RETURNS trigger AS $$
BEGIN
    IF NEW.parent_id IS NULL THEN
        NEW.level := 0;
    ELSE
        SELECT level + 1 INTO NEW.level
        FROM issues WHERE id = NEW.parent_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql"""

_ISSUES_PARENTAGE_TRIGGER = (
    "DROP TRIGGER IF EXISTS issues_parentage ON issues;\n"
    "CREATE TRIGGER issues_parentage "
    "BEFORE INSERT OR UPDATE OF parent_id ON issues "
    "FOR EACH ROW EXECUTE FUNCTION domainschema_issues_level()"
)

#: The worktree queue's job reference, joined after both
#: tables stand: work_records names the worktree it was
#: sent to, the entry names the Job that took it, and
#: neither table can be created whole first.
_WORKTREE_JOB_FK = """DO $$
BEGIN
    ALTER TABLE worktree_queue
        ADD CONSTRAINT worktree_queue_job_fk
        FOREIGN KEY (job_id) REFERENCES work_records(id);
EXCEPTION
    WHEN duplicate_object THEN NULL;
END;
$$"""

#: The updated_at column's standing-table form
#: (GR #1802): a table stood before the column stood
#: in its spec gains the column by this statement —
#: CREATE TABLE IF NOT EXISTS alone would leave a
#: standing table without the fact the catch-up's
#: watermark reads. Idempotent like every statement
#: here: on a fresh table the spec already carries
#: the column and the statement changes nothing.
_COLUMN_ADDITIONS: tuple[str, ...] = tuple(
    f"ALTER TABLE {name} ADD COLUMN IF NOT EXISTS"
    " updated_at TIMESTAMPTZ"
    for name in ("issues", "pull_requests"))
_TWIN_COLUMN_ADDITIONS: tuple[str, ...] = tuple(
    f"ALTER TABLE {name}_history ADD COLUMN IF NOT EXISTS"
    " updated_at TIMESTAMPTZ"
    for name in ("issues", "pull_requests"))

#: The relay flag's reference, joined after both tables
#: stand, in the same form: the worker row names the
#: entry it stands parked on, the entry names the worker
#: that asked it, and neither table can be created whole
#: first.
_DIRECTION_RELAY_FK = """DO $$
BEGIN
    ALTER TABLE workers
        ADD CONSTRAINT workers_direction_relay_fk
        FOREIGN KEY (direction_relay_id) REFERENCES relay_entries(id);
EXCEPTION
    WHEN duplicate_object THEN NULL;
END;
$$"""

#: The relay flag's column, ensured on a standing
#: database (GR #1821): ``CREATE TABLE IF NOT EXISTS``
#: states a table whole or not at all, so a column
#: joining a table that already stands is carried by
#: idempotent ensures — the live table's standing
#: right after the tables are created (before the
#: flag's index and reference, which name the column),
#: its history twin's after the twins are created and
#: before the twins' closing functions are re-stated
#: over the column. On a fresh database both are
#: no-ops: the column stands from the spec.
_LIVE_COLUMN_ENSURES: tuple[str, ...] = (
    "ALTER TABLE workers"
    " ADD COLUMN IF NOT EXISTS direction_relay_id BIGINT",
    # The status window's moments on a database that
    # already stands (GR #1845). CREATE TABLE IF NOT
    # EXISTS does not add a column to a table that
    # stands, so the ensure carries them. On a fresh
    # database the spec already stated them.
    "ALTER TABLE issues ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE issues ADD COLUMN IF NOT EXISTS closed_at TIMESTAMPTZ",
    "ALTER TABLE issues ADD COLUMN IF NOT EXISTS body TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS merged_at TIMESTAMPTZ",
)
_TWIN_COLUMN_ENSURES: tuple[str, ...] = (
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS direction_relay_id BIGINT",
    "ALTER TABLE issues_history ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE issues_history ADD COLUMN IF NOT EXISTS closed_at TIMESTAMPTZ",
    "ALTER TABLE issues_history"
    " ADD COLUMN IF NOT EXISTS body TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS merged_at TIMESTAMPTZ",
)

_INDEXES: tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS issues_claimed_by ON issues(claimed_by)",
    "CREATE INDEX IF NOT EXISTS issues_blocked_by ON issues(blocked_by)",
    "CREATE INDEX IF NOT EXISTS issues_parent_id ON issues(parent_id)",
    "CREATE INDEX IF NOT EXISTS resource_queue_take"
    " ON resource_queue(queue, state, queued_at)",
    "CREATE INDEX IF NOT EXISTS worktree_queue_state"
    " ON worktree_queue(state, prepped_at)",
    "CREATE INDEX IF NOT EXISTS samples_at ON samples(at)",
    "CREATE INDEX IF NOT EXISTS trigger_fires_trigger"
    " ON trigger_fires(trigger_id, fired_at)",
    "CREATE INDEX IF NOT EXISTS reconciler_corrections_kind"
    " ON reconciler_corrections(kind, corrected_at)",
    "CREATE INDEX IF NOT EXISTS relay_entries_open_target"
    " ON relay_entries(target_worker_id) WHERE answered_at IS NULL",
    "CREATE INDEX IF NOT EXISTS relay_entries_from"
    " ON relay_entries(from_worker_id, asked_at)",
    "CREATE INDEX IF NOT EXISTS workers_direction_relay"
    " ON workers(direction_relay_id)"
    " WHERE direction_relay_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS assignment_shadow_ungraded"
    " ON assignment_shadow(desk, computed_at)"
    " WHERE grade IS NULL",
    "CREATE INDEX IF NOT EXISTS assignment_shadow_experiment"
    " ON assignment_shadow(experiment, computed_at)",
)

_HISTORY_INDEXES: tuple[str, ...] = tuple(
    f"CREATE INDEX IF NOT EXISTS {name}_history_id_period"
    f" ON {name}_history(id, sys_period)"
    for name in TWINNED
)

#: The derivations' home: claim standing read off the
#: issue row, and claimability derived further through
#: the assignments table — an issue stands can_claim
#: when it is open, unclaimed, and unblocked, carries
#: no posture label (``audit``, ``blind`` — issues
#: #1603/#1607: commissioned-form work, an Audit
#: investigation or a quarantined run, which the
#: assignment act's draw never seats; a commission's
#: own claim is the write side's direct take, which
#: never consults this view), and the
#: assignment relation names its repository (an unbound
#: entry names every repository). Both are expressions
#: over the row and the relation, computed at read: no
#: stored derivation stands beside the row to drift
#: from it. The relation's per-desk half — a desk whose
#: live holds stand at its entry's seat cap takes no
#: more — is a fact about a desk, not about an issue,
#: and is consulted by the assignment act itself
#: (GR #1766), whose statement reads this view.
ISSUE_CLAIM_VIEW = """CREATE OR REPLACE VIEW issue_claim AS
SELECT i.id AS issue_id,
       (i.claimed_by IS NOT NULL) AS is_claimed,
       (i.state = 'open'
        AND i.claimed_by IS NULL
        AND i.blocked_by IS NULL
        AND NOT EXISTS (
            SELECT 1 FROM issue_labels l
            WHERE l.issue_id = i.id
              AND l.label IN ('audit', 'blind')
        )
        AND EXISTS (
            SELECT 1 FROM assignments a
            WHERE a.repository_id IS NULL
               OR a.repository_id = i.repository_id
        )) AS can_claim
FROM issues i"""

#: The launcher's standing, carried onto a schema that
#: already stands (GR #1822): the CREATE form above
#: carries the died standing, its exit-state column, and
#: the pair check for a database stood fresh; a database
#: stood by an earlier build gains them here, in the
#: ensure's own idempotent form — the column added where
#: it stands absent (the twin with it), the standing
#: check widened where its standing definition still
#: names the old set (found by its definition, never by
#: an assumed name), the pair check added where no
#: constraint states it. On a fresh database every one
#: of these stands already true and changes nothing.
_WORKERS_DIED_MIGRATION: tuple[str, ...] = (
    "ALTER TABLE workers ADD COLUMN IF NOT EXISTS exit_state TEXT",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS exit_state TEXT",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'workers'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%standing = ANY%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%died%' THEN
        EXECUTE format(
            'ALTER TABLE workers DROP CONSTRAINT %I', cname);
        ALTER TABLE workers ADD CONSTRAINT workers_standing_check
            CHECK (standing IN ('open', 'finished', 'died'));
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'workers'::regclass AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%exit_state%'
    ) THEN
        ALTER TABLE workers ADD CONSTRAINT workers_exit_state_pair
            CHECK ((standing = 'died') = (exit_state IS NOT NULL));
    END IF;
END $$""",
)

#: The wake surface's discharge kind, carried onto a
#: schema that already stands (GR #1890): the CREATE
#: form above names the kind in the wake table's check
#: for a database stood fresh; a database stood by an
#: earlier build gains it here — the kind check widened
#: where its standing definition still names the old
#: set (found by its definition, never by an assumed
#: name). On a fresh database the widened check already
#: stands and this changes nothing.
_WAKE_KIND_MIGRATION: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%grouping-discharged%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged'));
    END IF;
END $$""",
)

#: The standing-condition kind, carried onto a schema
#: that already stands (GR #1945–#1948, GR #1951), in
#: the wake migration's own form: the kind check
#: widened where its standing definition does not yet
#: name the kind, and the object check widened beside
#: it — a standing-condition row whose occasion is the
#: composition itself carries no object reference,
#: where every other kind carries exactly one. Each
#: check is found by its definition, never by an
#: assumed name; on a fresh database both widened
#: checks already stand and this changes nothing.
_WAKE_CONDITION_MIGRATION: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%standing-condition%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged', 'standing-condition'));
    END IF;
END $$""",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%num_nonnulls%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%standing-condition%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries
            ADD CONSTRAINT wake_entries_object_check
            CHECK (num_nonnulls(issue_id, pull_request_id,
                worker_id) = 1 OR (kind = 'standing-condition'
                AND num_nonnulls(issue_id, pull_request_id,
                worker_id) <= 1));
    END IF;
END $$""",
)

#: The schema's statements, in standing order: the live
#: tables in dependency order, the cross-reference
#: joined, the indexes, the twins with their closing
#: triggers, the standing-database column ensures and
#: the relay flag's reference (GR #1821 — after the
#: twins stand, before their closing functions
#: re-state), the parentage derivation, the claim
#: view, and the carried-forward standings for a schema
#: that already stands (GR #1822's died migration,
#: last). Every statement is an idempotent re-statement
#: — an ensure against a standing schema re-states the
#: current build's form and changes nothing that stands.
SCHEMA_STATEMENTS: tuple[str, ...] = (
    tuple(_create_table(spec) for spec in TABLES)
    + _LIVE_COLUMN_ENSURES
    + (_WORKTREE_JOB_FK,)
    + _COLUMN_ADDITIONS
    + _INDEXES
    + tuple(_create_twin(spec) for spec in TABLES if spec["twin"])
    + _TWIN_COLUMN_ADDITIONS
    + _HISTORY_INDEXES
    + _TWIN_COLUMN_ENSURES
    + (_DIRECTION_RELAY_FK,)
    + tuple(_closing_function(spec) for spec in TABLES if spec["twin"])
    + tuple(_closing_trigger(spec) for spec in TABLES if spec["twin"])
    + (_PARENTAGE_FUNCTION, _PARENTAGE_TRIGGER,
       _ISSUES_PARENTAGE_FUNCTION, _ISSUES_PARENTAGE_TRIGGER,
       ISSUE_CLAIM_VIEW)
    + _WORKERS_DIED_MIGRATION
    + _WAKE_KIND_MIGRATION
    + _WAKE_CONDITION_MIGRATION
)


def apply_schema(db) -> None:
    """Stand the domain schema on a Postgres connection:
    every statement in :data:`SCHEMA_STATEMENTS`, in
    order, committed as one act — a failure rolls the
    whole standing back, so a database holds the schema
    whole or not at all. The connection is the caller's;
    this build stands no store of its own over it."""
    try:
        for statement in SCHEMA_STATEMENTS:
            db.execute(statement)
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise
