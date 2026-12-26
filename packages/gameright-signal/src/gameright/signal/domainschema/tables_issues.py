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
)
