from __future__ import annotations
from .notify import NOTIFIED_TABLES, _NOTIFY_FUNCTION, _notify_trigger
from .panel_views_workers import _PANEL_VIEW_PART_0
from .panel_views_board import _PANEL_VIEW_PART_1
from .panel_views_work import _PANEL_VIEW_PART_2
from .panel_views_status import _PANEL_VIEW_PART_3
from .panel_views_verification import _PANEL_VIEW_PART_4
from .panel_views_page import _PANEL_VIEW_PART_5
from .panel_views_activity import _PANEL_VIEW_PART_6
from .panel_views_lane import _PANEL_VIEW_PART_7


_PANEL_VIEWS: tuple[tuple[str, str], ...] = _PANEL_VIEW_PART_0 + _PANEL_VIEW_PART_1 + _PANEL_VIEW_PART_2 + _PANEL_VIEW_PART_3 + _PANEL_VIEW_PART_4 + _PANEL_VIEW_PART_5 + _PANEL_VIEW_PART_6 + _PANEL_VIEW_PART_7


#: The one-read composition: the whole standing state
#: as one jsonb document, in one SELECT — the form the
#: Author directed in December, restored. The view
#: always stands exactly one row; its ``panel`` column
#: is the row's own key, the column the prepared
#: state's unique index stands on.
#:
#: The composition stands on the prepared panels
#: (GR #2551): each member aggregates its panel's
#: stored rows, never the panel's source view, so a
#: refresh of the composed state pays the document
#: build alone — the derivations stand in the panels,
#: computed once in the cycle that prepared them, and
#: the document is that cycle's generation whole,
#: every member at the one generation the refresh's
#: record names. The form this replaces composed
#: from the standing views themselves, and the state
#: panel's refresh re-derived every view in the
#: layer — the conditions derivation among them — a
#: second time in the same cycle: 6,432 ms of the
#: cycle's 13.1 s in GR #2420's closing census, for a
#: document the panels already held.
STANDING_STATE_VIEW = """CREATE OR REPLACE VIEW standing_state AS
SELECT 'state'::text AS panel,
    jsonb_build_object(
        'workers', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_workers v), '[]'::jsonb),
        'issues', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_issues v), '[]'::jsonb),
        'groupings', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_groupings v), '[]'::jsonb),
        'chains', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_chains v), '[]'::jsonb),
        'doors', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.door, v.desk_name)
            FROM presentation_doors v), '[]'::jsonb),
        'pull_requests', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_pull_requests v), '[]'::jsonb),
        'triggers', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_triggers v), '[]'::jsonb),
        'flag_stops', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_flag_stops v), '[]'::jsonb),
        'work_records', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.finished_at DESC, v.id DESC)
            FROM presentation_work_records v), '[]'::jsonb),
        'resources', jsonb_build_object(
            'queue', COALESCE((
                SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
                FROM presentation_resource_entries v), '[]'::jsonb),
            'worktrees', COALESCE((
                SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
                FROM presentation_worktree_entries v), '[]'::jsonb)),
        'figures', COALESCE((
            SELECT jsonb_object_agg(v.flag, v.hits)
            FROM presentation_figures v), '{}'::jsonb),
        'relations', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_relations v), '[]'::jsonb),
        'conditions', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.condition, v."table", v.row_id)
            FROM presentation_conditions v), '[]'::jsonb),
        'corrections', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.corrected_at DESC, v.id DESC)
            FROM presentation_corrections v), '[]'::jsonb),
        'relay_entries', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_relay_entries v), '[]'::jsonb),
        'wake_entries', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM presentation_wake_entries v), '[]'::jsonb),
        'surface_observations', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.worker)
            FROM presentation_surface_observations v), '[]'::jsonb)
    ) AS state"""


_REFRESH_TABLE = """CREATE TABLE IF NOT EXISTS presentation_refreshes (
    generation BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    refreshed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    keys TEXT[] NOT NULL DEFAULT '{}',
    form TEXT NOT NULL DEFAULT ''
)"""


#: The retired public document's table (GR #2420,
#: slice 3; retired by GR #2776): the maintained
#: projection the refresh composed in Python. Under
#: the ViewModel principle the page's views bind the
#: layer's own views, and no composed document stands
#: — the apply drops the table where it stands, so
#: the crossing leaves no second generation behind.
_DROP_PUBLIC_STATE_TABLE = (
    "DROP TABLE IF EXISTS presentation_public_state"
)


#: The layer's privacy marks record (GR #2580): the
#: marked set as the layer's own data — one row per
#: repo the derivation read, with its privacy and the
#: derivation's read moment. The derivation replaces
#: it whole at each derivation, in the marks file's
#: own form (every repo read stands on it; only the
#: private entries censor), and every composer reads
#: it at compose time, so the public document's
#: censorship is the layer's, never the composing
#: serve's own standing. A plain table beside the
#: public document's: its content is the derivation's
#: act, not a view's.
_MARKS_TABLE = """CREATE TABLE IF NOT EXISTS presentation_privacy_marks (
    repo TEXT PRIMARY KEY,
    private BOOLEAN NOT NULL,
    read_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
)"""


