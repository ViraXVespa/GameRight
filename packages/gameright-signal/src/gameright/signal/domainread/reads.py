from __future__ import annotations
from .panels import PANELS, PANEL_NAMES, _PANEL_ORDERS
from .notify import _SERIES_MAX_POINTS


def _dict_rows(db, sql: str, params=()) -> list[dict]:
    from psycopg.rows import dict_row

    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _wire(value):
    """A binding row's value in the wire's form: the
    composed document the bindings replace travelled
    through the layer's JSON store, which carried
    moments as their ISO text; the bindings' rows
    carry the same text, so the answer the serve
    sends is the document the page has always read."""
    from datetime import date, datetime

    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


#: The page's bindings (GR #2776): the answer's
#: member, the view it binds, and the order the
#: member reads in. The views stand in the read
#: layer (``panel_views_page``); each carries its
#: picture's columns and its bound in its own
#: definition, and this read places their rows
#: under the answer untouched — no field is picked
#: and no row is filtered here. The triggers bind
#: their standing view directly: its shape is
#: already the picture's. The
#: lane's two derivations bind in the same form
#: (GR #2872): the enrolment standing and the
#: surface activity — the serve access record's
#: standing read — because a derivation the
#: Monitor makes stands in the Monitor's read,
#: or it stands nowhere a consumer reads.
_PAGE_BINDINGS: tuple[tuple[str, str, str], ...] = (
    ("workers", "standing_scene_workers", "id"),
    ("issues", "standing_board_issues", "id"),
    ("pull_requests", "standing_board_pull_requests",
     "repo_owner, repo_name, number"),
    ("flag_stops", "standing_open_flag_stops", "id"),
    ("triggers", "standing_triggers", "id"),
    ("queue", "standing_queue_lanes", "id"),
    ("work_records", "standing_work_window",
     "finished_at DESC"),
    ("conditions", "standing_conditions_window",
     "condition, since DESC, row_id DESC"),
    ("condition_kinds", "standing_condition_kinds",
     "condition"),
    ("corrections", "standing_corrections_window",
     "corrected_at DESC"),
    ("correction_kinds", "standing_correction_kinds",
     "kind"),
    ("figures", "standing_figures", "flag"),
    ("flow", "standing_flow_window",
     "at DESC, stream, id DESC"),
    ("enrolments", "standing_surface_enrolments",
     "surface"),
    ("surface_activity", "standing_surface_activity",
     "surface, instance, route"),
    ("presence", "standing_user_presence", "at DESC"),
    ("notices", "standing_notices", "fired_at DESC, id DESC"),
)


def _composed_notices(db, layer_rows) -> list:
    """The notices member, composed whole (GR #3027):
    the layer's record tail (the binding's rows) and
    the design schema's own record tail, in one
    stream — newest first, bounded at the standing
    window of 200. The design record stands under
    its own jurisdiction and is read only where it
    stands: a database the design schema has not
    stood up composes the layer's stream alone. The
    composition is the serve's standing read over
    the two schemas, as the desk's verdict states
    it; each row carries its source, and the
    payload rides as fired, never parsed here."""
    rows = list(layer_rows)
    stands = _dict_rows(
        db, "SELECT to_regclass('design.notices')"
            " IS NOT NULL AS stands")[0]["stands"]
    if stands:
        design_rows = _dict_rows(
            db, "SELECT id, channel, payload, fired_at,"
                " 'design' AS source FROM design.notices"
                " ORDER BY fired_at DESC, id DESC"
                " LIMIT 200")
        rows.extend(
            {key: _wire(value) for key, value in row.items()}
            for row in design_rows)
        rows.sort(
            key=lambda row: (row["fired_at"], row["id"]),
            reverse=True)
        rows = rows[:200]
    return rows


def read_page_state(db) -> dict:
    """The page's state, read from the bindings
    (GR #2776): each member the rows of the view
    the page's picture binds, in the view's own
    shape, read at the read's moment — the models
    for the page's View Models are the db itself,
    and no composed document re-models them on
    the way. The standing extent the Work panel
    states rides as the extent view's own row.
    The presentation carries the standing
    generation, the answer's version. Since Step
    6e (GR #2993) this is the one /state answer,
    for the credentialed reader as for the public
    one: the composed document it once stood
    beside is retired, and no second form stands."""
    state = {}
    for member, view, order in _PAGE_BINDINGS:
        rows = _dict_rows(
            db, f"SELECT * FROM {view} ORDER BY {order}")
        state[member] = [
            {key: _wire(value) for key, value in row.items()}
            for row in rows
        ]
    state["notices"] = _composed_notices(db, state["notices"])
    extent = _dict_rows(db, "SELECT * FROM standing_worker_extent")
    state["extents"] = extent[0] if extent else {"workers": 0}
    return {
        "state": state,
        "presentation": {"generation": read_generation(db)},
    }


