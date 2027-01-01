from __future__ import annotations
from .vocabulary import _IDENTITY


_TABLES_PART_2 = (
    {
        # An entry stands in this queue only once its
        # preparation is done — preparation is the price
        # of entering a queue, here as table shape. The
        # job_id reference joins work_records after both
        # tables stand (the two name each other: a Job
        # carries the worktree it was sent to, the entry
        # carries the Job that took it). The phase flags
        # (GR #2361, the phase choreography): a taken
        # entry is a job's item, and its course stands
        # on the row — ready (the tree stands prepared
        # for the phase job_phase names), in_use (a
        # worker stands in the tree), job_phase (the
        # job's place in its lifecycle, incremented at
        # each phase boundary). Stock standing prepped
        # carries no job: its flags stand at their
        # defaults, and the take writes the first
        # phase's standing. The row also carries the
        # job's declared role (GR #2361, slice 3, the
        # protocol cutting): the role the standing
        # phase runs under — declared by the dispatch's
        # configuration at the take, and restated by
        # the terminating worker's exit where the next
        # phase runs under another — the name the
        # queue cuts the tree's protocol and skill set
        # to. No check stands on it: the corpus's
        # declared table judges the name, and the prep
        # refuses a role it does not declare. Stock
        # carries no role, as it carries no job.
        # The row also carries the merge-beneath flag
        # (GR #2361, slice 5): where the dispatch
        # declared it, the queue pulls origin/main
        # into the taken tree when a main merge lands
        # beneath the job, and the row records the
        # pull — beneath_head, the origin/main head
        # last pulled beneath (or recorded as standing
        # beneath), and beneath_conflict, a standing
        # conflict's account, cleared by the pull or
        # the worker's own merge that resolves it.
        # Stock carries no flag, as it carries no job.
        # The row also carries the job's declared
        # routing (GR #2361, slice 6, the routing
        # variable): the name of the routing its
        # course runs under — the phase-to-worker
        # grouping the dispatch's configuration
        # declared, under which the queue's prep turn
        # derives each phase's worker from the tree's
        # own declared table. No check stands on it:
        # the corpus's declared table judges the
        # name, as it judges the role's. Stock
        # carries no routing, as it carries no job.
        # The row also carries the holding worker's
        # name (GR #2790): the binding records it at
        # the take, whether or not the holder's Job
        # stands to be linked in the act — at a first
        # dispatch it does not yet, the emission's own
        # ingestion opens it, and a take whose link
        # never stood would otherwise stand beyond
        # every reap, both reaps keying on the Job.
        # The cycle reads the finish from the named
        # worker where no link stands. Stock carries
        # no worker, as it carries no job.
        "name": "worktree_queue",
        "columns": (
            ("id", _IDENTITY),
            ("name", "TEXT NOT NULL"),
            ("path", "TEXT NOT NULL"),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("preparation", "TEXT NOT NULL DEFAULT ''"),
            ("state", "TEXT NOT NULL DEFAULT 'prepped'"),
            ("job_id", "BIGINT"),
            ("worker", "TEXT NOT NULL DEFAULT ''"),
            ("prepped_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("taken_at", "TIMESTAMPTZ"),
            ("ready", "SMALLINT NOT NULL DEFAULT 0"),
            ("in_use", "SMALLINT NOT NULL DEFAULT 0"),
            ("job_phase", "BIGINT NOT NULL DEFAULT 0"),
            ("role", "TEXT NOT NULL DEFAULT ''"),
            ("routing", "TEXT NOT NULL DEFAULT ''"),
            ("merge_beneath", "SMALLINT NOT NULL DEFAULT 0"),
            ("beneath_head", "TEXT NOT NULL DEFAULT ''"),
            ("beneath_conflict", "TEXT NOT NULL DEFAULT ''"),
        ),
        "constraints": (
            "CHECK (state IN ('prepped', 'taken', 'spent'))",
            "CHECK (state = 'prepped' OR taken_at IS NOT NULL)",
            "CHECK (ready IN (0, 1))",
            "CHECK (in_use IN (0, 1))",
            "CHECK (job_phase >= 0)",
            "CHECK (merge_beneath IN (0, 1))",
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
        # The routing variable's measure (GR #2361,
        # slice 6), extended to unit grain with the
        # token kinds (GR #3059, on the shape the SQL
        # Design desk verdicted at GR #3056): one row
        # per completed job at the routing grain —
        # the routing it ran under and the token cost
        # its finishing worker stated at its
        # completion — and, where a course's steps
        # state their own measures, one row per unit
        # beside it, the unit column carrying the
        # letter (null on a routing-grain row). The
        # four kinds stand as their own nullable
        # columns beside the total: a kind a surface
        # does not report stands null, never zero,
        # and cached stands as reported, never
        # derived from or summed into input. The
        # total likewise stands nullable: it is the
        # carrier for a report stated only as a
        # total, and a kinds-only row states no total
        # rather than a derived one. Append-shaped
        # like work_records: a measure is never
        # edited, only read. One course completes
        # once at each grain it states: the routing
        # grain keeps one row per queue row and each
        # unit keeps one row per queue row, carried
        # by the two partial unique indexes the
        # carried-forward fragment states (a plain
        # unique over the queue row cannot state
        # both grains). The Job it completed stands
        # as it stood linked on the course's row. No
        # twin: the record is its rows, as the Job's
        # is.
        "name": "routing_measures",
        "columns": (
            ("id", _IDENTITY),
            ("routing", "TEXT NOT NULL"),
            ("worktree_queue_id", "BIGINT NOT NULL REFERENCES worktree_queue(id)"),
            ("job_id", "BIGINT REFERENCES work_records(id)"),
            ("unit", "TEXT"),
            ("token_cost", "BIGINT"),
            ("cached_input_tokens", "BIGINT"),
            ("input_tokens", "BIGINT"),
            ("output_tokens", "BIGINT"),
            ("reasoning_tokens", "BIGINT"),
            ("recorded_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "CHECK (token_cost >= 0)",
            "CHECK (cached_input_tokens >= 0)",
            "CHECK (input_tokens >= 0)",
            "CHECK (output_tokens >= 0)",
            "CHECK (reasoning_tokens >= 0)",
            "CHECK (unit IS NULL OR unit IN"
            " ('D', 'U', 'C', 'T', 'A', 'P', 'E', 'R', 'I', 'G'))",
        ),
        "twin": False,
    },
    {
        # A desk's pull-queue (GR #2304): one row per
        # item of a desk's triaged feed, standing in
        # the layer for the desk to take in order —
        # where before it the feed stood as card text
        # and work reached a desk as pushes (deliveries
        # consumed into an inbox, the surface idling
        # when the push ran out). The desk is addressed
        # by identity in the deliveries' text form —
        # any identity, enrolled or listener-watched;
        # no worker row is derived anywhere on the
        # take path. Position is the triaged order
        # within the desk's queue. An item stands held
        # when the feed names it before its staging
        # lands (course 3's form): visible in the
        # queue, untakeable until a release stands it
        # queued. The lifecycle pairs stand or fall
        # together, as the resource queue's do. No
        # twin: a queue, not a record — its history is
        # its rows' own moments.
        "name": "desk_queue",
        "columns": (
            ("id", _IDENTITY),
            ("desk", "TEXT NOT NULL"),
            ("position", "BIGINT NOT NULL"),
            ("item", "TEXT NOT NULL"),
            ("refs", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("state", "TEXT NOT NULL DEFAULT 'queued'"),
            ("queued_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("taken_at", "TIMESTAMPTZ"),
            ("finished_at", "TIMESTAMPTZ"),
            ("outcome", "TEXT"),
        ),
        "constraints": (
            "UNIQUE (desk, position)",
            "CHECK (state IN ('held', 'queued', 'taken', 'finished'))",
            "CHECK (state <> 'taken' OR taken_at IS NOT NULL)",
            "CHECK (state <> 'finished' OR (taken_at IS NOT NULL AND finished_at IS NOT NULL AND outcome IS NOT NULL))",
            "CHECK (state NOT IN ('held', 'queued') OR taken_at IS NULL)",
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
        # The notices record (GR #3027): every NOTIFY
        # fired on the layer, landed as a row at its
        # firing — channel as fired, payload as fired,
        # the firing's moment — written by the schema's
        # one recording function in the firing's own
        # transaction, so the record holds exactly the
        # delivered notices. Append-only: no twin, no
        # update ever stands on it; its retention is
        # the deployment's standing course, seven days.
        "name": "notices",
        "columns": (
            ("id", _IDENTITY),
            ("channel", "TEXT NOT NULL"),
            ("payload", "TEXT NOT NULL"),
            ("fired_at", "TIMESTAMPTZ NOT NULL"),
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
        # The landing cycle's refusals, as rows
        # (GR #3104): failures are rows here as they
        # are at trigger_fires — the estate ear drops
        # every cycle's composed result, so a refusal
        # standing in no row stands in no record, and
        # the post-merge leg's refused push (GR #3111's
        # specimen) is exactly such a refusal. One row
        # per standing: the kind (the post-merge leg's
        # assignment; the crank), the subject (the
        # repo; the repo's pull request in its
        # owner/name#number form), the standing the
        # refusal stands on (the leg's read tip; the
        # crank's judged fingerprint — empty where no
        # standing was read), and the ground, without
        # which no row stands. A standing refusing
        # again in new words refreshes its row's
        # ground and moment; it never writes a second
        # row. A performed act writes no row: a landed
        # assignment reads as its act on the repo's
        # main, a crank's statement on the PR's face.
        # No twin — the rows are a record, not a
        # standing state.
        "name": "landing_refusals",
        "columns": (
            ("id", _IDENTITY),
            ("kind", "TEXT NOT NULL"),
            ("subject", "TEXT NOT NULL"),
            ("standing", "TEXT NOT NULL DEFAULT ''"),
            ("ground", "TEXT NOT NULL"),
            ("recorded_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": (
            "UNIQUE (kind, subject, standing)",
        ),
        "twin": False,
    },
)
