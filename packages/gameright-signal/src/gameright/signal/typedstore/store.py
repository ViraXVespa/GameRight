from __future__ import annotations
import sqlite3
import threading
import time
from pathlib import Path
from ..journal import journal_backend_for
from ..sources import IssueRecord
from .schema import OPEN_ATTEMPTS, OPEN_LOCK_TIMEOUT_SECONDS, OPEN_RETRY_PAUSE_SECONDS, TypedStoreOpenLockTimeout, _POSTGRES_DDL, _SQLITE_DDL
from .issues import TypedStoreIssues
from .desks import TypedStoreDesks


class TypedStore(TypedStoreIssues, TypedStoreDesks):
    """The typed tables over one database: the journal's own,
    by the journal reference that names it."""

    def __init__(self, ref: str | Path):
        self._lock = threading.Lock()
        backend = journal_backend_for(ref)
        if backend == "postgres":
            try:
                import psycopg
            except ImportError as exc:  # pragma: no cover - the extra is the cure
                raise RuntimeError(
                    "the typed store over a Postgres journal needs the psycopg "
                    "driver — install the postgres extra: "
                    "pip install 'gameright-signal[postgres]'"
                ) from exc
            self._pg = True
            self._lock_not_available = psycopg.errors.LockNotAvailable
            self._db = psycopg.connect(str(ref))
            try:
                self._open_schema(_POSTGRES_DDL)
            except Exception:
                self._db.close()
                raise
        else:
            self._pg = False
            path = Path(str(ref))
            if backend == "jsonl":
                path = Path(str(ref) + ".typed.db")
            path.parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
            self._db.execute("PRAGMA journal_mode=WAL")
            self._db.execute("PRAGMA busy_timeout=30000")
            self._db.execute("PRAGMA foreign_keys=ON")
            for statement in _SQLITE_DDL:
                self._db.execute(statement)
            self._ensure_issue_body()
            self._db.commit()

    # -- the open's schema window (GR #1687) ---------------
    # The open stands its schema inside a stated lock
    # bound, in GR #1685's proven form: the window whole is
    # retried on a lock timeout — its statements are
    # idempotent, so a retry re-states nothing that landed —
    # and exhaustion of the attempts is the named refusal.
    # The window's one lock a standing reader blocks is the
    # body column's ALTER (AccessExclusive on typed_issues);
    # before this bound an open that owed it queued behind
    # any reader resting idle in transaction on the typed
    # tables, without limit.

    def _open_schema(self, ddl) -> None:
        """Stand the schema, inside the open's stated lock
        bound: the window whole is retried on a lock timeout,
        and exhaustion of the attempts is the named
        refusal."""
        for attempt in range(OPEN_ATTEMPTS):
            try:
                self._db.execute(
                    f"SET lock_timeout = '{OPEN_LOCK_TIMEOUT_SECONDS:.0f}s'")
                for statement in ddl:
                    self._db.execute(statement)
                self._ensure_issue_body()
                # The bound was the open's; the serving
                # connection carries none of it.
                self._db.execute("SET lock_timeout = '0'")
                self._db.commit()
                return
            except self._lock_not_available:
                try:
                    self._db.rollback()
                except Exception:
                    pass  # the refusal below names the state
                if attempt + 1 < OPEN_ATTEMPTS:
                    time.sleep(OPEN_RETRY_PAUSE_SECONDS)
        raise TypedStoreOpenLockTimeout(
            "the typed store's schema could not be stood inside "
            f"{OPEN_ATTEMPTS} bounded attempts "
            f"({OPEN_LOCK_TIMEOUT_SECONDS:.0f}s per lock wait): "
            "a lock the open's window needs stayed held — a "
            "reader transaction stands open on the typed "
            "tables (GR #1687)")

    # -- plumbing ------------------------------------------

    def _q(self, sql: str) -> str:
        return sql.replace("?", "%s") if self._pg else sql

    def _exec(self, sql: str, params: tuple = ()):
        return self._db.execute(self._q(sql), params)

    def _commit(self) -> None:
        self._db.commit()

    def _close_read(self) -> None:
        """End a read's transaction (GR #1687, in GR #1685's
        proven form): the driver leaves a read's transaction
        open until a commit or rollback, and an open
        transaction holds the locks its reads took — the
        store's own readers rested in that state between
        operations, and an open-time ALTER needing a typed
        table's exclusive lock queued behind them without
        bound. A read has nothing to keep, so it rolls back:
        the connection returns to idle holding nothing. On
        the SQLite branch no transaction stands open after a
        read, and the rollback is the no-op it is there."""
        self._db.rollback()

    def _ensure_issue_body(self) -> None:
        """A database created before the body column gains it.
        The label rows and the claim reference are in the
        CREATE for a new database. Rewriting a live journal
        is a separate, named step and does not run here."""
        if self._pg:
            rows = self._exec(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = 'typed_issues'"
            ).fetchall()
            names = {str(row[0]) for row in rows}
        else:
            rows = self._exec("PRAGMA table_info(typed_issues)").fetchall()
            names = {str(row[1]) for row in rows}
        if names and "body" not in names:
            self._exec(
                "ALTER TABLE typed_issues ADD COLUMN body TEXT NOT NULL DEFAULT ''"
            )

    def close(self) -> None:
        with self._lock:
            self._db.close()

    # -- issues ---------------------------------------------


    # -- claims ----------------------------------------------
    # No claims table stands in this store (GR #1729): claim
    # standing is the journal's derivation, projected into
    # standing_claims in the journal's own database by the
    # append that triggers the work (claiming/). The reads
    # below answer from that derivation, in this store's
    # repo form. A store whose database carries no
    # standing_claims — the typed sibling of a JSONL journal,
    # which stands no projection — answers no holders: the
    # interchange form's bound, named here rather than
    # filled from a second ledger.


    # -- deliveries -------------------------------------------


    # -- evaluations (GR #1562's carried need) -----------------


    # -- the component registry (GR #1560's carried mechanism) --


def open_typed_store(journal_ref: str | Path) -> TypedStore:
    """Open the typed store a journal reference names: the
    journal's own database, by the journal's own backend."""
    return TypedStore(journal_ref)


class StoreBoard:
    """The boards as the store stands them — the GitHubSource
    shape the staffing comparison reads, with no GitHub in it.
    Its issues are the typed table's rows; its PR set stands
    empty (the staffing comparison reads no PRs, and a board
    that states only what the store carries does not invent
    the rest)."""

    def __init__(self, store: TypedStore):
        self.store = store

    def issues(self, repo: str) -> list[IssueRecord]:
        return self.store.issue_records(repo)

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return self.store.issue_record(repo, number)

    def prs(self, repo: str) -> list:
        return []

    def pr(self, repo: str, number: int):
        return None