def read_identity_assets(db) -> list[dict]:
    """The identity assets' standing read (GR #3074):
    the standing asset per subject and kind, from
    the derivation's own view — the latest row by
    fetched_at and then by row id, its provenance
    (the source it was fetched from and the bytes'
    digest) riding the answer beside the bytes, so
    a consumer serves what the record gathered and
    can verify it against the digest before it
    serves. This is the presentation read the page
    phase consumes where a surface or persona icon
    stands; the /state document does not carry the
    bytes — a document of rows is not a media
    answer, and the icon's serving is the page
    phase's route, stated on GR #3074's record."""
    rows = _dict_rows(
        db,
        "SELECT subject_key, kind, media_type, body,"
        " source, digest, fetched_at"
        " FROM standing_identity_assets"
        " ORDER BY subject_key, kind")
    return [
        {
            "subject": row["subject_key"],
            "kind": row["kind"],
            "media_type": row["media_type"],
            "body": bytes(row["body"]),
            "source": row["source"],
            "digest": row["digest"],
            "fetched_at": _wire(row["fetched_at"]),
        }
        for row in rows
    ]


def read_wake_entries(db, consumer: str, after_id: int = 0) -> list[dict]:
    """One desk's wake set, read as its own query
    (GR #2928, statement 73): the standing wake
    entries routed to ``consumer``, open, past the
    reader's cursor — the set the wake hooks consume,
    asked for in its own terms instead of composed
    into the whole standing state and sliced out of
    it on arrival. The view is the route derivation's
    own (standing_wake_entries, GR #2201); the read
    picks the fields the wake form carries — the
    entry's class, its subject in plain words, the
    refs it names, its moment — and no other member
    of the standing state is composed or transferred
    for this reader."""
    rows = _dict_rows(
        db,
        """
        SELECT id, kind, subject, issue_ref,
               pull_request_ref, worker_name, refs,
               entered_at
        FROM standing_wake_entries
        WHERE open AND consumer = %s AND id > %s
        ORDER BY id
        """,
        (consumer, after_id),
    )
    return [
        {key: _wire(value) for key, value in row.items()}
        for row in rows
    ]


def read_landing_refusals(db, limit: int = 50) -> list[dict]:
    """The landing cycle's standing refusals, read as
    their own query (GR #3104): the rows the cycle
    writes at the moment a refusal stands — the
    post-merge leg's assignments refused and the
    cranks unanswered, each with the standing it
    refused on and its ground — newest first. This
    is the face a desk reads for the ground a
    refused landing act stands on (GR #3111's first
    act reads the push's ground here): the estate
    ear drops the cycle's composed result, so the
    rows are the record, and they are asked for in
    their own terms instead of composed into the
    standing state."""
    rows = _dict_rows(
        db,
        """
        SELECT id, kind, subject, standing, ground,
               recorded_at
        FROM landing_refusals
        ORDER BY recorded_at DESC, id DESC
        LIMIT %s
        """,
        (limit,),
    )
    return [
        {key: _wire(value) for key, value in row.items()}
        for row in rows
    ]


def read_open_livestream_period(db) -> dict | None:
    """The livestream period standing open, derived
    from the record at the asking (GR #3212, design
    statement 118): the one open row of
    ``livestream_periods`` — its id, its start, the
    route that set it — or None where no period
    stands open. The schema's one-open index bounds
    the read to at most one row. The start stands
    as the layer states it, a moment and not its
    wire text: the live read's carrying bound
    compares against it (the events at or after the
    open period's start), and no stored mode stands
    anywhere for a reader to consult instead — this
    derivation is the mode's whole standing."""
    rows = _dict_rows(
        db,
        """
        SELECT id, started_at, route
        FROM livestream_periods
        WHERE ended_at IS NULL
        """,
    )
    return rows[0] if rows else None


def read_generation(db) -> str | None:
    """The standing generation alone: the layer's latest
    movement moment as ISO text, or None while the layer
    carries no movement at all. The conditional read's
    whole query (GR #2420, slice 1) — the version token
    a reader holds, read without the state answer it
    versions. Since Step 6e (GR #2993) the token is the
    movement moment itself, derived at the asking from
    the movement tables' own stamps; no composition
    counter stands to read."""
    rows = _dict_rows(
        db,
        """
        SELECT GREATEST(
            (SELECT max(lower(sys_period)) FROM workers),
            (SELECT max(lower(sys_period)) FROM issues),
            (SELECT max(lower(sys_period)) FROM pull_requests),
            (SELECT max(GREATEST(started_at,
                                 COALESCE(finished_at, started_at)))
             FROM work_records),
            (SELECT max(entered_at) FROM wake_entries)
        ) AS moment
        """,
    )
    moment = rows[0]["moment"] if rows else None
    return _wire(moment) if moment is not None else None




