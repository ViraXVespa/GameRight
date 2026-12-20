"""The Postgres journal store (GR #1091): the journal's optional
server backend.

The store is a setup choice, denominated where the deployment
declares its journal (``deployment.json``'s ``journal`` entry, or
the ``--journal`` argument): a path names the settled SQLite
store (or the JSONL store); a ``postgres://`` DSN names this one.
**SQLite stands as the default.**

This backend's reason to exist is push. SQLite consumers poll
(the tailer, the pollers, the page's reads — unchanged under that
backend); a Postgres append NOTIFYs on the journal's channel, and
a consumer LISTENs (``subscribe``) instead of polling — the
SqlDependency shape in Postgres's native form, adopted rather
than emulated. The NOTIFY payload is denominated here: a compact
JSON object naming the appended row — ``seq``, ``event_id``,
``type`` — so a woken consumer reads from the seq it holds.

The contract is the journal interface, whole: append-only, the
chain hash over the previous row's chain and the event's canonical
envelope (the same ``_chain`` the other stores use, so a history
verifies identically under either backend), append idempotent on
the dedupe key. The #983 discipline carries over: dedupe check,
chain-head re-read and insert in one transaction, appends
serialized across processes by a transaction-scoped advisory
lock. The driver is psycopg 3, an optional dependency (the
package's ``postgres`` extra): this module imports without it,
and opening the store without it names the cure.

The store keeps its subscribers' witness (GR #1584).
Subscribing records the subscription in the store's own
registry — the listening backend's pid and start moment, the
address and port the server holds for it, the identity the
subscriber declared — and a subscription that ends in order
marks its row stood-down as it closes. A row still standing
whose backend no longer stands is a departure candidate,
verified two ways (no stand-down mark; no finishing route
for the client in the journal) and journaled by the store
itself as ``worker.departed``, through the append path —
departures.py states the form. Postgres forgets a backend
the moment it disconnects; the registry is how the store
remembers who was listening, so a vanished subscriber is a
record the derivations read, not an absence they age.

The store supervises its own connection (GR #1535). The main
connection is a process-lifetime object, and a server-side loss
— the database restarted, the backend terminated — left every
operation raising on a connection that would never answer
again while the process holding it stood live and its
restart-on-failure supervision saw nothing to restart: the
2026-12-20 specimen hung 47 minutes in exactly that shape. An
operation that meets a lost connection now hands it to a
recovery standing inside a stated bound
(``RECOVERY_BOUND_SECONDS``): re-establishment retries on a
bounded backoff until a fresh connection answers a probe, and
the operation retries on it. The bound exhausted, the store
latches the connection lost and refuses every operation with
the reason named — and a serve standing on the store reads
that state (``connection_fatal``) and ends, so the
deployment's supervision can do its one job. The state reads
(``_state_connection``) hold no standing connection — each
opens its own — and never needed the cure.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass

from . import stateview
from .envelope import Event, UnknownSchema
from .journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)

#: The channel appends NOTIFY on — one channel per journal.
NOTIFY_CHANNEL = "gameright_journal"

#: The advisory lock serializing appends to one journal, held for
#: the append transaction only (the #983 cure, in Postgres form).
APPEND_LOCK_KEY = 0x47524A4E  # "GRJN"

#: The connection supervision's stated bound (GR #1535): a lost
#: connection the store cannot re-establish within this span of
#: its first failure ends recovery — the store declares the
#: connection lost, and a serve standing on the store ends with
#: it, so the deployment's restart-on-failure supervision can
#: do its one job. Inside the bound, re-establishment retries
#: on the bounded backoff below.
RECOVERY_BOUND_SECONDS = 120.0

#: The backoff's shape: the first retry waits this long, each
#: later wait doubles, and no wait exceeds the cap — and no
#: wait runs past the bound.
RECOVERY_BACKOFF_START = 0.5
RECOVERY_BACKOFF_CAP = 15.0

#: One re-establishment attempt's own bound: a connect that
#: cannot answer inside it is a failed attempt, not a wait.
RECOVERY_CONNECT_TIMEOUT = 5


class JournalConnectionLost(RuntimeError):
    """The journal's connection was lost and could not be
    re-established inside its stated bound (GR #1535). Raised
    by every store operation once the bound is exhausted: the
    store's answer is a refusal with the reason named, never a
    silent hang — and the serve standing on the store reads
    the same state through ``connection_fatal`` and ends, so
    its supervision restarts it."""

#: The viewer samples as the jsonb the state functions read:
#: the standing samples from a floor (%s), in noted order.
_SAMPLES_JSON_SQL = (
    "(SELECT coalesce(jsonb_agg(jsonb_build_object("
    "'at', at, 'viewers', viewers) ORDER BY id), '[]'::jsonb) "
    "FROM viewer_samples WHERE at >= %s)"
)


@dataclass
class AppendNotice:
    """One NOTIFY payload, parsed: the appended row's identity."""

    seq: int
    event_id: str
    type: str


def _driver():
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - the extra is the cure
        raise RuntimeError(
            "the Postgres journal backend needs the psycopg driver — install "
            "the postgres extra: pip install 'gameright-signal[postgres]'"
        ) from exc
    return psycopg


class PostgresJournal:
    """The optional server store: the journal contract over
    Postgres, with NOTIFY/LISTEN push on append."""

    def __init__(self, dsn: str):
        psycopg = _driver()
        self._dsn = dsn
        self._unique_violation = psycopg.errors.UniqueViolation
        # The lost-connection error class (GR #1535): the
        # driver's word for a connection that no longer answers
        # — closed by the server, refused, or used after close.
        self._conn_errors = (psycopg.OperationalError, psycopg.InterfaceError)
        self._lock = threading.Lock()
        # The connection supervision's state (GR #1535): the
        # standing outage's first moment and the fatal latch,
        # under their own lock — the health path reads them
        # without waiting on the journal lock a recovery in
        # flight is holding. The last answered count rides
        # along, for the recovering health answer to state as
        # what it is: the last the store answered, not the
        # present.
        self._conn_lock = threading.Lock()
        self._outage_since: float | None = None
        self._fatal = False
        self._last_count: int | None = None
        self._db = psycopg.connect(dsn)
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                seq BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                event_id TEXT NOT NULL UNIQUE,
                dedupe_key TEXT NOT NULL,
                type TEXT NOT NULL,
                occurred_at DOUBLE PRECISION NOT NULL,
                observed_at DOUBLE PRECISION NOT NULL,
                provenance TEXT NOT NULL,
                repo TEXT NOT NULL,
                envelope TEXT NOT NULL,
                chain TEXT NOT NULL
            )
            """
        )
        self._db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS events_dedupe ON events(dedupe_key)"
        )
        # The subscribers' registry (GR #1584): one row per
        # subscription taken through subscribe() — the
        # listening backend's identity and facts, its
        # declared client and desk, and its ending once one
        # stands (a stand-down the subscriber marked itself,
        # a departure the store journaled, or a grace the
        # journal route verified). Rows are never deleted:
        # the registry is the store's record of who listened
        # and how each session ended.
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS subscriptions (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                client TEXT NOT NULL DEFAULT '',
                desk TEXT NOT NULL DEFAULT '',
                backend_pid INTEGER NOT NULL,
                backend_start DOUBLE PRECISION NOT NULL DEFAULT 0,
                client_addr TEXT NOT NULL DEFAULT '',
                client_port INTEGER NOT NULL DEFAULT 0,
                subscribed_at DOUBLE PRECISION NOT NULL,
                ended_at DOUBLE PRECISION,
                ending TEXT NOT NULL DEFAULT '',
                departed_seq BIGINT
            )
            """
        )
        # The state view's schema (GR #1260): versioned with
        # the package, applied at open — every statement is
        # idempotent, so an open against a standing deployment
        # re-states the current build's form.
        for statement in stateview.SCHEMA_STATEMENTS:
            self._db.execute(statement)
        self._db.commit()
        self._frontier = ChainFrontier()

    # -- the connection supervision (GR #1535) -------------
    # The main connection's life, supervised by the store
    # itself: an operation that meets a lost connection hands
    # it to the recovery below, and the health answer and the
    # serve read the standing state without the journal lock.

    def connection_state(self) -> tuple[str, float | None]:
        """The store connection's standing: ``("ok", None)``;
        ``("recovering", since)`` while a re-establishment
        stands inside its bound, ``since`` the outage's first
        moment; ``("lost", since)`` once the bound is
        exhausted."""
        with self._conn_lock:
            if self._fatal:
                return "lost", self._outage_since
            if self._outage_since is not None:
                return "recovering", self._outage_since
            return "ok", None

    def connection_fatal(self) -> bool:
        """True once recovery's bound is exhausted: the serve
        standing on this store ends on this word, so its
        restart-on-failure supervision fires."""
        with self._conn_lock:
            return self._fatal

    def _lost_error(self) -> JournalConnectionLost:
        return JournalConnectionLost(
            "the journal connection was lost and could not be "
            f"re-established inside its {RECOVERY_BOUND_SECONDS:.0f}s "
            "bound (GR #1535)")

    def _reconnect_locked(self) -> None:
        """Re-establish the store connection, inside its
        stated bound. Called with the journal lock held, from
        the operation that found the connection lost: attempts
        retry on the bounded backoff until a fresh connection
        answers a probe, and the fresh connection takes the
        lost one's place. The bound exhausted, the store
        latches fatal and raises JournalConnectionLost."""
        psycopg = _driver()
        with self._conn_lock:
            if self._outage_since is None:
                self._outage_since = time.time()
            since = self._outage_since
        delay = RECOVERY_BACKOFF_START
        while True:
            fresh = None
            try:
                fresh = psycopg.connect(
                    self._dsn, connect_timeout=RECOVERY_CONNECT_TIMEOUT)
                fresh.execute("SELECT 1")
            except self._conn_errors:
                if fresh is not None:
                    try:
                        fresh.close()
                    except Exception:
                        pass
                elapsed = time.time() - since
                if elapsed >= RECOVERY_BOUND_SECONDS:
                    with self._conn_lock:
                        self._fatal = True
                    raise self._lost_error()
                time.sleep(min(delay, RECOVERY_BOUND_SECONDS - elapsed))
                delay = min(delay * 2, RECOVERY_BACKOFF_CAP)
                continue
            old, self._db = self._db, fresh
            try:
                old.close()
            except Exception:
                pass  # the lost connection's close is a courtesy
            with self._conn_lock:
                self._outage_since = None
            return

    def _run(self, operation):
        """Run one main-connection operation under the journal
        lock, through the connection's supervision: an
        operation that finds the connection lost hands it to
        the recovery, then retries once on the fresh
        connection — a retry is safe on this interface (reads
        are reads; the append's dedupe discipline reads a
        commit that landed before the loss as the duplicate
        it is). Every other failure is the operation's own
        and propagates as it always has. Once the store
        stands fatal, every operation refuses with the
        reason named."""
        with self._lock:
            if self.connection_fatal():
                raise self._lost_error()
            try:
                return operation(self._db)
            except self._conn_errors:
                self._reconnect_locked()
                return operation(self._db)

    def append(self, event: Event) -> AppendResult:
        return self._run(lambda db: self._append_once(db, event))

    def _append_once(self, db, event: Event) -> AppendResult:
        try:
            db.execute("SELECT pg_advisory_xact_lock(%s)", (APPEND_LOCK_KEY,))
            existing = db.execute(
                "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
            ).fetchone()
            if existing is not None:
                db.commit()
                return AppendResult(int(existing[0]), False)
            head = db.execute(
                "SELECT chain FROM events ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            chain = _chain(head[0] if head else GENESIS, event)
            seq = db.execute(
                "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
                " observed_at, provenance, repo, envelope, chain)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING seq",
                (
                    event.event_id,
                    event.dedupe_key,
                    event.type,
                    event.occurred_at,
                    event.observed_at,
                    event.provenance,
                    event.repo,
                    event.canonical(),
                    chain,
                ),
            ).fetchone()[0]
            # NOTIFY is delivered when the transaction commits,
            # so issuing it here wakes listeners exactly when
            # the row becomes readable.
            payload = json.dumps(
                {"seq": int(seq), "event_id": event.event_id, "type": event.type},
                sort_keys=True, separators=(",", ":"),
            )
            db.execute("SELECT pg_notify(%s, %s)", (NOTIFY_CHANNEL, payload))
            db.commit()
        except self._unique_violation:
            # A writer outside the advisory discipline won the
            # dedupe key: a duplicate, reported — never a raise.
            db.rollback()
            existing = db.execute(
                "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
            ).fetchone()
            if existing is not None:
                return AppendResult(int(existing[0]), False)
            raise
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass  # a lost connection has nothing to roll back;
                # the recovery reads the original failure
            raise
        return AppendResult(int(seq), True)

    def _rows(self, db, sql: str, params: tuple = ()) -> ReadResult:
        result = ReadResult()
        for seq, envelope_text in db.execute(sql, params):
            try:
                result.events.append((seq, Event.from_dict(json.loads(envelope_text))))
            except (UnknownSchema, ValueError, TypeError) as exc:
                result.dead_letters.append((seq, f"{type(exc).__name__}: {exc}"))
        return result

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        sql = "SELECT seq, envelope FROM events WHERE seq >= %s ORDER BY seq"
        params: tuple = (from_seq,)
        if limit is not None:
            sql += " LIMIT %s"
            params = (from_seq, limit)
        return self._run(lambda db: self._rows(db, sql, params))

    def tail(self, n: int = 50) -> ReadResult:
        result = self._run(lambda db: self._rows(
            db, "SELECT seq, envelope FROM events ORDER BY seq DESC LIMIT %s", (n,)
        ))
        result.events.reverse()
        return result

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        """The serving route's read — the same widening tail-page
        walk as the settled store's (SqliteJournal.read_window)."""
        n = page
        while True:
            result = self.tail(n)
            if len(result.events) < n or not result.events:
                break
            if min(ev.occurred_at for _, ev in result.events) <= since:
                break
            n *= 2
        result.events = [(s, ev) for s, ev in result.events if ev.occurred_at >= since]
        return result

    def count(self) -> int:
        n = self._run(lambda db: int(
            db.execute("SELECT COUNT(*) FROM events").fetchone()[0]))
        self._last_count = n
        return n

    def verify(self) -> VerifyResult:
        rows = self._run(lambda db: db.execute(
            "SELECT seq, envelope, chain FROM events ORDER BY seq"
        ).fetchall())
        prev = GENESIS
        for seq, envelope_text, chain in rows:
            try:
                event = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError) as exc:
                return VerifyResult(False, seq - 1, seq, f"unreadable row: {exc}")
            if _chain(prev, event) != chain:
                return VerifyResult(False, seq - 1, seq, "chain hash mismatch — history altered or reordered")
            prev = chain
        return VerifyResult(True, len(rows), None, "chain intact")

    def _chain_rows(self, after_seq: int, limit: int) -> list:
        """The frontier's bounded fetch (GR #1346): the stored
        rows after ``after_seq``, at most ``limit`` of them, in
        seq order — fetched under the journal lock like every
        read on this connection; the walk runs outside it."""
        return self._run(lambda db: db.execute(
            "SELECT seq, envelope, chain FROM events WHERE seq > %s"
            " ORDER BY seq LIMIT %s",
            (after_seq, limit),
        ).fetchall())

    def advance_verification(self, max_rows: int) -> int:
        """Move the chain frontier forward over at most
        ``max_rows`` unverified rows (GR #1346); returns how
        many rows it moved over."""
        if not self._frontier.ok:
            return 0
        rows = self._chain_rows(self._frontier.through, max_rows)
        return self._frontier.advance_rows(rows)

    def health(self) -> HealthResult:
        """The health answer's facts (GR #1346): the count is
        the bounded probe — a store that cannot answer it does
        not answer health either, and the raise says so — and
        the chain's standing is the frontier's, advanced by at
        most HEALTH_ADVANCE_BUDGET rows on this call.

        Under the connection supervision (GR #1535) the answer
        also states the connection's standing. A recovery in
        flight on another path is answered from the state
        itself, without the journal lock the recovery holds:
        recovering, with its bound and the outage's elapsed
        span, is a state — the count is the last the store
        answered and the chain's standing the frontier's as it
        stands, neither attested current, and ``chain_ok``
        stands false because the store cannot attest it now.
        A connection declared lost raises, as a store that
        cannot answer its probe does."""
        state, since = self.connection_state()
        if state == "lost":
            raise self._lost_error()
        if state == "recovering":
            elapsed = time.time() - (since if since is not None else time.time())
            result = self._frontier.result(self._last_count or 0)
            result.chain_ok = False
            result.store_state = "recovering"
            result.store_detail = (
                "the journal connection is lost; recovery inside its "
                f"{RECOVERY_BOUND_SECONDS:.0f}s bound, {elapsed:.0f}s elapsed — "
                "the count is the last the store answered")
            return result
        events = self.count()
        self.advance_verification(HEALTH_ADVANCE_BUDGET)
        return self._frontier.result(events)

    # -- the state view (GR #1260, the SQL-view form) --------
    # The standing state the page consumes is computed at the
    # journal, as the signal_state view (stateview.py): one
    # query returning the state whole at the journal's head,
    # so the endpoint's first call stands the page complete.
    # The schema is versioned with the package and applied at
    # open (apply_state_schema, called from __init__).
    #
    # The state reads run on their own connections, never
    # the journal's (GR #1300): a state computation at the
    # live journal's scale runs for seconds, and on the
    # shared connection under the journal lock it held every
    # other path — /health, /feed, appends — silent behind
    # it. A fresh connection per read stages its own staged
    # derivations (the stage is session state) and answers
    # independently; the lock keeps only the append path
    # and the plain reads, whose statements are short.

    def _state_connection(self):
        """A fresh connection for one state read (GR #1300),
        autocommitting: the read is one statement, and the
        staged derivations it stands up are its own session's,
        dropped with the connection."""
        psycopg = _driver()
        return psycopg.connect(self._dsn, autocommit=True)

    def state_record(self, now: float) -> tuple[int, dict]:
        """The standing state at the journal's head, computed
        by the view's own function in one statement — the head
        and the record it stands at, one snapshot — read to
        the serve's moment (``now``, the publisher's clock,
        the same clock the fold reads to). The signal_state
        view states the same record at the database's own
        moment for a direct reader."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT h.latest, signal_record(h.latest, %s, %s, "
                + _SAMPLES_JSON_SQL + ") "
                "FROM (SELECT max(seq) AS latest FROM events) h",
                (now - 86400.0, now, now - 86400.0 - 3600.0),
            ).fetchone()
        if row is None or row[0] is None:
            return 0, {}
        return int(row[0]), row[1] or {}

    def state_initial(self) -> tuple[int, dict, float]:
        """The bounded initial record as last refreshed
        (GR #1354): the cache row alone — one indexed read,
        sized by the present, never by the journal. An
        unrefreshed cache reads as no record; the caller
        refreshes once and reads again."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT seq, record, computed_at "
                "FROM signal_initial_cache WHERE id = 1"
            ).fetchone()
        if row is None:
            return 0, {}, 0.0
        return int(row[0]), row[1] or {}, float(row[2])

    def refresh_initial(self, now: float) -> int:
        """Recompute the bounded initial record at the
        journal's head and store it (GR #1354): the whole
        record's one computation, bounded by the view's own
        derivation in the same statement — the pump's act,
        on the append cadence, never a reader's."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_refresh_initial(h.latest, %s, %s, "
                + _SAMPLES_JSON_SQL + ") "
                "FROM (SELECT max(seq) AS latest FROM events) h",
                (now - 86400.0, now, now - 86400.0 - 3600.0),
            ).fetchone()
        return int(row[0]) if row and row[0] is not None else 0

    def state_subjects(self, max_seq: int, since: float) -> dict:
        """The subjects standing at a cursor sequence over
        the window from ``since`` — the patch's other side."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_subjects(%s, %s)", (max_seq, since)
            ).fetchone()
        return row[0] or {}

    def state_window_first_seq(self, since: float) -> int | None:
        """The oldest sequence inside the window from
        ``since`` — the patch's reset test reads it."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT min(seq) FROM events WHERE occurred_at >= %s",
                (since,),
            ).fetchone()
        return int(row[0]) if row and row[0] is not None else None

    def state_long_series(self, max_seq: int, since: float,
                          now: float, floor: float) -> dict:
        """The expansion's series: the standing window as
        computed points, the viewer samples read from the
        journal's own table."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_long_series(%s, %s, %s, "
                + _SAMPLES_JSON_SQL + ")",
                (max_seq, since, now, floor),
            ).fetchone()
        return row[0] or {}

    def state_counts_at(self, max_seq: int, since: float, at: float,
                        floor: float) -> dict:
        """The scrub's exact read: the counts as they stood
        at one moment."""
        with self._state_connection() as db:
            row = db.execute(
                "SELECT signal_counts_at(%s, %s, %s, "
                + _SAMPLES_JSON_SQL + ")",
                (max_seq, since, at, floor),
            ).fetchone()
        return row[0] or {}

    def note_viewer_sample(self, at: float, viewers: int,
                           floor: float) -> None:
        """Note one read's viewer count in the journal, and
        prune the samples older than the floor — the list
        prune of the publisher's memory form, at the table."""
        def note(db):
            db.execute(
                "INSERT INTO viewer_samples (at, viewers) VALUES (%s, %s)",
                (at, viewers),
            )
            db.execute(
                "DELETE FROM viewer_samples WHERE at < %s", (floor,)
            )
            db.commit()
        self._run(note)

    def state_samples(self, floor: float) -> list:
        """The standing viewer samples from the floor, in
        the order they were noted."""
        with self._state_connection() as db:
            rows = db.execute(
                "SELECT at, viewers FROM viewer_samples "
                "WHERE at >= %s ORDER BY id",
                (floor,),
            ).fetchall()
        return [(float(at), int(viewers)) for at, viewers in rows]

    # -- the subscribers' registry (GR #1584) -------------
    # The store's witness of its own subscriptions: the
    # registry rows are written on registry connections
    # (short, autocommitting — the state reads' precedent),
    # never on the listening connection, which does no other
    # work, and never on the main connection under its lock.

    def _registry_connection(self):
        """A fresh connection for one registry act,
        autocommitting: the registry's rows are the store's
        witness, written at the act's own moment."""
        psycopg = _driver()
        return psycopg.connect(self._dsn, autocommit=True)

    def _register_subscription(self, listen_conn, client: str,
                               desk: str) -> int:
        """Record one subscription in the registry: the
        listening backend's pid (its own word), and the
        address, port, and start moment the server's
        activity holds for that pid — the facts a later
        noting verifies the backend's standing against.
        Returns the registry row's id."""
        pid = int(listen_conn.execute(
            "SELECT pg_backend_pid()").fetchone()[0])
        with self._registry_connection() as db:
            row = db.execute(
                "SELECT client_addr::text, client_port,"
                " extract(epoch from backend_start)"
                " FROM pg_stat_activity WHERE pid = %s",
                (pid,),
            ).fetchone()
            addr, port, started = row if row else ("", 0, 0.0)
            sub_id = db.execute(
                "INSERT INTO subscriptions (client, desk, backend_pid,"
                " backend_start, client_addr, client_port, subscribed_at)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (client, desk, pid, float(started or 0.0),
                 str(addr or ""), int(port or 0), time.time()),
            ).fetchone()[0]
        return int(sub_id)

    def _end_subscription(self, sub_id: int, ending: str,
                          at: float, departed_seq: int | None = None) -> None:
        """Close one registry row with its ending: how the
        session ended, and — for a departure — the journal
        sequence of the entry that names it."""
        with self._registry_connection() as db:
            db.execute(
                "UPDATE subscriptions SET ended_at = %s, ending = %s,"
                " departed_seq = %s WHERE id = %s AND ended_at IS NULL",
                (float(at), ending, departed_seq, int(sub_id)),
            )

    def pending_departures(self, now: float):
        """The noting's derivation, read and computed,
        appended nowhere: the verified departures standing
        (each a registry row and its entry) and the rows the
        journal route verifies graceful. The registry and
        the server's activity are read on a registry
        connection; the journal route's finishes are read
        through the store's own window read, from the
        earliest standing subscription's moment."""
        from . import departures as dep

        with self._registry_connection() as db:
            rows = db.execute(
                "SELECT id, client, desk, backend_pid, backend_start,"
                " client_addr, client_port, subscribed_at"
                " FROM subscriptions WHERE ended_at IS NULL ORDER BY id"
            ).fetchall()
            live = {
                (int(pid), float(started))
                for pid, started in db.execute(
                    "SELECT pid, extract(epoch from backend_start)"
                    " FROM pg_stat_activity"
                ).fetchall()
            }
        subs = [
            {"id": int(r[0]), "client": r[1], "desk": r[2],
             "backend_pid": int(r[3]), "backend_start": float(r[4]),
             "client_addr": r[5], "client_port": int(r[6]),
             "subscribed_at": float(r[7])}
            for r in rows
        ]
        if not subs:
            return dep.DeparturePass()
        since = min(s["subscribed_at"] for s in subs)
        finished_at: dict[str, float] = {}
        for _seq, event in self.read_window(since).events:
            if event.type == dep.FINISHED and event.worker:
                if event.occurred_at > finished_at.get(event.worker, 0.0):
                    finished_at[event.worker] = event.occurred_at
        return dep.derive_departures(subs, live, finished_at, now)

    def note_departures(self, now: float) -> list:
        """The store journals its departed subscribers
        (GR #1584): each verified departure is appended
        through the store's own append path — chain,
        dedupe, NOTIFY, so the entry wakes the chain's
        listeners by the chain's own mechanism — and its
        registry row closes as departed, naming the
        entry's sequence. A row the journal route verified
        graceful closes as graceful, no entry written.
        Returns the appended departure events."""
        pending = self.pending_departures(now)
        appended: list[Event] = []
        for row, event in pending.departures:
            result = self.append(event)
            self._end_subscription(row["id"], "departed", now,
                                   departed_seq=result.seq)
            appended.append(event)
        for row in pending.graced:
            self._end_subscription(row["id"], "graceful", now)
        return appended

    def subscribe(self, timeout: float | None = None, *,
                  client: str = "", desk: str = ""):
        """The push path: yield one ``AppendNotice`` per appended
        row, as its transaction commits. The subscription holds
        its own connection (a listening connection does no other
        work) and ends when the generator is closed, or — with a
        ``timeout`` — after that many quiet seconds. Under SQLite
        the corresponding consumer polls ``tail``.

        Subscribing registers the subscription in the store's
        registry (GR #1584) under the identity the subscriber
        declares — its client name and its desk — and a
        subscription that ends in order (the loop exhausts,
        or the consumer closes the generator) marks its row
        stood-down as it closes: the graceful mark a later
        noting reads. A subscription whose process dies
        marks nothing; its row stands for the noting."""
        psycopg = _driver()
        conn = psycopg.connect(self._dsn, autocommit=True)
        sub_id: int | None = None
        graceful = False
        try:
            conn.execute(
                psycopg.sql.SQL("LISTEN {}").format(
                    psycopg.sql.Identifier(NOTIFY_CHANNEL)
                )
            )
            sub_id = self._register_subscription(conn, client, desk)
            for notify in conn.notifies(timeout=timeout):
                try:
                    data = json.loads(notify.payload)
                    yield AppendNotice(
                        seq=int(data["seq"]),
                        event_id=str(data["event_id"]),
                        type=str(data["type"]),
                    )
                except (ValueError, KeyError, TypeError):
                    continue  # not this store's payload shape; not ours to read
            graceful = True
        except GeneratorExit:
            graceful = True  # the consumer closed the subscription in order
            raise
        finally:
            if graceful and sub_id is not None:
                try:
                    self._end_subscription(sub_id, "graceful", time.time())
                except Exception:
                    pass  # a store that cannot take the mark will
                    # read the row as it stands; the noting's
                    # journal route is the second verification
            conn.close()

    def close(self) -> None:
        with self._lock:
            self._db.close()
