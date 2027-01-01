from __future__ import annotations
from ..envelope.refusals import assignment_steps_pattern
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
        # A push's own row (GR #2138): one row per push
        # — the event itself, beside the effects it
        # lands (the documents trigger's landings, the
        # pull-request and check writes its commits
        # occasion). The row carries the delivery's
        # stated facts only: the ref, the heads it
        # moved between, the pusher, the commit count,
        # the forced flag, the landing's moment. Its
        # natural key is (repository, ref, after-head),
        # so a redelivered push updates in place or
        # no-ops. No twin: a push is a record that
        # stands as written, in the relay entries' form
        # — its history is its own row. A branch
        # deletion's after-head is the platform's zero
        # sha, stated as delivered.
        "name": "pushes",
        "columns": (
            ("id", _IDENTITY),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("ref", "TEXT NOT NULL"),
            ("before_sha", "TEXT NOT NULL DEFAULT ''"),
            ("after_sha", "TEXT NOT NULL"),
            ("pusher", "TEXT NOT NULL DEFAULT ''"),
            ("commit_count", "INTEGER NOT NULL DEFAULT 0"),
            ("forced", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("landed_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
        ),
        "constraints": ("UNIQUE (repository_id, ref, after_sha)",),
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
            # The worker's standing door (GR #2011):
            # the door stated on its open lifecycle,
            # in the design of record's form
            # (design/signal-board-doors-and-grouping)
            # — the newest statement standing, written
            # by the lifecycle's own events and cleared
            # at the lifecycle's close, as the item is.
            # A statement, never a derivation: a worker
            # whose lifecycle states no door carries
            # the empty form, and stands ungrouped.
            ("door", "TEXT NOT NULL DEFAULT ''"),
            # The worker's declared assignment (GR
            # #3026, the SQL Design desk's ruled form;
            # the alphabet restated by GR #3057):
            # the steps the worker is supposed to be
            # doing, stated by the assigning side at
            # seating — the step-set in the protocol's
            # canonical order (D U C T A P E R I G,
            # the ten units of the design database's
            # protocol population, each letter at most
            # once, the check below admitting exactly
            # the canonical sets — its pattern composed
            # from the envelope grammar's one statement,
            # never a second copy), and the routing's
            # name beside it where the assignment was
            # made by naming one.
            # Standing state of the open lifecycle, as
            # the door is: the seating write states
            # both, the close clears both, and a row
            # seated before the notation stood carries
            # the null form. A statement, never a
            # derivation — the GR #1079 phase is the
            # worker's self-stated current step inside
            # this assignment, a separate fact the
            # notation is never derived from.
            ("assignment_steps", "TEXT"),
            ("assignment_routing", "TEXT"),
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
            # Liveness written at observation (GR
            # #2239): the Surface Monitor's stamp on
            # the row its movements describe — alive
            # where the latest lifecycle movement is
            # no finish, last_seen the newest
            # movement's own moment. Both stand null
            # on a row observation has never reached:
            # never observed is stated by the stamp's
            # absence, not by a value.
            ("alive", "BOOLEAN"),
            ("last_seen", "TIMESTAMPTZ"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (standing IN ('open', 'finished', 'died'))",
            "CHECK ((standing = 'died') = (exit_state IS NOT NULL))",
            "CHECK (parent_id IS NULL OR parent_id <> id)",
            "CHECK (assignment_steps IS NULL OR"
            " (assignment_steps <> '' AND"
            f" assignment_steps ~ '{assignment_steps_pattern()}'))",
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
