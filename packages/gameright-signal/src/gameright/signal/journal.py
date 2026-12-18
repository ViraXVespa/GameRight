"""The event journal (plan §3.6): append-only storage for events.

The journal is **not** a state store. It records that things
happened, never what is true now; if it were deleted tomorrow the
house loses signal history and nothing else — truth lives in the
systems of record. That asymmetry is deliberate, and the API keeps
it: a journal offers ``append``, ``read``, ``tail``, ``count`` and
``verify`` — no update, no delete, at any layer.

Every row carries a chain hash over the previous row's chain and
its own canonical envelope, so a shortened, reordered or edited
history fails ``verify`` instead of passing quietly. Three stores
implement the interface: SQLite and JSONL — the §13 item 1 pair,
settled by measuring both, the measurement and the decision
recorded in this package's README — and Postgres (GR #1091), the
optional server backend, whose appends NOTIFY so consumers LISTEN
instead of polling. SQLite stands as the default. The router and
the publish endpoint program against the interface, never
against a store.

Publish-endpoint authentication (§13 item 1, second half) is the
``TokenStore`` below: one bearer token per agent (per ingress),
stored only as a SHA-256 hash in a deployment-private file, verified
in constant time. A token names its agent on every event it
publishes — the envelope's ``ingress`` is the authenticated agent,
never a string the publisher merely claims.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .envelope import Event, UnknownSchema

try:  # POSIX file locking for the JSONL store's cross-process appends.
    import fcntl
except ImportError:  # pragma: no cover - the house deployment is POSIX
    fcntl = None


@dataclass
class VerifyResult:
    ok: bool
    checked: int
    first_bad_seq: int | None = None
    detail: str = ""


@dataclass
class AppendResult:
    """The append contract (the desk's ruling on #952): append is
    **idempotent on the dedupe key**. Duplicate delivery is normal
    traffic in a two-intake-path design, so append reports
    inserted-or-duplicate and never raises on a duplicate — the
    router's dedupe reads this result. A raise at append would turn
    the reconciliation path into an error path for doing its job."""

    seq: int
    inserted: bool


@dataclass
class ReadResult:
    """A journal read: the events, plus any rows that could not be
    read as events (an unknown schema, a torn line) — surfaced as
    dead letters, never silently skipped (§12)."""

    events: list[tuple[int, Event]] = field(default_factory=list)
    dead_letters: list[tuple[int, str]] = field(default_factory=list)


def _chain(prev_chain: str, event: Event) -> str:
    return hashlib.sha256(f"{prev_chain}|{event.canonical()}".encode("utf-8")).hexdigest()


GENESIS = "genesis"


class SqliteJournal:
    """The settled store (§13 item 1): SQLite in WAL mode with full
    synchronous commits — stdlib, single-file, safe for concurrent
    ingress (WAL readers never block the writer; appends serialize
    on the write lock with a busy timeout)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(self.path), timeout=30.0, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute("PRAGMA busy_timeout=30000")
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                dedupe_key TEXT NOT NULL,
                type TEXT NOT NULL,
                occurred_at REAL NOT NULL,
                observed_at REAL NOT NULL,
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
        self._db.commit()
        row = self._db.execute("SELECT chain FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        self._last_chain = row[0] if row else GENESIS

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            # GR #983's cure: the whole check-chain-insert runs in one
            # IMMEDIATE transaction, and the chain head is re-read
            # inside it. Two writer instances (or processes) on one
            # journal therefore serialize on the write lock, and each
            # append chains over the head the previous one committed
            # — never over this instance's snapshot, which is how two
            # writers used to fork the chain while dedupe held.
            self._db.execute("BEGIN IMMEDIATE")
            try:
                existing = self._db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = ?", (event.dedupe_key,)
                ).fetchone()
                if existing is not None:
                    self._db.commit()
                    return AppendResult(int(existing[0]), False)
                head = self._db.execute(
                    "SELECT chain FROM events ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                chain = _chain(head[0] if head else GENESIS, event)
            except Exception:
                self._db.rollback()
                raise
            try:
                cur = self._db.execute(
                    "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
                    " observed_at, provenance, repo, envelope, chain)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
                )
                self._db.commit()
            except Exception:
                # A concurrent writer won the dedupe key between the
                # check and the insert: that is a duplicate, reported
                # as one — never a raise.
                self._db.rollback()
                existing = self._db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = ?", (event.dedupe_key,)
                ).fetchone()
                if existing is not None:
                    return AppendResult(int(existing[0]), False)
                raise
            self._last_chain = chain
            return AppendResult(int(cur.lastrowid), True)

    def _rows(self, sql: str, params: tuple = ()) -> ReadResult:
        result = ReadResult()
        for seq, envelope_text in self._db.execute(sql, params):
            try:
                result.events.append((seq, Event.from_dict(json.loads(envelope_text))))
            except (UnknownSchema, ValueError, TypeError) as exc:
                result.dead_letters.append((seq, f"{type(exc).__name__}: {exc}"))
        return result

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        sql = "SELECT seq, envelope FROM events WHERE seq >= ? ORDER BY seq"
        params: tuple = (from_seq,)
        if limit is not None:
            sql += " LIMIT ?"
            params = (from_seq, limit)
        with self._lock:
            return self._rows(sql, params)

    def tail(self, n: int = 50) -> ReadResult:
        with self._lock:
            result = self._rows(
                "SELECT seq, envelope FROM events ORDER BY seq DESC LIMIT ?", (n,)
            )
        result.events.reverse()
        return result

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        """The serving route's read (the §13 settlement's tail-window
        build): the events at or after ``since``, gathered by tail
        pages widening from the head until the page's oldest event
        passes the window's start (or the page covers the journal),
        then filtered to the window. Cost tracks the window's size,
        not the journal's — the denominated form on #969."""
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
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM events").fetchone()[0])

    def verify(self) -> VerifyResult:
        with self._lock:
            rows = self._db.execute("SELECT seq, envelope, chain FROM events ORDER BY seq").fetchall()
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

    def close(self) -> None:
        with self._lock:
            self._db.close()


def open_journal(path: str | Path):
    """Open the journal the deployment declares: a ``postgres://``
    or ``postgresql://`` DSN opens the Postgres backend (GR #1091);
    a ``.db``/``.sqlite`` path the settled SQLite store; any other
    path the JSONL store. The store is the deployment's declared
    choice (§13 item 1); the interface is identical either way."""
    target = str(path)
    if target.startswith(("postgres://", "postgresql://")):
        from .journal_postgres import PostgresJournal

        return PostgresJournal(target)
    p = Path(path)
    if p.suffix in (".db", ".sqlite", ".sqlite3"):
        return SqliteJournal(p)
    from .journal_jsonl import JsonlJournal

    return JsonlJournal(p)
