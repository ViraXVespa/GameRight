from __future__ import annotations
from ..gpustanding import ensure_gpu, project_gpu, read_gpu
from ..statefold import (
    FIG_KIND_TYPES,
    HOUSE_DESKS,
    STALE_AGE_SECONDS,
    TRACKED_FIRING_OUTCOMES,
    desk_for,
    desk_name,
    desk_style,
    item_ref,
    item_title,
    norm_type,
    type_class,
)
from .vocabulary import _DB
from .schema import _ensure_census_trigger, _seed_census


def ensure(db, *, postgres: bool, migrate: bool = True) -> None:
    """Stand the census, the page's rows, and the event indexes.

    ``migrate`` carries the Postgres open's word on whether
    its one-time migrations may run (GR #1685): the events
    indexes and the census trigger's re-statement take locks
    on the events table an open reader blocks, so a standing
    deployment's ordinary open runs with ``migrate`` false
    and skips them — the caller's schema-form check has
    already read them standing. The SQLite store's open
    passes the default: its lock world carries no such wait,
    and its trigger branch never drops."""
    c = _DB(db, postgres)
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS journal_census (
            id INTEGER PRIMARY KEY,
            events_total INTEGER NOT NULL DEFAULT 0,
            head_seq INTEGER NOT NULL DEFAULT 0,
            last_type TEXT NOT NULL DEFAULT '',
            last_at REAL
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_workers (
            wkey TEXT PRIMARY KEY,
            desk TEXT NOT NULL,
            name TEXT NOT NULL,
            open INTEGER NOT NULL DEFAULT 0,
            last_at REAL,
            line TEXT NOT NULL DEFAULT '',
            activity TEXT NOT NULL DEFAULT '',
            label TEXT NOT NULL DEFAULT '',
            open_item TEXT,
            items TEXT NOT NULL DEFAULT '[]',
            readonly INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_flag_stops (
            wkey TEXT PRIMARY KEY,
            species TEXT NOT NULL DEFAULT '',
            act TEXT NOT NULL DEFAULT '',
            tree TEXT NOT NULL DEFAULT '',
            at REAL
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_claims (
            repo TEXT NOT NULL,
            number INTEGER NOT NULL,
            worker TEXT NOT NULL,
            desk TEXT NOT NULL DEFAULT '',
            door TEXT NOT NULL DEFAULT '',
            taken_at REAL,
            taken_seq INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (repo, number)
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_worktrees (
            repo TEXT NOT NULL,
            path TEXT NOT NULL,
            branch TEXT NOT NULL DEFAULT '',
            worker TEXT NOT NULL DEFAULT '',
            desk TEXT NOT NULL DEFAULT '',
            door TEXT NOT NULL DEFAULT '',
            base TEXT NOT NULL DEFAULT '',
            prepared_at REAL,
            assigned_at REAL,
            expires_at REAL,
            seq INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (repo, path)
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_items (
            ikey TEXT PRIMARY KEY,
            repo TEXT NOT NULL DEFAULT '',
            number INTEGER,
            kind TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            desk TEXT,
            worker TEXT,
            line TEXT NOT NULL DEFAULT '',
            work_type TEXT NOT NULL DEFAULT '',
            work_at REAL
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_desks (
            name TEXT PRIMARY KEY,
            last_at REAL
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_triggers (
            tkey TEXT NOT NULL,
            repo TEXT NOT NULL DEFAULT '',
            at REAL NOT NULL,
            outcome TEXT NOT NULL DEFAULT '',
            detail TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (tkey, repo)
        )
        """
    )
    if postgres:
        c.exec(
            """
            CREATE TABLE IF NOT EXISTS standing_samples (
                id BIGSERIAL PRIMARY KEY,
                at DOUBLE PRECISION NOT NULL,
                desks INTEGER NOT NULL,
                workers INTEGER NOT NULL,
                users INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        c.exec(
            """
            CREATE TABLE IF NOT EXISTS standing_figure_hits (
                id BIGSERIAL PRIMARY KEY,
                at DOUBLE PRECISION NOT NULL,
                kind INTEGER NOT NULL
            )
            """
        )
    else:
        c.exec(
            """
            CREATE TABLE IF NOT EXISTS standing_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                at REAL NOT NULL,
                desks INTEGER NOT NULL,
                workers INTEGER NOT NULL,
                users INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        c.exec(
            """
            CREATE TABLE IF NOT EXISTS standing_figure_hits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                at REAL NOT NULL,
                kind INTEGER NOT NULL
            )
            """
        )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_kinds (
            type TEXT PRIMARY KEY,
            n INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    c.exec(
        """
        CREATE TABLE IF NOT EXISTS standing_prime (
            id INTEGER PRIMARY KEY,
            primed_through INTEGER NOT NULL DEFAULT 0,
            primed_at REAL
        )
        """
    )
    if not postgres or migrate:
        c.exec(
            "CREATE INDEX IF NOT EXISTS events_by_type ON events(type)"
        )
        c.exec(
            "CREATE INDEX IF NOT EXISTS events_by_repo ON events(repo)"
        )
        # The read's hour (GR #1690): the journal panel's
        # lastHour counts the log's trailing hour off this
        # index, one bounded statement — the panel's figure
        # is derived, never a scan and never a constant.
        c.exec(
            "CREATE INDEX IF NOT EXISTS events_by_occurred"
            " ON events(occurred_at)"
        )
    c.exec(
        "CREATE INDEX IF NOT EXISTS standing_figure_hits_at "
        "ON standing_figure_hits(at)"
    )
    c.exec(
        "CREATE INDEX IF NOT EXISTS standing_samples_at "
        "ON standing_samples(at)"
    )
    for name in HOUSE_DESKS:
        c.exec(
            "INSERT INTO standing_desks (name, last_at) VALUES (?, NULL)"
            " ON CONFLICT (name) DO NOTHING",
            (name,),
        )
    # The receipts rule's relic clear (GR #1728): rows the
    # old writing projected for successful firings stand
    # under no rule now — the projection writes failures
    # only, and a success row would otherwise stand until
    # its trigger's next failure superseded it. The rows
    # are derived state, not history: the journal's events
    # stand untouched, and an open under the rule clears
    # the relics it finds. Idempotent — under the rule the
    # sweep finds nothing.
    c.exec(
        "DELETE FROM standing_triggers"
        " WHERE outcome NOT IN ('refused', 'failed')"
    )
    ensure_gpu(c)
    _ensure_census_trigger(c, migrate)
    _seed_census(c)
    db.commit()
