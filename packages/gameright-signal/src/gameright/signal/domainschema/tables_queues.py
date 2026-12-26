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
)
