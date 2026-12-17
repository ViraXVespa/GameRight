"""The event journal (plan §3.6): append-only storage for events.

The journal is **not** a state store. It records that things
happened, never what is true now; if it were deleted tomorrow the
house loses signal history and nothing else — truth lives in the
systems of record. That asymmetry is deliberate, and the API keeps
it: a journal offers ``append``, ``read``, ``tail``, ``count`` and
``verify`` — no update, no delete, at any layer.

Every row carries a chain hash over the previous row's chain and
its own canonical envelope, so a shortened, reordered or edited
history fails ``verify`` instead of passing quietly. Two stores
implement the interface — SQLite and JSONL — because §13 item 1
(the journal store settlement) was decided by measuring both; the
measurement and the decision are recorded in this package's README.
The router and the publish endpoint program against the interface,
never against a store.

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
            existing = self._db.execute(
                "SELECT seq FROM events WHERE dedupe_key = ?", (event.dedupe_key,)
            ).fetchone()
            if existing is not None:
                return AppendResult(int(existing[0]), False)
            chain = _chain(self._last_chain, event)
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


class JsonlJournal:
    """The measured alternative (§13 item 1): one canonical envelope
    per line, appended under an exclusive file lock with an fsync per
    append. Kept as the journal's export/interchange form and as a
    store in its own right for deployments that want a text file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
        self._lock = threading.Lock()
        self._last_chain = GENESIS
        self._count = 0
        self._refresh_tail()

    def _lines(self) -> list[str]:
        return self.path.read_text(encoding="utf-8").splitlines()

    def _refresh_tail(self) -> None:
        lines = [ln for ln in self._lines() if ln.strip()]
        self._count = len(lines)
        if lines:
            try:
                self._last_chain = json.loads(lines[-1])["chain"]
            except (ValueError, KeyError):
                self._last_chain = GENESIS

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            with open(self.path, "a+", encoding="utf-8") as fh:
                if fcntl is not None:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                fh.seek(0)
                lines = [ln for ln in fh.read().splitlines() if ln.strip()]
                for idx, line in enumerate(lines, start=1):
                    try:
                        seen = json.loads(line)["event"]
                    except (ValueError, KeyError):
                        continue
                    if f"{seen.get('type')}|{seen.get('source_key')}" == event.dedupe_key:
                        return AppendResult(idx, False)
                prev = GENESIS
                if lines:
                    try:
                        prev = json.loads(lines[-1])["chain"]
                    except (ValueError, KeyError):
                        prev = GENESIS
                chain = _chain(prev, event)
                row = {"seq": len(lines) + 1, "chain": chain, "event": event.to_dict()}
                fh.seek(0, os.SEEK_END)
                fh.write(json.dumps(row, sort_keys=True) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
                self._last_chain = chain
                self._count = len(lines) + 1
                return AppendResult(self._count, True)

    def read(self, from_seq: int = 1, limit: int | None = None) -> ReadResult:
        result = ReadResult()
        taken = 0
        for idx, line in enumerate(self._lines(), start=1):
            if idx < from_seq or not line.strip():
                continue
            if limit is not None and taken >= limit:
                break
            try:
                row = json.loads(line)
                result.events.append((idx, Event.from_dict(row["event"])))
            except (UnknownSchema, ValueError, TypeError, KeyError) as exc:
                result.dead_letters.append((idx, f"{type(exc).__name__}: {exc}"))
            taken += 1
        return result

    def tail(self, n: int = 50) -> ReadResult:
        total = self.count()
        return self.read(from_seq=max(1, total - n + 1))

    def count(self) -> int:
        return len([ln for ln in self._lines() if ln.strip()])

    def verify(self) -> VerifyResult:
        prev = GENESIS
        checked = 0
        for idx, line in enumerate(self._lines(), start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                event = Event.from_dict(row["event"])
            except (UnknownSchema, ValueError, TypeError, KeyError) as exc:
                return VerifyResult(False, checked, idx, f"unreadable row: {exc}")
            if _chain(prev, event) != row.get("chain"):
                return VerifyResult(False, checked, idx, "chain hash mismatch — history altered or reordered")
            prev = row["chain"]
            checked += 1
        return VerifyResult(True, checked)

    def close(self) -> None:
        pass


def open_journal(path: str | Path):
    """Open the journal at ``path``: SQLite for ``.db``/``.sqlite``
    paths, JSONL otherwise. The store is the deployment's declared
    choice (§13 item 1); the interface is identical either way."""
    p = Path(path)
    if p.suffix in (".db", ".sqlite", ".sqlite3"):
        return SqliteJournal(p)
    return JsonlJournal(p)


class TokenStore:
    """Per-agent publish tokens (§13 item 1): hashes at rest in a
    deployment-private JSON file; the token itself is shown once, at
    issue time, and never stored."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._agents: dict[str, str] = {}
        if self.path.is_file():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._agents = dict(data.get("agents", {}))

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"agents": self._agents}, indent=2, sort_keys=True), encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(self.path)

    def issue(self, agent: str) -> str:
        token = secrets.token_urlsafe(32)
        self._agents[agent] = self._hash(token)
        self._save()
        return token

    def verify(self, token: str) -> str | None:
        digest = self._hash(token)
        for agent, stored in self._agents.items():
            if hmac.compare_digest(digest, stored):
                return agent
        return None

    def revoke(self, agent: str) -> bool:
        if agent in self._agents:
            del self._agents[agent]
            self._save()
            return True
        return False

    def agents(self) -> list[str]:
        return sorted(self._agents)
