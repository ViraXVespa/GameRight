from __future__ import annotations
from .vocabulary import _IDENTITY, _PERIOD


_TABLES_PART_0 = (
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
)
