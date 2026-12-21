"""Standing rows for the page (GR #1656, #1658, #1663).

The events table stays the movements log. The page does not
fold that log on a read. An append projects the rows the
page paints — the worker, the desk, the item, the latest
firing, the census, the GPU channel — and ``/state`` reads
those rows. The GPU channel's rows live in ``gpustanding``
and call the fold's derivation.

The census is a single row, bumped by a trigger on insert,
so ``/health`` and ``/feed`` report the event total without
``SELECT COUNT(*) FROM events``. A journal opened over rows
the trigger never saw seeds that one row once, at open.
"""

from __future__ import annotations

import json
import time

from .gpustanding import ensure_gpu, project_gpu, read_gpu
from .statefold import (
    FIG_KIND_TYPES,
    HOUSE_DESKS,
    desk_for,
    desk_name,
    desk_style,
    item_ref,
    item_title,
    norm_type,
)


class _DB:
    def __init__(self, db, postgres: bool):
        self.db = db
        self.pg = postgres

    def q(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.pg else sql

    def exec(self, sql: str, params: tuple = ()):
        return self.db.execute(self.q(sql), params)

    def one(self, sql: str, params: tuple = ()):
        return self.exec(sql, params).fetchone()

    def all(self, sql: str, params: tuple = ()):
        return self.exec(sql, params).fetchall()


def _as_dict(event) -> dict:
    if isinstance(event, dict):
        return event
    return event.to_dict()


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
    if not postgres or migrate:
        c.exec(
            "CREATE INDEX IF NOT EXISTS events_by_type ON events(type)"
        )
        c.exec(
            "CREATE INDEX IF NOT EXISTS events_by_repo ON events(repo)"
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
    ensure_gpu(c)
    _ensure_census_trigger(c, migrate)
    _seed_census(c)
    db.commit()


def _ensure_census_trigger(c: _DB, migrate: bool = True) -> None:
    if c.pg:
        c.exec(
            """
            CREATE OR REPLACE FUNCTION journal_census_bump()
            RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                INSERT INTO journal_census
                    (id, events_total, head_seq, last_type, last_at)
                VALUES (1, 1, NEW.seq, '', NULL)
                ON CONFLICT (id) DO UPDATE SET
                    events_total = journal_census.events_total + 1,
                    head_seq = GREATEST(journal_census.head_seq, NEW.seq);
                RETURN NEW;
            END $$
            """
        )
        # The trigger's re-statement is a migration, not an
        # ensure (GR #1685): the DROP takes the events
        # table's exclusive lock, which any open reader
        # transaction blocks without bound, so it runs only
        # on the open's migration window. The function above
        # is replaced at every ensure — the trigger calls it
        # by name, and replacing it takes no lock on events.
        if migrate:
            c.exec("DROP TRIGGER IF EXISTS events_census_ins ON events")
            c.exec(
                """
                CREATE TRIGGER events_census_ins
                AFTER INSERT ON events
                FOR EACH ROW EXECUTE FUNCTION journal_census_bump()
                """
            )
        return
    c.exec(
        """
        CREATE TRIGGER IF NOT EXISTS events_census_ins
        AFTER INSERT ON events
        FOR EACH ROW
        BEGIN
            INSERT INTO journal_census
                (id, events_total, head_seq, last_type, last_at)
            VALUES (1, 1, NEW.seq, '', NULL)
            ON CONFLICT(id) DO UPDATE SET
                events_total = events_total + 1,
                head_seq = MAX(journal_census.head_seq, NEW.seq);
        END
        """
    )


def _seed_census(c: _DB) -> None:
    """One seed when the census row is absent.

    Opening a journal the trigger never counted reads the
    row count once, here, and stores it. A request does not.
    """
    row = c.one("SELECT id FROM journal_census WHERE id = 1")
    if row is not None:
        return
    counted = c.one("SELECT COUNT(*) FROM events")
    head = c.one("SELECT COALESCE(MAX(seq), 0) FROM events")
    c.exec(
        "INSERT INTO journal_census"
        " (id, events_total, head_seq, last_type, last_at)"
        " VALUES (1, ?, ?, '', NULL)",
        (int(counted[0]), int(head[0])),
    )


def census_total(db, *, postgres: bool) -> int:
    row = _DB(db, postgres).one(
        "SELECT events_total FROM journal_census WHERE id = 1"
    )
    return int(row[0]) if row else 0


def project(db, event, seq: int, *, postgres: bool) -> None:
    """Project one appended event onto the standing rows.

    The caller is inside the append's transaction. This does
    not commit and does not read the events log.
    """
    c = _DB(db, postgres)
    e = _as_dict(event)
    n = norm_type(e.get("type"))
    at = e.get("occurred_at")
    c.exec(
        "UPDATE journal_census SET last_type = ?, last_at = ? WHERE id = 1",
        (n, float(at) if isinstance(at, (int, float)) else None),
    )
    c.exec(
        "INSERT INTO standing_kinds (type, n) VALUES (?, 1)"
        " ON CONFLICT (type) DO UPDATE SET n = standing_kinds.n + 1",
        (n,),
    )
    ref = item_ref(e)
    desk = desk_for(e, ref)
    if not desk and e.get("worker"):
        desk = e.get("ingress") or ""
    if desk:
        desk = desk_name(desk)
    _project_item(c, e, ref, desk)
    if e.get("worker") and desk:
        _project_worker(c, e, n, desk, ref)
        if n in ("worker started", "worker finished", "worker departed"):
            c.exec(
                "INSERT INTO standing_desks (name, last_at) VALUES (?, ?)"
                " ON CONFLICT (name) DO UPDATE SET"
                " last_at = CASE WHEN standing_desks.last_at IS NULL"
                " OR excluded.last_at > standing_desks.last_at"
                " THEN excluded.last_at ELSE standing_desks.last_at END",
                (desk, at),
            )
    if n == "trigger fired":
        trig = (e.get("refs") or {}).get("trigger")
        if trig:
            c.exec(
                "INSERT INTO standing_triggers"
                " (tkey, repo, at, outcome, detail)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT (tkey, repo) DO UPDATE SET"
                " at = excluded.at, outcome = excluded.outcome,"
                " detail = excluded.detail",
                (
                    str(trig),
                    str(e.get("repo") or ""),
                    float(at or 0.0),
                    str((e.get("refs") or {}).get("outcome") or "delivered"),
                    str((e.get("refs") or {}).get("detail") or ""),
                ),
            )
    for i, types in enumerate(FIG_KIND_TYPES):
        if n in types and isinstance(at, (int, float)):
            c.exec(
                "INSERT INTO standing_figure_hits (at, kind) VALUES (?, ?)",
                (float(at), i),
            )
            break
    if isinstance(at, (int, float)):
        desks, workers = _population(c)
        c.exec(
            "INSERT INTO standing_samples (at, desks, workers, users)"
            " VALUES (?, ?, ?, 0)",
            (float(at), desks, workers),
        )
    project_gpu(c, e)


def _project_item(c: _DB, e: dict, ref: dict | None, desk: str | None) -> None:
    if ref is None:
        return
    title = item_title(e)
    line = str(e.get("line") or "")
    worker = str(e.get("worker") or "") or None
    existing = c.one(
        "SELECT title, line, worker, desk FROM standing_items WHERE ikey = ?",
        (ref["key"],),
    )
    if existing is None:
        c.exec(
            "INSERT INTO standing_items"
            " (ikey, repo, number, kind, url, title, desk, worker,"
            " line, work_type, work_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ref["key"], ref.get("repo") or "", ref.get("number"),
                ref.get("kind") or "", ref.get("url") or "", title,
                desk, worker, line, str(e.get("type") or ""),
                e.get("occurred_at"),
            ),
        )
        return
    c.exec(
        "UPDATE standing_items SET title = ?, line = ?,"
        " worker = ?, desk = ?, work_type = ?, work_at = ?,"
        " url = CASE WHEN ? != '' THEN ? ELSE url END"
        " WHERE ikey = ?",
        (
            title or existing[0],
            line or existing[1],
            worker or existing[2],
            desk or existing[3],
            str(e.get("type") or ""),
            e.get("occurred_at"),
            str(ref.get("url") or ""),
            str(ref.get("url") or ""),
            ref["key"],
        ),
    )


def _project_worker(c: _DB, e: dict, n: str, desk: str, ref: dict | None) -> None:
    name = str(e.get("worker"))
    key = desk + "|" + name
    item_key = ref["key"] if ref else None
    row = c.one(
        "SELECT open, line, activity, label, open_item, items, readonly"
        " FROM standing_workers WHERE wkey = ?",
        (key,),
    )
    items: list[str] = []
    open_flag = 0
    line = str(e.get("line") or "")
    activity = ""
    label = str(e.get("label") or "")
    open_item = item_key
    readonly = 0
    if row is not None:
        open_flag = int(row[0])
        line = line or str(row[1] or "")
        activity = str(row[2] or "")
        label = label or str(row[3] or "")
        open_item = item_key or row[4]
        try:
            items = list(json.loads(row[5] or "[]"))
        except (TypeError, ValueError):
            items = []
        readonly = int(row[6] or 0)
    if item_key and item_key not in items:
        items.append(item_key)
    if n == "worker started":
        open_flag = 1
        open_item = item_key or open_item
        readonly = 1 if (e.get("refs") or {}).get("readonly") else 0
    elif n in ("worker finished", "worker departed"):
        open_flag = 0
        open_item = None
    if n == "worker activity":
        summary = str(e.get("summary") or "").strip()
        if summary:
            activity = summary
    at = e.get("occurred_at")
    payload = (
        key, desk, name, open_flag, at, line, activity, label,
        open_item, json.dumps(items), readonly,
    )
    if row is None:
        c.exec(
            "INSERT INTO standing_workers"
            " (wkey, desk, name, open, last_at, line, activity, label,"
            " open_item, items, readonly)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            payload,
        )
        return
    c.exec(
        "UPDATE standing_workers SET desk = ?, name = ?, open = ?,"
        " last_at = ?, line = ?, activity = ?, label = ?,"
        " open_item = ?, items = ?, readonly = ? WHERE wkey = ?",
        payload[1:] + (key,),
    )


def _population(c: _DB) -> tuple[int, int]:
    desks = c.one("SELECT COUNT(*) FROM standing_desks")
    workers = c.one(
        "SELECT COUNT(*) FROM standing_workers WHERE open = 1"
    )
    return int(desks[0]), int(workers[0])


def read_record(db, *, postgres: bool, now: float | None = None) -> tuple[int, dict]:
    """The page's record from the standing rows. No events scan."""
    c = _DB(db, postgres)
    moment = time.time() if now is None else float(now)
    census = c.one(
        "SELECT events_total, head_seq, last_type, last_at"
        " FROM journal_census WHERE id = 1"
    )
    total = int(census[0]) if census else 0
    head = int(census[1]) if census else 0
    last_type = str(census[2] or "") if census else ""
    last_at = census[3] if census else None
    workers = {}
    by_desk: dict[str, list[str]] = {}
    for row in c.all(
        "SELECT wkey, desk, name, open, last_at, line, activity, label,"
        " open_item, items, readonly FROM standing_workers ORDER BY wkey"
    ):
        try:
            item_keys = list(json.loads(row[9] or "[]"))
        except (TypeError, ValueError):
            item_keys = []
        workers[row[0]] = {
            "key": row[0],
            "desk": row[1],
            "name": row[2],
            "shade": 58,
            "open": bool(row[3]),
            "jobHolder": False,
            "readonly": bool(row[10]),
            "runtimeDead": False,
            "runtimeSeen": False,
            "stale": False,
            "staleSince": None,
            "openItem": row[8],
            "statedPhase": "",
            "statedDoor": "",
            "lifecycles": {},
            "last": row[4],
            "items": item_keys,
            "face": {
                "label": row[7] or "",
                "line": row[5] or "",
                "activity": row[6] or "",
                "screen": "",
                "screenStatus": "",
                "screenAt": 0.0,
                "lastMove": row[4],
            },
            "scanRef": "",
            "sortStart": 0.0,
            "directPastStart": False,
        }
        by_desk.setdefault(row[1], []).append(row[0])
    desks = {}
    for name, last in c.all(
        "SELECT name, last_at FROM standing_desks ORDER BY name"
    ):
        desks[name] = {
            "name": name,
            "style": desk_style(name),
            "workers": by_desk.get(name, []),
            "last": last,
        }
    items = {}
    for row in c.all(
        "SELECT ikey, repo, number, kind, url, title, desk, worker,"
        " line, work_type, work_at FROM standing_items ORDER BY ikey"
    ):
        work = None
        if row[9]:
            work = {"type": row[9], "occurred_at": row[10]}
        items[row[0]] = {
            "key": row[0],
            "repo": row[1],
            "number": row[2],
            "kind": row[3],
            "url": row[4] or "",
            "title": row[5] or "",
            "latest": None,
            "workLatest": work,
            "prState": "",
            "desk": row[6],
            "worker": row[7],
            "line": row[8] or "",
            "lineSource": "",
            "jobStartedAt": None,
        }
    fired = [
        {
            "key": tkey,
            "repo": repo,
            "at": at,
            "outcome": outcome or "delivered",
            "detail": detail or "",
        }
        for tkey, repo, at, outcome, detail in c.all(
            "SELECT tkey, repo, at, outcome, detail"
            " FROM standing_triggers ORDER BY at"
        )
    ]
    kinds = [
        {"type": t, "count": int(n)}
        for t, n in c.all(
            "SELECT type, n FROM standing_kinds ORDER BY n DESC, type LIMIT 6"
        )
    ]
    open_workers = sum(1 for w in workers.values() if w["open"])
    record = {
        "items": items,
        "workers": workers,
        "desks": desks,
        "gpu": read_gpu(c),
        "triggers": {"fired": fired, "webhooks": {}, "reported": None},
        "counts": {
            "desks": len(desks),
            "workers": open_workers,
            "jobHolders": 0,
            "workersStale": 0,
        },
        "windowEvents": total,
        "journal": {
            "total": total,
            "window": total,
            "lastHour": 0,
            "latest": (
                {"type": last_type, "at": last_at} if last_type else None
            ),
            "kinds": kinds,
        },
        "figures": _figures(c, moment),
        "series": series(db, postgres=postgres),
    }
    return head, record


def _figures(c: _DB, now: float) -> dict:
    hour = [0] * len(FIG_KIND_TYPES)
    day = [0] * len(FIG_KIND_TYPES)
    for kind, n in c.all(
        "SELECT kind, COUNT(*) FROM standing_figure_hits"
        " WHERE at >= ? GROUP BY kind",
        (now - 86400.0,),
    ):
        idx = int(kind)
        if 0 <= idx < len(day):
            day[idx] = int(n)
    for kind, n in c.all(
        "SELECT kind, COUNT(*) FROM standing_figure_hits"
        " WHERE at >= ? GROUP BY kind",
        (now - 3600.0,),
    ):
        idx = int(kind)
        if 0 <= idx < len(hour):
            hour[idx] = int(n)
    return {
        "types": [list(types) for types in FIG_KIND_TYPES],
        "hour": hour,
        "day": day,
    }


def series(db, *, postgres: bool) -> dict:
    rows = _DB(db, postgres).all(
        "SELECT at, desks, workers, users FROM standing_samples"
        " ORDER BY at, id"
    )
    pts = [
        {
            "t": float(at) * 1000.0,
            "desks": int(desks),
            "workers": int(workers),
            "users": int(users),
        }
        for at, desks, workers, users in rows
    ]
    if not pts:
        return {"t0": 0.0, "t1": 0.0, "pts": []}
    return {"t0": pts[0]["t"], "t1": pts[-1]["t"], "pts": pts}


def counts_at(db, at: float, *, postgres: bool) -> dict:
    row = _DB(db, postgres).one(
        "SELECT desks, workers FROM standing_samples"
        " WHERE at <= ? ORDER BY at DESC, id DESC LIMIT 1",
        (float(at),),
    )
    if row is None:
        return {"desks": 0, "workers": 0}
    return {"desks": int(row[0]), "workers": int(row[1])}
