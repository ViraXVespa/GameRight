"""Standing rows for the page (GR #1656, #1658, #1663).

The events table stays the movements log. The page does not
fold that log on a read. An append projects the rows the
page paints — the worker, the desk, the item, the latest
firing, the census, the GPU channel — and ``/state`` reads
those rows. The GPU channel's rows live in ``gpustanding``
and call the fold's derivation. A trigger's row is its
latest *failed* firing (GR #1728, the receipts rule): a
successful firing's receipt projects no row and stands in
the log as history.

The census is a single row, bumped by a trigger on insert,
so ``/health`` and ``/feed`` report the event total without
``SELECT COUNT(*) FROM events``. A journal opened over rows
the trigger never saw seeds that one row once, at open.

The rows themselves prime the same way (GR #1690). A
journal whose standing rows were never derived from its
log — the deployment this build first shipped to, whose
rows began empty over a full log at the switch; any fresh
deployment; any loss of the derived tables — paints an
empty house until new movements accumulate, and a worker
whose next movement is its finish never appears at all.
The open that finds the log standing with no prime record
derives the rows from the log once, in the append path's
own projected form, and writes the record; an open over a
primed journal performs no replay. The prime is the one
derivation's own past tense: the journal is the only
source, and the rows are its projection, at append or at
prime, never a second fold's.

The claim rows stand among them (GR #1729, claiming.py):
a worker's start on an issue effects its claim in the
append's transaction, and its closing movements release
it — claiming as a derivation of the journal, where the
typed claims ledger used to stand beside it.

The worktree rows stand among them the same way
(GR #1731, worktreepool.py): the pool's assignment
acts append their movements, and the projection
derives each tree's standing — free, or held by the
worker its assignment named, under its lease — so the
pool's state is read from rows, never from git's
registry live.
"""

from __future__ import annotations

import dataclasses
import json
import time

