"""The event journal (plan §3.6): append-only storage for events.

The journal is **not** a state store. It records that things
happened, never what is true now; if it were deleted tomorrow the
house loses signal history and nothing else — truth lives in the
systems of record. That asymmetry is deliberate, and the API keeps
it: a journal offers ``append``, ``read``, ``tail``, ``count``,
``verify`` and ``health`` — no update, no delete, at any layer.

Every row carries a chain hash over the previous row's chain and
its own canonical envelope, so a shortened, reordered or edited
history fails ``verify`` instead of passing quietly. Three stores
implement the interface: SQLite and JSONL — the §13 item 1 pair,
settled by measuring both, the measurement and the decision
recorded in this package's README — and Postgres (GR #1091),
the flagship store: the one the design stands on, whose
appends NOTIFY so consumers LISTEN instead of polling.
SQLite and JSONL stand as afterthought backends for small
standalone deployments, their bounds named where they bind;
nothing in the system is designed down to those bounds.
The router and the publish endpoint program against the
interface, never against a store.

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
import re
import secrets
import sqlite3
import sys
import threading
import time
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


@dataclass
class HealthResult:
    """The health answer's facts (GR #1346): the journal's size,
    and the chain's standing as the incremental frontier has
    verified it. The frontier's position and the moment it last
    advanced ride along, so the answer states its own staleness
    in numbers instead of implying a whole-journal walk it did
    not do.

    A store that supervises its own connection (the Postgres
    backend, GR #1535) also states that connection's standing:
    ``store_state`` — ``ok``, ``recovering`` or ``lost`` — and
    ``store_detail``, the state's own account (the recovery
    bound, the outage's elapsed span). The local stores hold
    no connection that can be lost in this sense; their state
    stands ``ok``."""

    events: int
    chain_ok: bool
    chain_verified_through: int
    chain_verified_at: float
    chain_first_bad_seq: int | None = None
    chain_detail: str = ""
    store_state: str = "ok"
    store_detail: str = ""


#: The most rows one health answer verifies on its own call
#: (GR #1346): bounded, so an answer's cost is a constant, not
#: the journal's size. In steady state the rows appended since
#: the last answer are a handful, and the serving path's pump
#: keeps the frontier at the head besides — an answer's own
#: advance is normally zero rows.
HEALTH_ADVANCE_BUDGET = 2048

#: The serving pump's slice (GR #1346): the rows one pump pass
#: verifies while the frontier stands behind the head.
PUMP_ADVANCE_CHUNK = 8192


class ChainFrontier:
    """The chain's verification, incremental (GR #1346).

    ``verify`` walks the whole journal — the audit act, kept:
    the CLI, the setup check and the reconciler call it, and a
    shortened or edited history fails it whole. The health path
    cannot pay that walk per answer at live scale (measured:
    the walk is the answer's whole cost — 11.5s over a
    90,000-row journal on the desk's VM, ~7.5s a call on the
    live endpoint at the same size, ~19s a call under the live
    request mix in GR #1315's series), so the
    frontier walks it once, in bounded slices: each advance
    verifies the next rows after the frontier and moves it, and
    a row is re-verified exactly once, shortly after it lands.
    A failure latches — an append-only history's break never
    heals — with the first bad seq named. The frontier's
    position is part of the health answer, so what has and has
    not been re-verified is stated, never implied. Rows past
    the frontier are not unattested: the append path chained
    each over the head it re-read inside its own transaction
    (the #983 discipline) — the frontier is the audit catching
    up at a bounded pace, off the answer's path."""

    def __init__(self) -> None:
        self.through = 0
        self.prev = GENESIS
        self.ok = True
        self.first_bad_seq: int | None = None
        self.detail = ""
        self.verified_at = 0.0
        self._lock = threading.Lock()

    def advance_rows(self, rows) -> int:
        """Verify the next slice of stored rows — (seq, envelope
        text, stored chain) in seq order, starting after the
        frontier; a row whose envelope text is None stands
        unreadable. Returns how many rows the frontier moved
        over. Rows at or behind the frontier are skipped, so
        overlapping slices from concurrent advances are safe:
        the walk is serialized here and ``prev`` always names
        the last row the frontier stands over."""
        with self._lock:
            if not self.ok:
                return 0
            moved = 0
            for seq, envelope_text, chain in rows:
                if seq <= self.through:
                    continue
                event = None
                unreadable = "unreadable row"
                if envelope_text is not None:
                    try:
                        event = Event.from_dict(json.loads(envelope_text))
                    except (UnknownSchema, ValueError, TypeError) as exc:
                        unreadable = f"unreadable row: {exc}"
                if event is None:
                    self.ok = False
                    self.first_bad_seq = seq
                    self.detail = unreadable
                    break
                if _chain(self.prev, event) != chain:
                    self.ok = False
                    self.first_bad_seq = seq
                    self.detail = "chain hash mismatch — history altered or reordered"
                    break
                self.prev = chain
                self.through = seq
                moved += 1
            if moved:
                self.verified_at = time.time()
            return moved

    def result(self, events: int) -> HealthResult:
        with self._lock:
            return HealthResult(
                events, self.ok, self.through, self.verified_at,
                self.first_bad_seq, self.detail,
            )


class SqliteJournal:
    """The settled store (§13 item 1): SQLite in WAL mode with full
    synchronous commits — stdlib, single-file, safe for concurrent
    ingress (WAL readers never block the writer; appends serialize
    on the write lock with a busy timeout)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._claim_listeners: list = []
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
        from .standing import ensure as ensure_standing
        from .standing import prime as prime_standing
        from .standing import primed as standing_primed

        ensure_standing(self._db, postgres=False)
        self._db.commit()
        if not standing_primed(self._db, postgres=False):
            # The prime (GR #1690): a journal whose standing
            # rows were never derived from its log derives
            # them at this open, once — the same rule the
            # Postgres store's migration window carries, in
            # this store's single-connection form. A journal
            # born empty records the prime at zero and never
            # replays; a primed journal's open is untouched.
            prime_standing(self._db, postgres=False)
        row = self._db.execute("SELECT chain FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        self._last_chain = row[0] if row else GENESIS
        self._frontier = ChainFrontier()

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
                from .standing import project as project_standing

                claim_changes = project_standing(
                    self._db, event, int(cur.lastrowid), postgres=False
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
            for change in claim_changes or []:
                self._notify_claim(change)
            self._last_chain = chain
            return AppendResult(int(cur.lastrowid), True)

    def add_claim_listener(self, listener) -> None:
        """Register an in-process claim listener (GR #1729):
        called with each claim change after the append that
        effected it commits. This is the SQLite form of the
        SQL notification — the store has no server to push
        across processes, so its listeners stand in the
        process that appends, and consumers in other
        processes read :meth:`standing_claims`. The Postgres
        store's form is its ``gameright_claims`` NOTIFY
        channel (claiming.py states the bound)."""
        self._claim_listeners.append(listener)

    def _notify_claim(self, change) -> None:
        for listener in list(self._claim_listeners):
            try:
                listener(change)
            except Exception as exc:
                # A listener never fails an append: the claim
                # stands in the journal, and a broken listener
                # is the consumer's defect, named on stderr.
                print(
                    f"claim listener {listener!r} raised: {exc}",
                    file=sys.stderr,
                )

    def standing_claims(self) -> list[dict]:
        """The claim derivation's standing rows (GR #1729):
        every claim the journal's events currently hold,
        read off the projection — never a fold of the log
        and never a second ledger."""
        from .standing import read_claims

        with self._lock:
            return read_claims(self._db, postgres=False)

    def standing_worktrees(self) -> list[dict]:
        """The worktree pool's standing rows (GR #1731):
        every tree the pool's events currently place —
        free, or held by the worker its assignment
        named — read off the projection, never a fold
        of the log and never git's registry read live."""
        from .standing import read_worktrees

        with self._lock:
            return read_worktrees(self._db, postgres=False)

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
        not the journal's — the stated form on #969."""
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

        with self._lock:
            return census_total(self._db, postgres=False)

    def standing_record(self, now: float | None = None) -> tuple[int, dict]:
        from .standing import read_record

        with self._lock:
            return read_record(self._db, postgres=False, now=now)

    def standing_series(self) -> dict:
        from .standing import series

        with self._lock:
            return series(self._db, postgres=False)

    def standing_counts_at(self, at: float) -> dict:
        from .standing import counts_at

        with self._lock:
            return counts_at(self._db, at, postgres=False)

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

    def _chain_rows(self, after_seq: int, limit: int) -> list:
        """The frontier's bounded fetch: the stored rows after
        ``after_seq``, at most ``limit`` of them, in seq order.
        The fetch is the only part under the journal lock; the
        walk itself runs outside it."""
        with self._lock:
            return self._db.execute(
                "SELECT seq, envelope, chain FROM events WHERE seq > ?"
                " ORDER BY seq LIMIT ?",
                (after_seq, limit),
            ).fetchall()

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
        census row. Chain verification stays off this path:
        the serve's pump and ``verify`` walk the chain."""
        events = self.count()
        return self._frontier.result(events)

    def close(self) -> None:
        with self._lock:
            self._db.close()


#: The leading keywords of a psycopg keyword conninfo — the DSN's
#: second denominated form (``host=… dbname=…``), the form
#: ``conninfo.make_conninfo`` itself produces. A journal reference
#: opening with one of these assignments names the Postgres store
#: as surely as a ``postgres://`` URI does; before the cure the
#: conninfo form fell through to the JSONL store — a silent
#: misroute on setup's own path, which opens through here.
_CONNINFO_HEADS = (
    "host", "hostaddr", "port", "dbname", "user", "password",
    "passfile", "connect_timeout", "options", "application_name",
    "sslmode", "sslcert", "sslkey", "sslrootcert", "service",
    "target_session_attrs", "load_balance_hosts", "channel_binding",
    "gssencmode", "krbsrvname",
)
_CONNINFO_HEAD = re.compile(
    r"^(?:" + "|".join(_CONNINFO_HEADS) + r")\s*=", re.IGNORECASE
)


def journal_backend_for(target: str | Path) -> str:
    """The store a journal reference denominates — ``"postgres"``,
    ``"sqlite"`` or ``"jsonl"`` — read from the reference alone,
    no store opened. A Postgres DSN in either of psycopg's forms
    (a ``postgres://``/``postgresql://`` URI, or a keyword conninfo
    opening with a known assignment) names the Postgres store; a
    ``.db``/``.sqlite``/``.sqlite3`` path the settled SQLite store;
    any other path the JSONL store. The store is the deployment's
    declared choice (§13 item 1); ``open_journal`` opens what this
    verdict names."""
    text = str(target)
    if text.startswith(("postgres://", "postgresql://")) or _CONNINFO_HEAD.match(text):
        return "postgres"
    if Path(text).suffix in (".db", ".sqlite", ".sqlite3"):
        return "sqlite"
    return "jsonl"


def open_journal(path: str | Path):
    """Open the journal the deployment declares, as
    ``journal_backend_for`` denominates it: the Postgres backend
    (GR #1091) for a DSN in either form, the settled SQLite store
    for a ``.db``/``.sqlite`` path, the JSONL store otherwise.
    The interface is identical either way."""
    backend = journal_backend_for(path)
    if backend == "postgres":
        from .journal_postgres import PostgresJournal

        return PostgresJournal(str(path))
    p = Path(path)
    if backend == "sqlite":
        return SqliteJournal(p)
    from .journal_jsonl import JsonlJournal

    return JsonlJournal(p)