def _status_iso(value) -> str | None:
    from datetime import datetime, timezone

    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
    text = str(value).strip()
    return text or None


def _status_row(record: dict, keys: tuple[str, ...]) -> dict:
    out = {}
    for key in keys:
        value = record.get(key)
        if key in {"opened_at", "closed_at", "merged_at",
                   "read_at"}:
            out[key] = _status_iso(value)
        elif key == "files":
            out[key] = [str(item) for item in (value or [])]
        elif key == "number":
            out[key] = int(value)
        else:
            out[key] = "" if value is None else value
    return out


class RepoStatusReadError(Exception):
    """The prepared views did not answer. The message is
    safe to print: it does not carry a connection string."""


def read_repo_status(db, repo: str) -> dict:
    """One repo's status records from the prepared views
    (rebuild Step 6d, GR #2992): the read the status
    packet's db mode consumes, composed here in the read
    layer where every other consumer's reads compose —
    it stood as its own route in a dedicated module
    (statusread, retired whole by this act) with its own
    connection and its own shaping over the same views.

    ``repo`` is ``owner/name``; ``db`` is the caller's
    held connection, as every read in this module takes.
    The result carries ``database`` (PostgreSQL's
    ``current_database()``) and ``read_at`` (the database
    clock), plus ``issues``, ``prs``, and ``documents``
    in the packet's standing shape. A view that does not
    answer raises :class:`RepoStatusReadError` with a
    fixed sentence: the database's own error text is not
    repeated, because a connection failure can carry the
    string that opened it."""
    owner, _, name = str(repo).partition("/")
    if not owner or not name or "/" in name:
        raise RepoStatusReadError(
            f"db read for {repo}: a repository is owner/name")
    try:
        info_rows = _dict_rows(
            db,
            "SELECT current_database() AS database, "
            "clock_timestamp() AS read_at")
        issues = _dict_rows(
            db,
            "SELECT number, title, state, opened_at, "
            "closed_at, body FROM standing_status_issues "
            "WHERE repo_owner = %s AND repo_name = %s "
            "ORDER BY number",
            (owner, name))
        prs = _dict_rows(
            db,
            "SELECT number, title, state, opened_at, "
            "merged_at, files FROM "
            "standing_status_pull_requests "
            "WHERE repo_owner = %s AND repo_name = %s "
            "ORDER BY number",
            (owner, name))
        documents = _dict_rows(
            db,
            "SELECT path, body, sha, read_at "
            "FROM standing_status_documents "
            "WHERE repo_owner = %s AND repo_name = %s "
            "ORDER BY path",
            (owner, name))
    except RepoStatusReadError:
        raise
    except Exception:
        raise RepoStatusReadError(
            f"db read for {repo}: the prepared views "
            "standing_status_issues, "
            "standing_status_pull_requests, and "
            "standing_status_documents did not answer"
        ) from None
    if not info_rows:
        raise RepoStatusReadError(
            f"db read for {repo}: the domain database did "
            "not name itself")
    info = info_rows[0]
    return {
        "database": str(info.get("database") or ""),
        "read_at": _status_iso(info.get("read_at")) or "",
        "issues": [
            _status_row(row, (
                "number", "title", "state", "opened_at",
                "closed_at", "body"))
            for row in issues
        ],
        "prs": [
            _status_row(row, (
                "number", "title", "state", "opened_at",
                "merged_at", "files"))
            for row in prs
        ],
        "documents": [
            _status_row(row, ("path", "body", "sha", "read_at"))
            for row in documents
        ],
    }