from . import claiming, worktreepool
from .envelope import Event, UnknownSchema
from .gpustanding import ensure_gpu, project_gpu, read_gpu
from .statefold import (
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

#: The series read's bound (GR #1690): the samples stand one
#: per appended event, and the read that returns them whole
#: grows with the journal — the deployment's read crossed
#: 400,000 points and a ~30 MB body. The read strides its
#: points to at most this many, first and last kept: the
#: chart's shape stands, the body is bounded.
SERIES_MAX_POINTS = 1440

#: The worker-silence measure's bound (GR #1690): the
#: journal panel carries how long worker traffic has been
#: silent, read off the standing rows — the latest worker
#: movement against the log's own head. Silence past this
#: bound, while the journal itself still moves, is the
#: named state ``workerSilent``: an absence read off the
#: one source, not inferred per consumer.
WORKER_SILENCE_SECONDS = 1800.0

#: One prime chunk's events (GR #1690): the replay commits
#: per chunk, so an interrupted prime leaves a self-
#: consistent prefix standing and its resume re-derives
#: whole — the record is written only by a completed prime.
PRIME_CHUNK = 10000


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


def primed(db, *, postgres: bool) -> bool:
    """Whether a completed prime's record stands (GR #1690).

    The record is the prime's only word: written in the
    completing chunk's commit, it says the standing rows
    were derived from the log whole, through the seq it
    names. Its absence over a standing log is the unprimed
    state, whatever rows happen to stand.
    """
    row = _DB(db, postgres).one(
        "SELECT id FROM standing_prime WHERE id = 1"
    )
    return row is not None


def needs_prime(db, *, postgres: bool) -> bool:
    """Whether the open owes this journal its prime: a log
    standing (the census head past zero) with no completed
    prime's record. A journal born empty owes none — its
    rows accrue from birth, and its open writes the record
    at zero instead (see :func:`prime`)."""
    if primed(db, postgres=postgres):
        return False
    census = _DB(db, postgres).one(
        "SELECT head_seq FROM journal_census WHERE id = 1"
    )
    return bool(census and int(census[0]) > 0)


def prime(db, *, postgres: bool) -> dict:
    """Derive the standing rows from the log, once (GR #1690).

    The replay is the append path's own derivation —
    :func:`project`, in seq order, over the whole log — so
    a primed journal's rows are the rows its appends would
    have built, by construction, not a second fold's. The
    derived tables clear first; the census row's totals are
    the trigger's and are not touched (its last-type and
    last-at reset, and the replay rewrites them per event,
    ending at the head's). Commits land per chunk, so an
    interrupted prime leaves a self-consistent prefix; the
    completion record writes only in the final chunk's
    commit, so an interrupted prime's next open re-derives
    whole rather than trusting the prefix. Envelopes the
    journal's own reads dead-letter are skipped on the
    same terms and counted. A journal born empty primes
    trivially: no replay, the record at zero.
    """
    c = _DB(db, postgres)
    for tbl in (
        "standing_workers", "standing_items", "standing_triggers",
        "standing_kinds", "standing_samples",
        "standing_figure_hits", "standing_gpu",
        "standing_flag_stops", "standing_claims",
        "standing_worktrees",
    ):
        c.exec(f"DELETE FROM {tbl}")
    c.exec("UPDATE standing_desks SET last_at = NULL")
    c.exec(
        "UPDATE journal_census SET last_type = '', last_at = NULL"
        " WHERE id = 1"
    )
    db.commit()
    dead = 0
    done = 0
    last = 0
    while True:
        rows = c.all(
            "SELECT seq, envelope FROM events"
            " WHERE seq > ? AND seq <= ? ORDER BY seq",
            (last, last + PRIME_CHUNK),
        )
        if not rows:
            break
        for seq, envelope_text in rows:
            last = int(seq)
            try:
                ev = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError):
                dead += 1
                continue
            project(db, ev, int(seq), postgres=postgres)
            done += 1
        db.commit()
    c.exec(
        "INSERT INTO standing_prime (id, primed_through, primed_at)"
        " VALUES (1, ?, ?)"
        " ON CONFLICT (id) DO UPDATE SET"
        " primed_through = excluded.primed_through,"
        " primed_at = excluded.primed_at",
        (last, time.time()),
    )
    db.commit()
    return {"events": done, "dead": dead, "primed_through": last}


def project(db, event, seq: int, *, postgres: bool) -> list:
    """Project one appended event onto the standing rows.

    The caller is inside the append's transaction. This does
    not commit and does not read the events log.

    Returns the claim changes the event effected (GR #1729,
    claiming.py): the append's caller owes each change its
    SQL notification — pg_notify on a Postgres journal,
    the in-process listeners on a SQLite one — once the
    transaction commits. Every other projection is silent
    in this respect; the list is empty for an event that
    moved no claim.
    """
    c = _DB(db, postgres)
    e = _as_dict(event)
    n = norm_type(e.get("type"))
    claim_changes: list = []
    change = claiming.claim_change(e)
    if change is not None and claiming.apply_change(c, change, seq):
        claim_changes.append(dataclasses.replace(change, seq=int(seq)))
    pool_movement = worktreepool.pool_change(e)
    if pool_movement is not None:
        worktreepool.apply_pool_change(c, pool_movement, seq)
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
        outcome = str((e.get("refs") or {}).get("outcome")
                      or "delivered")
        # The receipts rule (GR #1728): the standing row is
        # the tracked population — the failed firings. A
        # successful firing's receipt (delivered, quiet,
        # latched, or one naming no outcome) projects no
        # row: it stands in the log as history, and the
        # trigger's standing row keeps its last failure.
        if trig and outcome in TRACKED_FIRING_OUTCOMES:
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
                    outcome,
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
    return claim_changes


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
    # The flag stop (GR #1693): the stop stands as its own
    # row beside the worker's — the species, the act blocked,
    # the tree, the moment — and stands until the state's own
    # closing movements: the clearance event, the worker's
    # finish or departure, or a fresh start (the resumption a
    # re-seating's start itself proves). A second stop over a
    # standing one replaces it: the row names the stop the
    # seat stands under now.
    if n == "worker flag stopped":
        refs = e.get("refs") or {}
        c.exec(
            "INSERT INTO standing_flag_stops"
            " (wkey, species, act, tree, at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (wkey) DO UPDATE SET"
            " species = excluded.species, act = excluded.act,"
            " tree = excluded.tree, at = excluded.at",
            (
                key,
                str(refs.get("species") or ""),
                str(refs.get("act_blocked") or ""),
                str(refs.get("tree") or ""),
                e.get("occurred_at"),
            ),
        )
    elif n in (
        "worker flag cleared", "worker finished",
        "worker departed", "worker started",
    ):
        c.exec(
            "DELETE FROM standing_flag_stops WHERE wkey = ?",
            (key,),
        )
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