#: The prepared state's panels: the materialized
#: view's name, the view it prepares, and the column
#: its unique index stands on — the index a concurrent
#: refresh requires, on a real column of the view.
#: The order is the order a cycle refreshes in: a
#: panel's consumers stand after it — the
#: observations panel before the workers panel,
#: whose source view stands on it (GR #2551, the
#: workers leg); the movements panel before the
#: conditions panel, whose arms stand on it
#: (GR #2617); and the composed state last over
#: all, as its dependency has always stood.
PANELS: tuple[tuple[str, str, str], ...] = (
    ("presentation_surface_observations",
     "standing_surface_observations", "worker"),
    # The workers panel prepares the current set
    # (GR #1843), not the whole by-id composition:
    # its name stands in the standing form while its
    # source is the current-set view above.
    ("presentation_workers", "standing_current_workers", "id"),
) + tuple(
    (f"presentation_{name.removeprefix('standing_')}", name, key)
    for name, key in (
        ("standing_issues", "id"),
        ("standing_groupings", "id"),
        ("standing_chains", "id"),
        ("standing_doors", "door, desk_name"),
        ("standing_orders", "id"),
        ("standing_pull_requests", "id"),
        ("standing_triggers", "id"),
        ("standing_flag_stops", "id"),
        ("standing_work_records", "id"),
        ("standing_resource_entries", "id"),
        ("standing_worktree_entries", "id"),
        ("standing_figures", "flag"),
        ("standing_relations", "id"),
        # The movements panel (GR #2617): the
        # movements derivation prepared, standing
        # before the conditions panel whose arms
        # read it — every worker stands in it, as
        # in its source view, the finished and
        # died among them.
        ("standing_worker_movements", "worker_id"),
        ("standing_conditions", 'condition, "table", row_id'),
        ("standing_corrections", "id"),
        ("standing_relay_entries", "id"),
        ("standing_wake_entries", "id"),
    )
) + (("presentation_state", "standing_state", "panel"),)


#: Panel names a surface asks for, in standing order.
PANEL_NAMES: tuple[str, ...] = tuple(
    name.removeprefix("presentation_") for name, _, _ in PANELS
)


#: The one panel whose standing order is not its key:
#: the key stands under the prepared state's unique
#: index, but the panel reads newest finish first —
#: the order its view carries and the composed
#: document's member aggregates in.
_PANEL_ORDERS: dict[str, str] = {
    "work_records": "finished_at DESC, id DESC",
    "corrections": "corrected_at DESC, id DESC",
}


def _matview(name: str, source: str, key: str) -> str:
    return (
        f"CREATE MATERIALIZED VIEW IF NOT EXISTS {name} "
        f"AS SELECT * FROM {source} WITH DATA;\n"
        f"CREATE UNIQUE INDEX IF NOT EXISTS {name}_key "
        f"ON {name} ({key})"
    )


#: Prepared panels whose source view's shape a build
#: has changed since the panel first stood (GR #1821):
#: the workers panel gains the relay flag's columns,
#: appended at its view's end as a standing view's
#: replacement requires, and the composed document
#: gains the relay member. GR #1843 changes two more:
#: the workers panel's source becomes the current-set
#: view, and the issues view gains the holder's desk
#: column at its end, so the issues panel re-states
#: with it. GR #2184 changes one more: the wake
#: entries view gains the derived consumer column at
#: its end, so the wake entries panel re-states with
#: it. A materialized view stands as first built
#: — it has no OR REPLACE form, and a refresh
#: recomputes its own stored query — so a build that
#: changes a panel view's shape re-states that
#: panel's prepared form in the same act, by name:
#: in the read layer's acts the drop and the create
#: stand together in the panel's own act, so the
#: panel is never absent to a reader while it
#: rebuilds. On a fresh database the drops are
#: no-ops; on a standing one they are the shape
#: change's whole adoption act, and the refresh that
#: follows any write rebuilds the data the drop let
#: go.
_RESTATE_PANELS: tuple[str, ...] = (
    "presentation_workers",
    "presentation_issues",
    "presentation_wake_entries",
    "presentation_state",
)


def _panel_act(name: str, source: str, key: str) -> tuple[str, ...]:
    """One prepared panel's act: the panel's build,
    with its restate drop standing beside it where
    the panel is one a build has reshaped
    (:data:`_RESTATE_PANELS`). The drop carries the
    cascade (GR #2551): the one-read composition
    stands on the panels, so a panel's drop takes
    the composition and its prepared panel down with
    it — both stand later in the acts' order than
    every panel, and the diff rebuilds each it finds
    absent, so the layer reads whole again at the
    apply's close, as the struck-view form proved
    (GR #2258)."""
    if name in _RESTATE_PANELS:
        return (
            f"DROP MATERIALIZED VIEW IF EXISTS {name} CASCADE",
            _matview(name, source, key),
        )
    return (_matview(name, source, key),)


#: The views that stand on a prepared panel, in
#: two tiers (GR #2551, the workers leg; GR
#: #2617): the current set reads the prepared
#: observations panel, so its act stands after
#: that panel's act; the doors axis and the
#: conditions view stand on the prepared workers
#: and movements panels, so their acts stand
#: after those panels' acts — as the
#: composition's act stands after the panels it
#: reads.
_PANEL_STANDING_VIEWS: tuple[str, ...] = (
    "standing_current_workers",
)

