from __future__ import annotations
from .notify import NOTIFIED_TABLES, _NOTIFY_FUNCTION, _notify_trigger
from .panel_views_workers import _PANEL_VIEW_PART_0
from .panel_views_board import _PANEL_VIEW_PART_1
from .panel_views_work import _PANEL_VIEW_PART_2
from .panel_views_status import _PANEL_VIEW_PART_3
from .panel_views_verification import _PANEL_VIEW_PART_4


_PANEL_VIEWS: tuple[tuple[str, str], ...] = _PANEL_VIEW_PART_0 + _PANEL_VIEW_PART_1 + _PANEL_VIEW_PART_2 + _PANEL_VIEW_PART_3 + _PANEL_VIEW_PART_4


#: The one-read composition: the whole standing state
#: as one jsonb document, in one SELECT — the form the
#: Author directed in December, restored. The view
#: always stands exactly one row; its ``panel`` column
#: is the row's own key, the column the prepared
#: state's unique index stands on.
STANDING_STATE_VIEW = """CREATE OR REPLACE VIEW standing_state AS
SELECT 'state'::text AS panel,
    jsonb_build_object(
        'workers', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_current_workers v), '[]'::jsonb),
        'issues', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_issues v), '[]'::jsonb),
        'groupings', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_groupings v), '[]'::jsonb),
        'pull_requests', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_pull_requests v), '[]'::jsonb),
        'triggers', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_triggers v), '[]'::jsonb),
        'flag_stops', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_flag_stops v), '[]'::jsonb),
        'work_records', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.finished_at DESC, v.id DESC)
            FROM standing_work_records v), '[]'::jsonb),
        'resources', jsonb_build_object(
            'queue', COALESCE((
                SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
                FROM standing_resource_entries v), '[]'::jsonb),
            'worktrees', COALESCE((
                SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
                FROM standing_worktree_entries v), '[]'::jsonb)),
        'figures', COALESCE((
            SELECT jsonb_object_agg(v.flag, v.hits)
            FROM standing_figures v), '{}'::jsonb),
        'relations', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_relations v), '[]'::jsonb),
        'conditions', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.condition, v."table", v.row_id)
            FROM standing_conditions v), '[]'::jsonb),
        'corrections', COALESCE((
            SELECT jsonb_agg(row_to_json(v)
                             ORDER BY v.corrected_at DESC, v.id DESC)
            FROM standing_corrections v), '[]'::jsonb),
        'relay_entries', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_relay_entries v), '[]'::jsonb),
        'wake_entries', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.id)
            FROM standing_wake_entries v), '[]'::jsonb),
        'surface_observations', COALESCE((
            SELECT jsonb_agg(row_to_json(v) ORDER BY v.worker)
            FROM standing_surface_observations v), '[]'::jsonb)
    ) AS state"""


_REFRESH_TABLE = """CREATE TABLE IF NOT EXISTS presentation_refreshes (
    generation BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    refreshed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    keys TEXT[] NOT NULL DEFAULT '{}',
    form TEXT NOT NULL DEFAULT ''
)"""


#: The public document's table (GR #2420, slice 3):
#: the maintained projection — one row, keyed as the
#: composed state's row is keyed, holding the public
#: document the refresh composed from the standing
#: document, and the generation it was composed from.
#: A plain table, not a materialized view: its content
#: is composed in Python (the projection and the marks
#: pass are Python forms), and the refresh maintains
#: it in its own cycle — the maintained-projection
#: form the course's research names, the outbox
#: pattern turned inward. The serve's public read is
#: this row and a send.
_PUBLIC_STATE_TABLE = """CREATE TABLE IF NOT EXISTS presentation_public_state (
    panel TEXT PRIMARY KEY,
    generation BIGINT NOT NULL,
    document JSONB NOT NULL,
    composed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
)"""


#: The prepared state's panels: the materialized
#: view's name, the view it prepares, and the column
#: its unique index stands on — the index a concurrent
#: refresh requires, on a real column of the view.
PANELS: tuple[tuple[str, str, str], ...] = (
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
        ("standing_orders", "id"),
        ("standing_pull_requests", "id"),
        ("standing_triggers", "id"),
        ("standing_flag_stops", "id"),
        ("standing_work_records", "id"),
        ("standing_resource_entries", "id"),
        ("standing_worktree_entries", "id"),
        ("standing_figures", "flag"),
        ("standing_relations", "id"),
        ("standing_conditions", 'condition, "table", row_id'),
        ("standing_corrections", "id"),
        ("standing_relay_entries", "id"),
        ("standing_wake_entries", "id"),
        ("standing_surface_observations", "worker"),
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


#: The read layer's acts, in standing order: the
#: notification machinery, the panel views, the
#: one-read composition, the refresh's record — each
#: statement its own act — and the prepared state
#: built over the composition, one panel per act, a
#: shape-changed panel's drop standing in its own
#: act beside its rebuild (:data:`_RESTATE_PANELS`).
#: The statements are idempotent re-statements, as
#: the schema's own are — a materialized view stands
#: as first built (it has no OR REPLACE form), its
#: definition the view it prepares, which re-states;
#: a panel a build reshapes is dropped and rebuilt
#: by name, in its act.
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
    + ((_REFRESH_TABLE, _PUBLIC_STATE_TABLE),)
    + tuple((sql,) for _, sql in _PANEL_VIEWS)
    + ((STANDING_STATE_VIEW,),)
    + tuple(
        (
            (
                f"DROP MATERIALIZED VIEW IF EXISTS {name}",
                _matview(name, source, key),
            )
            if name in _RESTATE_PANELS
            else (_matview(name, source, key),)
        )
        for name, source, key in PANELS
    )
)


#: The read layer's statements, flattened from its
#: acts in standing order — the set a reader counts;
#: the application executes the acts, not this list.
READ_STATEMENTS: tuple[str, ...] = tuple(
    statement for act in READ_ACTS for statement in act
)
