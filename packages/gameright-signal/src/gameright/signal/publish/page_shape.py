"""The public ``/state`` read (GR #2301).

The page that boots on this answer is the signaling page
(``tools/showcase_gen/templates/signaling_body.txt``). Its
domain life engages only when ``state.workers`` and
``state.issues`` are arrays and ``presentation.generation``
is a number. That life, and the prepared render it drives,
then read the members listed here. Every other panel of
the composition stays behind a surface credential.

Since GR #2420's slice 3 this projection is composed at
refresh, not per request: the refresher's composer walks
the marks over the standing document, projects this
shape, and stores it in the read layer's maintained
projection (``presentation_public_state``); the serve's
public read is that row and a send.

The projection is a view, not the layer's record (GR
#2680, the Author's ruling of 2026-12-29: a page viewer
needs none of the data the page does not display). It is
composed for what the page displays — the standing
non-stale population, the figures, the scene's own needs
— and the rows no panel draws and no figure counts do
not travel the page's route: stale and unplaceable
worker rows, closed unclaimed issues, merged and closed
pull requests, cleared flag stops, finished and failed
queue rows, and correction grounds past the five the
panel draws. The standing worker extent the panel
states travels as a figure in the view's ``extents``
member, not as rows. The credentialed read's full
prepared state is another consumer's route and stands
as its own; the layer keeps its whole record there.
"""

from __future__ import annotations

_WORKER_FIELDS = (
    "id", "name", "kind", "standing", "parent_id", "desk_name",
    "current_item", "last_movement", "stale", "stale_since",
    "quiet_kind", "quiet_object", "door",
)
_DOOR_FIELDS = (
    "door", "desk_name", "workers", "parked", "jobs", "seat_cap",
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
    ("doors", _DOOR_FIELDS),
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


def _workers_view(rows):
    """The workers the page displays, and the standing
    extent they stand in. A row travels where it stands
    open, is not stale, and can be placed (an id and a
    desk name — the placement the scene itself reads);
    the extent counts every standing-open row in the
    layer's document, stale and unplaceable included, so
    the panel can state the standing set's size without
    the rows travelling."""
    kept = []
    standing = 0
    for row in rows:
        if not isinstance(row, dict):
            kept.append(row)
            continue
        if row.get("standing") != "open":
            continue
        standing += 1
        if row.get("stale") is True:
            continue
        if row.get("id") is None or not row.get("desk_name"):
            continue
        kept.append(row)
    return kept, standing


def _issues_view(rows):
    """Open rows (the Board's draws and counts) and
    claimed rows of any state (the scene's items, the
    panel's claimed count); a closed unclaimed row is
    drawn nowhere and counted nowhere."""
    return [
        row for row in rows
        if not isinstance(row, dict)
        or row.get("state") == "open"
        or row.get("is_claimed")
    ]


def _pull_requests_view(rows):
    """Open rows: the page counts open pull requests and
    resolves a worker's work in hand against the member;
    no merged or closed row is drawn."""
    return [
        row for row in rows
        if not isinstance(row, dict) or row.get("state") == "open"
    ]


def _flag_stops_view(rows):
    """Open stops: every read in the page reads open
    stops only; a cleared stop is history the
    credentialed route keeps."""
    return [
        row for row in rows
        if not isinstance(row, dict) or row.get("open")
    ]


def _corrections_view(rows):
    """The kind travels on every row (the panel's counts
    read the whole member); the ground travels on the
    first five rows, the panel's drawn set — no further
    ground is read."""
    kept = []
    for index, row in enumerate(rows):
        if isinstance(row, dict) and index >= 5 and "ground" in row:
            row = {key: value for key, value in row.items()
                   if key != "ground"}
        kept.append(row)
    return kept


_QUEUE_STANDING = ("started", "queued")


def _queue_view(rows):
    """The standing states: the scene's lane reads the
    started tenant and the queued staged set, and the
    panel's counts read the same two states; a finished
    or failed row is drawn nowhere."""
    return [
        row for row in rows
        if not isinstance(row, dict)
        or row.get("state") in _QUEUE_STANDING
    ]


_VIEW_FILTERS = {
    "issues": _issues_view,
    "pull_requests": _pull_requests_view,
    "flag_stops": _flag_stops_view,
    "corrections": _corrections_view,
}


def _project_state(state):
    if not isinstance(state, dict):
        return {}
    projected = {}
    for key, fields in _ROW_PANELS:
        rows = _rows(state.get(key), fields)
        if rows is None:
            continue
        if key == "workers":
            rows, standing = _workers_view(rows)
            projected["extents"] = {"workers": standing}
        elif key in _VIEW_FILTERS:
            rows = _VIEW_FILTERS[key](rows)
        projected[key] = rows
    resources = state.get("resources")
    if isinstance(resources, dict):
        queue = _rows(resources.get("queue"), _QUEUE_FIELDS)
        if queue is not None:
            projected["resources"] = {"queue": _queue_view(queue)}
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


def withhold_marked_titles(state, marks):
    """The marks pass (GR #1471), in the one form both
    readers take it: a marked repo's issue and
    pull-request titles are withheld from every served
    form, the credentialed document and the public
    composition alike. The pass walks the composed
    document's rows in place. Since GR #2420's slice 3
    the public composition takes it at refresh, in the
    composer; the credentialed read takes it at the
    serve, as it always has."""
    if not isinstance(state, dict):
        return
    for panel in ("issues", "pull_requests"):
        for row in state.get(panel) or []:
            repo = (f"{row.get('repo_owner')}/"
                    f"{row.get('repo_name')}")
            if marks.marks_repo(repo):
                row["title"] = ""


def project_series(series):
    """The sibling series in the page's shape — the
    one member of the public answer that joins at the
    send rather than standing in the stored document
    (GR #2420, slice 3): its window is the read's own
    moment, so the composer cannot hold it, and the
    serve projects it here as the answer joins."""
    return _project_series(series)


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
    series = project_series(payload.get("series"))
    if series is not None:
        public["series"] = series
    public["state"] = _project_state(payload.get("state"))
    return public