_PANEL_STANDING_VIEWS_ON_PREPARED: tuple[str, ...] = (
    "standing_doors",
    "standing_conditions",
)


#: The panels whose builds read a view of the
#: second tier: their acts stand after those
#: views' acts — behind the panels the views
#: themselves stand on, one tier further down.
_PANELS_BEHIND_STANDING_VIEWS: tuple[str, ...] = (
    "presentation_doors",
    "presentation_conditions",
)


#: The page's binding views (GR #2776): each
#: stands on a prepared panel, so their acts stand
#: after every panel's act — behind the panels the
#: bindings read, which is every tier above — and
#: before the one-read composition, whose member
#: set they do not join: the composition is the
#: signed read's prepared state, and the bindings
#: are the page's, read live at the page's read.
_PAGE_BINDING_VIEWS: tuple[str, ...] = (
    "standing_scene_workers",
    "standing_worker_extent",
    "standing_board_issues",
    "standing_board_pull_requests",
    "standing_open_flag_stops",
    "standing_queue_lanes",
    "standing_work_window",
    "standing_condition_kinds",
    "standing_conditions_window",
    "standing_correction_kinds",
    "standing_corrections_window",
    "standing_flow_window",
)


#: The read layer's acts, in standing order: the
#: notification machinery, the refresh's record,
#: the panel views — the current set standing
#: after the observations panel it reads, the
#: doors axis and the conditions view standing
#: after the workers and movements panels they
#: read, in their own acts, and the doors and
#: conditions panels behind them — the prepared
#: panels one per act, the one-read composition
#: standing on them, and the composition's own
#: panel last — each statement its own act. A
#: view's place is
#: its dependency's (GR #2551): a view that reads
#: a panel stands after the panel, on a fresh
#: database as on a standing one, as the
#: composition's place has always stood after the
#: panels'. The statements are
#: idempotent re-statements, as the schema's own
#: are — a materialized view stands as first built
#: (it has no OR REPLACE form), its definition the
#: view it prepares, which re-states; a panel a
#: build reshapes is dropped and rebuilt by name,
#: in its act.
#:
#: The acts are the lock shape (GR #1889): the
#: application commits each act before the next
#: begins, so no transaction holds one statement's
#: locks while asking for the next's. The form this
#: replaces — every statement in one transaction,
#: committed once at the end — held an exclusive
#: lock on every relation it touched across the
#: prepared panels' builds, which on a populated
#: corpus are the minutes; the serve's standing
#: refresher, refreshing one panel, holds that
#: panel's source in share while its next panel's
#: refresh waits on a view the application already
#: replaced inside its uncommitted transaction, and
#: the two lock orders crossed — the database chose
#: the application, twice, on the full re-pull's
#: runs against the live database (GR #1889's
#: specimens). In the acts' form a reader waiting on
#: the act in flight holds nothing the act waits on,
#: and the crossing has no second order to form.
READ_ACTS: tuple[tuple[str, ...], ...] = (
    ((_NOTIFY_FUNCTION,),)
    + tuple((_notify_trigger(table),) for table in NOTIFIED_TABLES)
    + ((_REFRESH_TABLE, _DROP_PUBLIC_STATE_TABLE, _MARKS_TABLE),)
    + tuple(
        (sql,)
        for name, sql in _PANEL_VIEWS
        if name not in _PANEL_STANDING_VIEWS
        and name not in _PANEL_STANDING_VIEWS_ON_PREPARED
        and name not in _PAGE_BINDING_VIEWS
    )
    + tuple(
        _panel_act(name, source, key)
        for name, source, key in PANELS
        if name == "presentation_surface_observations"
    )
    + tuple(
        (sql,)
        for name, sql in _PANEL_VIEWS
        if name in _PANEL_STANDING_VIEWS
    )
    + tuple(
        _panel_act(name, source, key)
        for name, source, key in PANELS
        if name not in (
            "presentation_state",
            "presentation_surface_observations",
        )
        and name not in _PANELS_BEHIND_STANDING_VIEWS
    )
    + tuple(
        (sql,)
        for name, sql in _PANEL_VIEWS
        if name in _PANEL_STANDING_VIEWS_ON_PREPARED
    )
    + tuple(
        _panel_act(name, source, key)
        for name, source, key in PANELS
        if name in _PANELS_BEHIND_STANDING_VIEWS
    )
    + tuple(
        (sql,)
        for name, sql in _PANEL_VIEWS
        if name in _PAGE_BINDING_VIEWS
    )
    + ((STANDING_STATE_VIEW,),)
    + tuple(
        _panel_act(name, source, key)
        for name, source, key in PANELS
        if name == "presentation_state"
    )
)


#: The read layer's statements, flattened from its
#: acts in standing order — the set a reader counts;
#: the application executes the acts, not this list.
READ_STATEMENTS: tuple[str, ...] = tuple(
    statement for act in READ_ACTS for statement in act
)
