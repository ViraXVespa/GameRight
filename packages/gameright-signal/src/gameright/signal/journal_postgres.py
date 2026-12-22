"""The Postgres journal store (GR #1091): the journal's flagship
store — the one the design stands on.

The store is a setup choice, denominated where the deployment
declares its journal (``deployment.json``'s ``journal`` entry, or
the ``--journal`` argument): a path names the SQLite store (or
the JSONL store); a ``postgres://`` DSN names this one.
**PostgreSQL stands as the flagship.** The SQLite and JSONL
stores are afterthought backends for small standalone
deployments, and nothing in this system is bounded by their
forms.

This backend's reason to exist is push. SQLite consumers poll
(the tailer, the pollers, the page's reads — unchanged under that
backend); a Postgres append NOTIFYs on the journal's channel, and
a consumer LISTENs (``subscribe``) instead of polling — the
SqlDependency shape in Postgres's native form, adopted rather
than emulated. The NOTIFY payload is denominated here: a compact
JSON object naming the appended row — ``seq``, ``event_id``,
``type`` — so a woken consumer reads from the seq it holds.

Claim changes carry a channel of their own (GR #1729,
``claiming.CLAIMS_CHANNEL``): an append whose projection
changes claim standing NOTIFYs the movement — issue,
worker, action, seq — in the same transaction, and
``subscribe_claims`` is its LISTEN side. Claims are the
one standing state managed through SQL notifications in
this form because the Author's design names them so;
the derivation that effects them is the standing
projection's, identical on both backends — only the
push is this store's.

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


#: The journal schema's form, as the database itself records
#: it (GR #1685): the open's one-time migrations — the dedupe
#: index, the events indexes, the census trigger's statement
#: — run only while the form recorded in the database's
#: ``journal_schema_form`` row stands behind this build's,
#: and the open that runs them writes the row. An ordinary
#: open on a standing deployment reads the form and the
#: objects' standing from the catalogs and requests no lock
#: on the events table past a reader's. Bump this when a
#: migration's own form changes.
#:
#: Form 2 (GR #1690) adds the occurred-at index the journal
#: panel's hour counts off, and the standing prime: the
#: migration derives the page's rows from the log once,
#: where they were never derived — the form's standing
#: check therefore also reads the prime's completion
#: record, and an already-primed deployment's open stamps
#: nothing and replays nothing.
SCHEMA_FORM = 2

#: The open's lock bound (GR #1685): every lock an open's
#: schema section waits for is waited for at most this long
#: per statement. A migration window that meets a wedged
#: reader — a transaction left standing open on the events
#: table — fails its statement inside the bound instead of
#: hanging, and the open retries its schema section whole
#: up to the attempts below before refusing with
#: :class:`JournalOpenLockTimeout`. The bound is the open's
#: session only; it is lifted before the open commits, so
#: the serving connection carries none of it.
OPEN_LOCK_TIMEOUT_SECONDS = 10.0
OPEN_ATTEMPTS = 3
OPEN_RETRY_PAUSE_SECONDS = 2.0


class JournalOpenLockTimeout(RuntimeError):
    """The journal's schema could not be stood inside the
    open's stated lock bound (GR #1685): a lock the open's
    migration window needs stayed held through every bounded
    attempt — the wedged-reader state, named instead of
    waited out. Raised by the open; the caller's supervision
    retries the open whole, and a later open succeeds once
    the holding transaction closes or is cleared."""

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
        try:
            self._apply_schema()
        except Exception:
            self._db.close()
            raise
        self._frontier = ChainFrontier()

    # -- the open's schema (GR #1685) -----------------------
    # The open stands the schema in two classes. The ensures
    # — the tables, the standing rows' form, the state view's
    # statements — are idempotent re-statements that take no
    # lock on the events table past a reader's, and they run
    # at every open, as they always have. The migrations —
    # the dedupe index, the events indexes, the census
    # trigger's statement — take locks on events an open
    # reader transaction blocks, the trigger's the table's
    # exclusive lock; they run only while the database's own
    # form record stands behind this build's, and the open
    # that runs them writes the record. Before this split an
    # open re-stated the migrations whole, and a restart
    # while any journal reader stood in an open transaction
    # — the journal's own main connection rests in one after
    # any read — hung inside the trigger's DROP without
    # bound, the lock queue stalling the chain's ordinary
    # reads and appends behind it. The open's whole section
    # runs under a stated lock bound, retried whole a stated
    # number of times; a window that cannot stand inside the
    # bound refuses with JournalOpenLockTimeout, never a hang.

    def _apply_schema(self) -> None:
        """Stand the schema, inside the open's stated lock
        bound: the section whole is retried on a lock timeout
        — its statements are idempotent, so a retry re-states
        nothing that landed — and exhaustion of the attempts
        is the named refusal."""
        psycopg = _driver()
        lock_error = getattr(psycopg.errors, "LockNotAvailable", None)
        for attempt in range(OPEN_ATTEMPTS):
            try:
                self._apply_schema_once()
                return
            except Exception as exc:
                if lock_error is None or not isinstance(exc, lock_error):
                    raise
                try:
                    self._db.rollback()
                except Exception:
                    pass  # the refusal below names the state
                if attempt + 1 < OPEN_ATTEMPTS:
                    time.sleep(OPEN_RETRY_PAUSE_SECONDS)
        raise JournalOpenLockTimeout(
            "the journal's schema could not be stood inside "
            f"{OPEN_ATTEMPTS} bounded attempts "
            f"({OPEN_LOCK_TIMEOUT_SECONDS:.0f}s per lock wait): "
            "a lock the open's migration window needs stayed "
            "held — a reader transaction stands open on the "
            "events table (GR #1685)")

    def _apply_schema_once(self) -> None:
        db = self._db
        db.execute(
            f"SET lock_timeout = '{OPEN_LOCK_TIMEOUT_SECONDS:.0f}s'")
        try:
            events_row = db.execute(
                "SELECT to_regclass('events')").fetchone()
            if events_row is None or events_row[0] is None:
                db.execute(
                    """
                    CREATE TABLE events (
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
            form_row = db.execute(
                "SELECT to_regclass('journal_schema_form')").fetchone()
            if form_row is None or form_row[0] is None:
                db.execute(
                    """
                    CREATE TABLE journal_schema_form (
                        id INTEGER PRIMARY KEY,
                        form INTEGER NOT NULL
                    )
                    """
                )
            migrate = not self._schema_form_standing(db)
            if migrate:
                db.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS events_dedupe"
                    " ON events(dedupe_key)"
                )
            from .standing import ensure as ensure_standing
            from .standing import prime as prime_standing
            from .standing import primed as standing_primed

            ensure_standing(db, postgres=True, migrate=migrate)
            # The state view's schema (GR #1260): versioned
            # with the package, applied at open — every
            # statement is idempotent, so an open against a
            # standing deployment re-states the current
            # build's form.
            for statement in stateview.SCHEMA_STATEMENTS:
                db.execute(statement)
            if migrate and not standing_primed(db, postgres=True):
                # The prime (GR #1690): derive the page's
                # rows from the log, once, inside the
                # migration window — its chunk commits land
                # as they go (the section's statements are
                # idempotent, and a retry re-derives whole
                # rather than trusting a prefix, the record
                # being absent), and its locks are this
                # session's bounded ones: a wedged reader
                # refuses the window with the named error,
                # never a hang, as the section's other
                # statements do.
                prime_standing(db, postgres=True)
            if migrate:
                db.execute(
                    "INSERT INTO journal_schema_form (id, form)"
                    " VALUES (1, %s) ON CONFLICT (id) DO UPDATE"
                    " SET form = EXCLUDED.form",
                    (SCHEMA_FORM,),
                )
            # The bound was the open's; the serving connection
            # carries none of it.
            db.execute("SET lock_timeout = '0'")
            db.commit()
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass  # a lost connection has nothing to roll
                # back; the original failure is the record
            raise

    def _schema_form_standing(self, db) -> bool:
        """Whether the database already stands at this
        build's schema form: its form record at the build's
        form, and the migrations' objects standing — each
        read a catalog read, taking no lock on the events
        table, so a wedged reader cannot stall the check."""
        row = db.execute(
            "SELECT form FROM journal_schema_form WHERE id = 1"
        ).fetchone()
        if row is None or int(row[0]) < SCHEMA_FORM:
            return False
        for name in (
            "events_dedupe", "events_by_type", "events_by_repo",
            "events_by_occurred",
        ):
            if db.execute(
                "SELECT 1 FROM pg_class WHERE relname = %s", (name,)
            ).fetchone() is None:
                return False
        if db.execute(
            "SELECT 1 FROM pg_trigger"
            " WHERE tgname = 'events_census_ins' AND NOT tgisinternal"
        ).fetchone() is None:
            return False
        # Form 2's prime record (GR #1690): the rows'
        # derivation stands completed, or the form does
        # not — the table is this build's ensure's, so its
        # absence is itself a not-standing read.
        prime_table = db.execute(
            "SELECT to_regclass('standing_prime')").fetchone()
        if prime_table is None or prime_table[0] is None:
            return False
        return db.execute(
            "SELECT 1 FROM standing_prime WHERE id = 1"
        ).fetchone() is not None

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

    def _run_read(self, operation):
        """Run one read-only main-connection operation,
        closing its transaction as it returns (GR #1685):
        the driver leaves a read's transaction open until a
        commit or rollback, and an open transaction holds the
        locks its reads took — the journal's own readers
        rested in that state between operations, and an
        open-time migration needing the events table's
        exclusive lock queued behind them without bound. A
        read has nothing to keep, so it rolls back: the
        connection returns to idle holding nothing. The state
        reads' autocommit connections (``_state_connection``)
        already carry this shape; the main connection's reads
        take it here."""
        def op(db):
            result = operation(db)
            db.rollback()
            return result

        return self._run(op)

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
            from .standing import project as project_standing

            claim_changes = project_standing(db, event, int(seq), postgres=True)
            # The claim changes ride their own channel in the
            # same transaction (GR #1729): a consumer LISTENing
            # on gameright_claims is woken by the change itself,
            # with the movement named in the payload — claims
            # managed entirely through SQL notifications, on
            # the store whose substrate carries them.
            from . import claiming

            for change in claim_changes or []:
                db.execute(
                    "SELECT pg_notify(%s, %s)",
                    (claiming.CLAIMS_CHANNEL, claiming.notice_payload(change)),
                )
            db.commit()
        except self._unique_violation:
            # A writer outside the advisory discipline won the
            # dedupe key: a duplicate, reported — never a raise.
            db.rollback()
            existing = db.execute(
                "SELECT seq FROM events WHERE dedupe_key = %s", (event.dedupe_key,)
            ).fetchone()
            # The recovery read closes its transaction too
            # (GR #1685): the connection returns to idle
            # holding nothing, on this path as on the reads'.
            db.rollback()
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
        return self._run_read(lambda db: self._rows(db, sql, params))

    def tail(self, n: int = 50) -> ReadResult:
        result = self._run_read(lambda db: self._rows(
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
        """The census row. A request does not count the events log."""
        from .standing import census_total

        n = self._run_read(lambda db: census_total(db, postgres=True))
        self._last_count = n
        return n

    def standing_record(self, now: float | None = None) -> tuple[int, dict]:
        from .standing import read_record

        return self._run_read(
            lambda db: read_record(db, postgres=True, now=now)
        )

    def standing_series(self) -> dict:
        from .standing import series

        return self._run_read(lambda db: series(db, postgres=True))

    def standing_counts_at(self, at: float) -> dict:
        from .standing import counts_at

        return self._run_read(lambda db: counts_at(db, at, postgres=True))

    def standing_claims(self) -> list[dict]:
        """The claim derivation's standing rows (GR #1729):
        every claim the journal's events currently hold,
        read off the projection — never a fold of the log
        and never a second ledger."""
        from .standing import read_claims

        return self._run_read(
            lambda db: read_claims(db, postgres=True)
        )

    def standing_worktrees(self) -> list[dict]:
        """The worktree pool's standing rows (GR #1731):
        every tree the pool's events currently place —
        free, or held by the worker its assignment
        named — read off the projection, never a fold
        of the log and never git's registry read live."""
        from .standing import read_worktrees

        return self._run_read(
            lambda db: read_worktrees(db, postgres=True)
        )

    def verify(self) -> VerifyResult:
        rows = self._run_read(lambda db: db.execute(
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
        return self._run_read(lambda db: db.execute(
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
        """The health answer's facts. The event total is the
        census row (GR #1658). A store that cannot answer the
        census does not answer health either. Chain
        verification stays off this path: the serve's pump
        and ``verify`` walk the chain.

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
        return self._frontier.result(events)

    # -- the state reads (GR #1260's door, GR #1656's form) --
    # The standing state the page consumes is composed at the
    # journal from the standing rows, by the reads below: the
    # record whole at the journal's head, so the endpoint's
    # first call stands the page complete. The SQL-view form
    # this door first carried — the signal_state view
    # (stateview.py) returning the state in one query —
    # stands retired (GR #1656, completed by GR #1682). The
    # schema is versioned with the package and applied whole
    # at every open.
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
        """The standing rows at the journal's head (GR #1656).

        The read does not call ``signal_record``,
        ``signal_series_json``, or ``signal_facts``.
        """
        return self.standing_record(now)

    def state_initial(self) -> tuple[int, dict, float]:
        """The present, bounded to the open set. The rows
        are already the present; nothing recomputes them
        from the log."""
        from .statefold import bounded_record

        head, record = self.standing_record(time.time())
        return head, bounded_record(record), time.time()

    def refresh_initial(self, now: float) -> int:
        """The standing head. Kept so the serve's pump has
        a method to call; it does not fold the log."""
        head, _record = self.standing_record(now)
        return head

    def state_subjects(self, max_seq: int, since: float) -> dict:
        """The standing subjects. A cursor does not replay
        the log; the rows are the present."""
        _head, record = self.standing_record()
        return {
            key: record.get(key) or {}
            for key in ("items", "workers", "desks", "gpu", "triggers")
        }

    def state_window_first_seq(self, since: float) -> int | None:
        """No window scan. Callers treat a missing first
        sequence as 'the cursor is still inside the present'."""
        return None

    def state_long_series(self, max_seq: int, since: float,
                          now: float, floor: float) -> dict:
        """The samples written as events landed."""
        return self.standing_series()

    def state_counts_at(self, max_seq: int, since: float, at: float,
                        floor: float) -> dict:
        """The latest standing sample at or before ``at``."""
        return self.standing_counts_at(at)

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

    def subscribe(self, timeout: float | None = None):
        """The push path: yield one ``AppendNotice`` per appended
        row, as its transaction commits. The subscription holds
        its own connection (a listening connection does no other
        work) and ends when the generator is closed, or — with a
        ``timeout`` — after that many quiet seconds. Under SQLite
        the corresponding consumer polls ``tail``."""
        psycopg = _driver()
        conn = psycopg.connect(self._dsn, autocommit=True)
        try:
            conn.execute(
                psycopg.sql.SQL("LISTEN {}").format(
                    psycopg.sql.Identifier(NOTIFY_CHANNEL)
                )
            )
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
        finally:
            conn.close()

    def subscribe_claims(self, timeout: float | None = None):
        """The claim changes, pushed (GR #1729): yield one
        ``ClaimNotice`` per claim change, as the append
        that effected it commits. The subscription holds
        its own connection, LISTENing on the claims
        channel (``claiming.CLAIMS_CHANNEL``) the appends
        NOTIFY on — a consumer manages claims from the
        notifications themselves and reads the derived
        rows the notice names, never polling a ledger.
        Under SQLite the corresponding consumer registers
        an in-process listener on the appending journal,
        or reads its ``standing_claims``."""
        from . import claiming

        psycopg = _driver()
        conn = psycopg.connect(self._dsn, autocommit=True)
        try:
            conn.execute(
                psycopg.sql.SQL("LISTEN {}").format(
                    psycopg.sql.Identifier(claiming.CLAIMS_CHANNEL)
                )
            )
            for notify in conn.notifies(timeout=timeout):
                notice = claiming.ClaimNotice.from_payload(notify.payload)
                if notice is not None:
                    yield notice
        finally:
            conn.close()

    def close(self) -> None:
        with self._lock:
            self._db.close()