def read_claims(db, *, postgres: bool) -> list[dict]:
    """Every standing claim the derivation holds (GR #1729):
    one dict per held issue — repo, number, worker, desk,
    door, taken_at, taken_seq — read off the projection's
    rows, never a fold of the log. The serve's composed
    claims read and the journals' own standing_claims
    stand on this."""
    return claiming.read_claims(_DB(db, postgres))


def read_worktrees(db, *, postgres: bool) -> list[dict]:
    """Every standing worktree the pool's derivation
    holds (GR #1731): one dict per tree — repo, path,
    branch, the holding worker where one stands, its
    desk and door, its base, and its lease's moments —
    read off the projection's rows, never a fold of
    the log and never git's registry."""
    return worktreepool.read_pool(_DB(db, postgres))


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
    # The flag stops (GR #1693), read off their own rows:
    # a stopped seat's record carries its stop — the species,
    # the act blocked, the tree, the moment — in the fold's
    # own shape, so the two derivations of the one record
    # state the stop identically.
    flag_stops = {
        r[0]: {"species": r[1], "act": r[2], "tree": r[3], "at": r[4]}
        for r in c.all(
            "SELECT wkey, species, act, tree, at"
            " FROM standing_flag_stops"
        )
    }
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
            "flagStop": flag_stops.get(row[0]),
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
    gpu = read_gpu(c)
    # The record's derivations (GR #1690): the figures the
    # fold computed and this build read as constants — the
    # journal's trailing hour, the job holders, the stale
    # aging — derived here from the rows and the log's own
    # head, in the fold's own rules (statefold's counts and
    # _apply_stale, journal_evidence's hour). The corpus
    # head is the log's latest movement, as the fold reads
    # it: the figures are functions of the record's
    # contents, the same in every form that builds the
    # record over the same log.
    head_row = c.one("SELECT MAX(occurred_at) FROM events")
    head_at = (
        float(head_row[0])
        if head_row and head_row[0] is not None else None
    )
    last_hour = 0
    if head_at is not None:
        row = c.one(
            "SELECT COUNT(*) FROM events WHERE occurred_at >= ?",
            (head_at - 3600.0,),
        )
        last_hour = int(row[0]) if row else 0
    gpu_jobs = gpu.get("jobs") or {}
    for w in workers.values():
        if not w["open"] or w["desk"] in HOUSE_DESKS:
            continue
        # The fold's job holder: an open worker standing
        # on a job item, under no house desk — machinery,
        # whose standing is the chain's. The job item
        # stands on the channel's own job set where the
        # channel carries it, else on its latest movement
        # not being terminal (statefold._job_item_stands).
        keys = list(w["items"])
        if w["openItem"] and w["openItem"] not in keys:
            keys.append(w["openItem"])
        for key in keys:
            item = items.get(key)
            if item is None or item["kind"] != "job":
                continue
            job_key = key[4:] if key.startswith("job:") else key
            job = gpu_jobs.get(job_key)
            if job is not None:
                stands = job.get("status") in ("queued", "running")
            else:
                work = item.get("workLatest") or {}
                stands = type_class(work.get("type")) != "terminal"
            if stands:
                w["jobHolder"] = True
                break
    stale_count = 0
    for w in workers.values():
        if not w["open"] or w["jobHolder"] or w["last"] is None:
            continue
        if w["flagStop"]:
            # A stopped worker never ages stale (GR #1693):
            # its silence is the named state on its record,
            # not an absence — the stop explains it, and the
            # stale figure counts only the unexplained.
            continue
        # The fold's stale aging, the silent clause: the
        # standing record carries no runtime sighting, so
        # an open worker whose last movement stands more
        # than the stale age behind the corpus head is
        # stale, with staleSince its last movement.
        if head_at is not None and (
            head_at - float(w["last"]) > STALE_AGE_SECONDS
        ):
            w["stale"] = True
            w["staleSince"] = w["last"]
            stale_count += 1
    # The worker-silence measure (GR #1690): worker
    # traffic's latest movement, read off the standing
    # rows, against the log's own head — and the named
    # silent state, which stands only while the journal
    # itself still moves (its latest movement inside the
    # same bound): an absence read off the one source.
    worker_last = max(
        (float(w["last"]) for w in workers.values()
         if w["last"] is not None),
        default=None,
    )
    silent_seconds = (
        head_at - worker_last
        if head_at is not None and worker_last is not None else None
    )
    journal_fresh = (
        head_at is not None and last_at is not None
        and head_at - float(last_at) <= WORKER_SILENCE_SECONDS
    )
    worker_silent = bool(journal_fresh and (
        worker_last is None
        or (silent_seconds is not None
            and silent_seconds > WORKER_SILENCE_SECONDS)
    ))
    record = {
        "items": items,
        "workers": workers,
        "desks": desks,
        "gpu": gpu,
        "triggers": {"fired": fired, "webhooks": {}, "reported": None},
        "counts": {
            "desks": len(desks),
            "workers": sum(
                1 for w in workers.values()
                if w["open"] and not w["jobHolder"] and not w["stale"]
                and not w["flagStop"]
            ),
            "jobHolders": sum(
                1 for w in workers.values()
                if w["open"] and w["jobHolder"]
            ),
            "workersStale": stale_count,
            # The flag-stop figure (GR #1693): the stopped
            # stand counted as what they are — not working,
            # not vanished — beside the running figure, in
            # the fold's own form (_apply_flag_stops).
            "workersFlagStopped": sum(
                1 for w in workers.values()
                if w["open"] and not w["jobHolder"] and w["flagStop"]
            ),
        },
        "windowEvents": total,
        "journal": {
            "total": total,
            "window": total,
            "lastHour": last_hour,
            "latest": (
                {"type": last_type, "at": last_at} if last_type else None
            ),
            "kinds": kinds,
            "workerLastAt": worker_last,
            "workerSilentSeconds": silent_seconds,
            "workerSilent": worker_silent,
        },
        "figures": _figures(c, moment),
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
    """The samples series in the page's shape. The series
    is not part of the state composition (GR #1690, the
    Author's ruling: a state read carries current state
    only) — it answers behind its own route, and past
    SERIES_MAX_POINTS the points stride, so that read
    stays bounded however long the history stands."""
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
    if len(pts) > SERIES_MAX_POINTS:
        # The bound (GR #1690): stride the points to the
        # cap, first and last kept — the chart's shape
        # stands over the whole span, and the read's body
        # stops growing with the journal.
        stride = -(-len(pts) // SERIES_MAX_POINTS)
        bounded = pts[::stride]
        if bounded[-1] is not pts[-1]:
            bounded.append(pts[-1])
        pts = bounded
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