def read_series(db, now: float, window_seconds: float = 600.0) -> dict:
    """The samples series in the page's shape, read from
    the ``samples`` table (GR #1818, the truth pass): the
    sibling read with its own cadence — not a panel of
    the composed state, and no part of ``read_state``'s
    document. The serve's standing sampler writes one
    sample row per interval from the standing document
    (GR #2010; the figures the monitors state: the
    workers standing open and their desks — the
    standing set, GR #2008); a full state read notes
    its own sample beside it. This read answers the standing
    window's rows in the journal series' standing shape
    (``t0``, ``t1``, ``pts`` of ``t``/``desks``/
    ``workers``/``users``), striding past the bound so
    the read stays bounded however dense the reads
    stand. An empty window answers its frame: the
    window's span with no points in it."""
    rows = _dict_rows(
        db,
        """
        SELECT extract(epoch from at) AS at, desks, workers, users
        FROM samples
        WHERE at > to_timestamp(%s) AND at <= to_timestamp(%s)
        ORDER BY at, id
        """,
        (now - window_seconds, now),
    )
    pts = [
        {
            "t": float(row["at"]) * 1000.0,
            "desks": int(row["desks"] or 0),
            "workers": int(row["workers"] or 0),
            "users": int(row["users"] or 0),
        }
        for row in rows
    ]
    if len(pts) > _SERIES_MAX_POINTS:
        stride = -(-len(pts) // _SERIES_MAX_POINTS)
        bounded = pts[::stride]
        if bounded[-1] is not pts[-1]:
            bounded.append(pts[-1])
        pts = bounded
    return {
        "t0": pts[0]["t"] if pts else (now - window_seconds) * 1000.0,
        "t1": pts[-1]["t"] if pts else now * 1000.0,
        "pts": pts,
    }


def read_panel(db, panel: str) -> list[dict]:
    """One panel, read alone: since Step 6e (GR #2993)
    a panel IS its standing view, read live at the
    asking in its standing order. A panel the layer
    does not hold is a plain-words refusal, never an
    empty read."""
    panels = {
        name.removeprefix("presentation_"): (source, key)
        for name, source, key in PANELS
    }
    entry = panels.get(panel)
    if entry is None:
        raise ValueError(
            f"no panel stands named {panel!r} — the panels are "
            + ", ".join(PANEL_NAMES)
        )
    source, key = entry
    order = _PANEL_ORDERS.get(panel, key)
    return _dict_rows(db, f"SELECT * FROM {source} ORDER BY {order}")


def read_census(db) -> dict:
    """The census as a query: counts over the domain
    tables, composed in one SELECT of indexed
    aggregates — no maintained count stands anywhere
    in this layer, and no materialized count either:
    none has been measured hot, and the design names
    that exception where measurement names it. The
    worktree queue's counts read the standing entries
    view, not the base table (rebuild Step 6b,
    GR #2987): a private mark's take stands in no
    count here, as it stands in no other figure."""
    rows = _dict_rows(
        db,
        """
        SELECT jsonb_build_object(
            'workers', jsonb_build_object(
                'total', (SELECT count(*) FROM workers),
                'open', (SELECT count(*) FROM workers
                         WHERE standing = 'open'),
                'finished', (SELECT count(*) FROM workers
                             WHERE standing = 'finished'),
                'died', (SELECT count(*) FROM workers
                         WHERE standing = 'died')),
            'issues', jsonb_build_object(
                'total', (SELECT count(*) FROM issues),
                'open', (SELECT count(*) FROM issues
                         WHERE state = 'open'),
                'claimed', (SELECT count(*) FROM issues
                            WHERE claimed_by IS NOT NULL)),
            'pull_requests', jsonb_build_object(
                'total', (SELECT count(*) FROM pull_requests),
                'open', (SELECT count(*) FROM pull_requests
                         WHERE state = 'open'),
                'merged', (SELECT count(*) FROM pull_requests
                           WHERE state = 'merged')),
            'triggers', jsonb_build_object(
                'total', (SELECT count(*) FROM triggers),
                'failed_fires', (SELECT count(*) FROM trigger_fires)),
            'flag_stops', jsonb_build_object(
                'total', (SELECT count(*) FROM flag_stops),
                'open', (SELECT count(*) FROM flag_stops
                         WHERE cleared_at IS NULL)),
            'relay', jsonb_build_object(
                'total', (SELECT count(*) FROM relay_entries),
                'open', (SELECT count(*) FROM relay_entries
                         WHERE answered_at IS NULL),
                'parked', (SELECT count(*) FROM workers
                           WHERE direction_relay_id IS NOT NULL)),
            'figures', COALESCE((
                SELECT jsonb_object_agg(v.flag, v.hits)
                FROM standing_figures v), '{}'::jsonb),
            'resource_queue', COALESCE((
                SELECT jsonb_object_agg(s.state, s.n)
                FROM (SELECT state, count(*) AS n
                      FROM resource_queue GROUP BY state) s),
                '{}'::jsonb),
            'worktree_queue', COALESCE((
                SELECT jsonb_object_agg(s.state, s.n)
                FROM (SELECT state, count(*) AS n
                      FROM standing_worktree_entries
                      GROUP BY state) s),
                '{}'::jsonb),
            'samples', (SELECT count(*) FROM samples),
            'reconciler', jsonb_build_object(
                'corrections',
                    (SELECT count(*) FROM reconciler_corrections),
                'conditions', COALESCE((
                    SELECT jsonb_object_agg(s.condition, s.n)
                    FROM (SELECT condition, count(*) AS n
                          FROM standing_conditions
                          GROUP BY condition) s),
                    '{}'::jsonb))
        ) AS census
        """,
    )
    return rows[0]["census"]
