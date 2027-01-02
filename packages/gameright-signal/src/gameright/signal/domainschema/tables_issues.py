from __future__ import annotations
from .vocabulary import _IDENTITY, _PERIOD


_TABLES_PART_1 = (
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
        # An issue's field standings, as the platform's
        # issue fields state them (GR #3187): one row
        # per (issue, field) for a field standing set —
        # Priority and Severity the standing pair — the
        # value in the field's own vocabulary. A field
        # standing unset stands as no row: absence is
        # the unset standing, no null and no sentinel
        # (the SQL Design desk's form (a) on GR
        # #3186). Recorded at the write and judged at
        # the write; the blocker-card derivation and
        # the triage reads judge this record — never
        # the delivery's action word, never a live API
        # read inside a write.
        "name": "issue_field_values",
        "columns": (
            ("issue_id", "BIGINT NOT NULL REFERENCES issues(id) ON DELETE CASCADE"),
            ("field", "TEXT NOT NULL"),
            ("value", "TEXT NOT NULL"),
        ),
        "constraints": ("PRIMARY KEY (issue_id, field)",),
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
            # The opening's two standings (GR #2534,
            # leg 2's write leg): the draft standing
            # and the armed standing, folded by the
            # standing upsert from the PR read it
            # already consumes — a read carrying
            # neither fact states nothing and leaves
            # both standing. Null until a read states
            # the fact: an unstated draft is not a
            # stated draft, and an unstated arming is
            # no arming standing. armed_at carries
            # the instant the armed standing was last
            # read standing, so a later disarm reads
            # as its own movement against it.
            ("draft", "BOOLEAN"),
            ("armed", "BOOLEAN"),
            ("armed_at", "TIMESTAMPTZ"),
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
        # The verification state (GR #1579): one row
        # per landing's entry of an issue into
        # verification — a landing moves its issue
        # here, not to closed; closure is a
        # verification outcome, written on the row by
        # a deliberate act, never a merge consequence.
        # What landed is the landing itself (its pull
        # request, its merge sha); a partial landing
        # (GR #1529's form, carried into this state)
        # is marked and carries its remainder in its
        # own words — what did not land stands on the
        # row, not in a reader's memory. The outcome
        # columns stand null until an outcome is
        # recorded, and stand or fall together. A
        # passed outcome on a full row is the issue's
        # closure in the layer's derivation; on a
        # partial row it verifies the landed part and
        # the issue stands on its remainder; a failed
        # outcome returns the issue to the work. The
        # entry is unique per (issue, pull request):
        # a redelivered merge writes no second entry.
        # Not twinned: the entry itself is the
        # historical record — entries are appended,
        # never rewritten in place beyond the one
        # outcome act, and the outcome columns stand
        # on the entry as its own completion.
        "name": "issue_verifications",
        "columns": (
            ("id", _IDENTITY),
            ("issue_id", "BIGINT NOT NULL REFERENCES issues(id)"),
            ("pull_request_id", "BIGINT NOT NULL REFERENCES pull_requests(id)"),
            ("merge_sha", "TEXT NOT NULL DEFAULT ''"),
            ("partial", "BOOLEAN NOT NULL DEFAULT FALSE"),
            ("remainder", "TEXT"),
            ("entered_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("outcome", "TEXT"),
            ("outcome_at", "TIMESTAMPTZ"),
            ("outcome_by", "TEXT"),
            ("outcome_note", "TEXT"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "UNIQUE (issue_id, pull_request_id)",
            "CHECK (outcome IS NULL OR outcome IN ('passed', 'failed'))",
            "CHECK ((outcome IS NULL) = (outcome_at IS NULL))",
            "CHECK (NOT partial OR (remainder IS NOT NULL AND remainder <> ''))",
            "CHECK (partial OR remainder IS NULL)",
        ),
        "twin": False,
    },
    {
        # The triage-mistake record (GR #1579): the
        # house's own triage accuracy, kept as the
        # verification pools' calibration input from
        # slice 2 onward — a pool assignment the
        # record shows the house getting wrong is a
        # configuration defect, not an agent error
        # (the Author's companion record, 2026-12-20).
        # One row per recorded mistake: the issue, the
        # kind in the companion record's own vocabulary
        # (wrong pool, wrong severity, wrong door,
        # missed duplicate), the pool a wrong-pool row
        # names — the pool whose sorting the record
        # calls wrong, required for that kind — its
        # recorder, its moment, its note. The record
        # stood nowhere in the corpus before this
        # table: this is its home, and the pools' read
        # states its standing per pool as the pools'
        # calibration. Not twinned: the record is
        # itself the historical record — rows are
        # appended by the recording act, never
        # rewritten.
        "name": "triage_mistakes",
        "columns": (
            ("id", _IDENTITY),
            ("issue_id", "BIGINT NOT NULL REFERENCES issues(id)"),
            ("kind", "TEXT NOT NULL"),
            ("pool", "TEXT"),
            ("recorded_by", "TEXT NOT NULL"),
            ("recorded_at", "TIMESTAMPTZ NOT NULL DEFAULT now()"),
            ("note", "TEXT"),
            ("sys_period", _PERIOD),
        ),
        "constraints": (
            "CHECK (kind IN ('wrong-pool', 'wrong-severity',"
            " 'wrong-door', 'missed-duplicate'))",
            "CHECK (pool IS NULL OR pool IN ('human', 'agent',"
            " 'programmatic', 'unsorted'))",
            "CHECK (kind <> 'wrong-pool' OR pool IS NOT NULL)",
        ),
        "twin": False,
    },
)
