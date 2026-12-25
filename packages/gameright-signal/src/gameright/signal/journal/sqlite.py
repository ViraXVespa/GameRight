from __future__ import annotations
import sqlite3
import sys
import threading
from pathlib import Path
from ..envelope import Event, UnknownSchema
from .results import AppendResult, ChainFrontier, GENESIS, _chain
from .sqlite_reads import SqliteReads


class SqliteJournal(SqliteReads):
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
        from ..standing import ensure as ensure_standing
        from ..standing import prime as prime_standing
        from ..standing import primed as standing_primed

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
                from ..standing import project as project_standing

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
        from ..standing import read_claims

        with self._lock:
            return read_claims(self._db, postgres=False)

    def standing_worktrees(self) -> list[dict]:
        """The worktree pool's standing rows (GR #1731):
        every tree the pool's events currently place —
        free, or held by the worker its assignment
        named — read off the projection, never a fold
        of the log and never git's registry read live."""
        from ..standing import read_worktrees

        with self._lock:
            return read_worktrees(self._db, postgres=False)
