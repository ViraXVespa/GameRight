from __future__ import annotations
from .vocabulary import _IDENTITY, _PERIOD


# The verification family's later tables (GR #1579,
# slice 3) stand in their own part, beside the
# issues part that carries the state itself and
# the triage-mistake record (slices 1–2): the part
# split is the file cap's, the family is one.
_TABLES_PART_5 = (
    {
        # The regression record's home (GR #1579,
        # slice 3): the record the pools' sweeps
        # read — one row per recorded regression
        # result for a door of a repository. The
        # record stood nowhere in the layer before
        # this table: the GPU lane's regression
        # record (the DepthDriver proof bars, their
        # packets and weighings) stands in
        # DepthDriver's own keeping, and this
        # layer's derivations read this layer. This
        # is the record's home in the layer, built
        # standing empty in slice 2's form: a result
        # lands here by the recording act (a running
        # surface, a desk, a hand — programmatically
        # where the runner can), never by inference.
        # A row states that a door's regression
        # material ran and what it found: regressed
        # (a regression stands against the door) or
        # clean (the run stood clean). Not twinned:
        # the record is itself its history — rows
        # are appended by the recording act, never
        # rewritten.
        "name": "regression_records",
        "columns": (
            ("id", _IDENTITY),
            ("repository_id", "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("door", "TEXT NOT NULL"),
            ("verdict", "TEXT NOT NULL"),
            ("recorded_by", "TEXT NOT NULL"),
            ("recorded_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("note", "TEXT"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (verdict IN ('regressed', 'clean'))",
            "CHECK (door <> '')",
        ),
        "twin": False,
    },
    {
        # The sweeps' own record (GR #1579, slice 3):
        # one row per cranked pool — the pool, the
        # moment, the interval the crank read from
        # the sweep configuration's declaration, its
        # tallies (the members it read, the outcomes
        # it recorded passed and failed, the members
        # it left standing for want of a regression
        # record since their entry, and the members
        # whose door stood unread on an unheld map),
        # and its per-door summary. The pool's due
        # read is its newest row here against the
        # declared interval; a pool with no row
        # stands never swept. Not twinned: the
        # record is itself its history.
        "name": "verification_sweeps",
        "columns": (
            ("id", _IDENTITY),
            ("pool", "TEXT NOT NULL"),
            ("swept_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("interval_seconds", "INTEGER NOT NULL"),
            ("members", "INTEGER NOT NULL DEFAULT 0"),
            ("passed", "INTEGER NOT NULL DEFAULT 0"),
            ("failed", "INTEGER NOT NULL DEFAULT 0"),
            ("standing", "INTEGER NOT NULL DEFAULT 0"),
            ("unread", "INTEGER NOT NULL DEFAULT 0"),
            ("doors", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (pool IN ('human', 'agent',"
            " 'programmatic', 'unsorted'))",
            "CHECK (interval_seconds > 0)",
        ),
        "twin": False,
    },
    {
        # The assignment's own record (GR #1579,
        # slice 4): one row per assignment act over
        # an outcomed entry — the entry it acted on
        # (unique: an entry is assigned once), the
        # issue, the repository, the act the outcome
        # determined (closed: a full pass, the issue
        # closed on the platform with the result on
        # its face; remainder: a partial pass, the
        # result on the face and the issue standing
        # on its remainder; returned: a failure, the
        # result on the face and the issue reopened
        # where the platform stood it closed), its
        # moment, and the platform address the act
        # landed at. A refused act writes no row:
        # the entry stands unassigned and the next
        # crank retries it. Not twinned: the record
        # is itself its history.
        "name": "verification_assignments",
        "columns": (
            ("id", _IDENTITY),
            ("entry_id",
             "BIGINT NOT NULL UNIQUE REFERENCES issue_verifications(id)"),
            ("issue_id", "BIGINT NOT NULL REFERENCES issues(id)"),
            ("repository_id",
             "BIGINT NOT NULL REFERENCES repositories(id)"),
            ("act", "TEXT NOT NULL"),
            ("acted_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("address", "TEXT"),
            ("note", "TEXT"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (act IN ('closed', 'remainder',"
            " 'returned'))",
        ),
        "twin": False,
    },
)
