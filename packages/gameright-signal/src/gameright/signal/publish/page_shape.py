"""The public ``/state`` read (GR #2301).

The page that boots on this answer is the signaling page
(``tools/showcase_gen/templates/signaling_body.txt``). Its
domain life engages only when ``state.workers`` and
``state.issues`` are arrays and ``presentation.generation``
is a number. That life, and the prepared render it drives,
then read the members listed here. Every other panel of
the composition stays behind a surface credential.
"""

from __future__ import annotations

_WORKER_FIELDS = (
    "id", "name", "standing", "parent_id", "desk_name",
    "current_item", "last_movement", "stale", "stale_since",
    "quiet_kind", "quiet_object",
)
_ISSUE_FIELDS = (
    "id", "state", "is_claimed", "claimed_by", "claimed_by_name",
    "claimed_by_desk_name", "repo_owner", "repo_name", "number",
    "title", "claimed_at", "milestone",
)
_PR_FIELDS = (
    "repo_owner", "repo_name", "number", "title", "state",
    "claimed_at",
)
_STOP_FIELDS = (
    "open", "worker_id", "species", "act", "tree", "stopped_at",
)
_QUEUE_FIELDS = (
    "id", "queue", "state", "worker_name", "kind", "started_at",
    "issue_number",
)
_TRIGGER_FIELDS = (
    "name", "last_fire_at", "last_success_at", "failed_fires",
)
_CONDITION_FIELDS = ("condition", "key", "ground")
_CORRECTION_FIELDS = ("kind", "ground")
_WORK_FIELDS = (
    "repo_owner", "repo_name", "number", "title", "worker_name",
    "desk", "door", "finished_at", "outcome",
)
_POINT_FIELDS = ("t", "desks", "workers", "users")

_ROW_PANELS = (
    ("workers", _WORKER_FIELDS),
    ("issues", _ISSUE_FIELDS),
    ("pull_requests", _PR_FIELDS),
    ("flag_stops", _STOP_FIELDS),
    ("triggers", _TRIGGER_FIELDS),
    ("conditions", _CONDITION_FIELDS),
    ("corrections", _CORRECTION_FIELDS),
    ("work_records", _WORK_FIELDS),
)


def _pick(row, fields):
    return {key: row[key] for key in fields if key in row}


def _rows(value, fields):
    if not isinstance(value, list):
        return None
    return [
        _pick(row, fields) if isinstance(row, dict) else row
        for row in value
    ]


def _project_state(state):
    if not isinstance(state, dict):
        return {}
    projected = {}
    for key, fields in _ROW_PANELS:
        rows = _rows(state.get(key), fields)
        if rows is not None:
            projected[key] = rows
    resources = state.get("resources")
    if isinstance(resources, dict):
        queue = _rows(resources.get("queue"), _QUEUE_FIELDS)
        if queue is not None:
            projected["resources"] = {"queue": queue}
    figures = state.get("figures")
    if isinstance(figures, dict):
        projected["figures"] = dict(figures)
    return projected


def _project_series(series):
    if not isinstance(series, dict):
        return None
    projected = {}
    if "t0" in series:
        projected["t0"] = series["t0"]
    if "t1" in series:
        projected["t1"] = series["t1"]
    pts = _rows(series.get("pts"), _POINT_FIELDS)
    if pts is not None:
        projected["pts"] = pts
    return projected or None


def project_public_state(payload):
    """The signaling page's shape, copied out of one answer."""
    if not isinstance(payload, dict):
        return {}
    public = {}
    for key in ("envelope", "served_at", "viewers", "view_scope"):
        if key in payload:
            public[key] = payload[key]
    presentation = payload.get("presentation")
    if isinstance(presentation, dict):
        generation = presentation.get("generation")
        if type(generation) is int:
            public["presentation"] = {"generation": generation}
    series = _project_series(payload.get("series"))
    if series is not None:
        public["series"] = series
    public["state"] = _project_state(payload.get("state"))
    return public
