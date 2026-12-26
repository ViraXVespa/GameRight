"""The typed store's fixture (GR #2037): the store's own
logic over an in-memory database, wired the way its
archived SQLite form wired it — the fixture for suites
whose subject rides over the store (the router's claim
reads, the boundary's tabling, the registry's rows),
never a shipped store. The store's own behaviour is
judged on its Postgres form, in the gated suites. One
piece of fakejournalkit's kit, standing beside it under
the tree's file cap."""

from __future__ import annotations

import sqlite3
import threading
import types
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fakejournalkit import FakeJournal  # noqa: E402


#: The typed store's table set, in the archived SQLite
#: form — the fixture DDL the fake store stands its tables
#: with (the standing form's DDL is typedstore.schema's
#: Postgres set, and it is not this kit's to restate).
_TYPED_DDL = (
    """
    CREATE TABLE IF NOT EXISTS typed_issues (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        title TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'open',
        labels TEXT NOT NULL DEFAULT '[]', milestone TEXT NOT NULL DEFAULT '',
        updated_at REAL NOT NULL DEFAULT 0,
        body TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (repo, number)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_issue_labels (
        repo TEXT NOT NULL, number INTEGER NOT NULL,
        label TEXT NOT NULL,
        PRIMARY KEY (repo, number, label),
        FOREIGN KEY (repo, number) REFERENCES typed_issues(repo, number)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS typed_issues_repo_number
        ON typed_issues(repo, number)
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        desk TEXT NOT NULL, chat_id TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
        refs TEXT NOT NULL DEFAULT '{}',
        created_at REAL NOT NULL DEFAULT 0, delivered_at REAL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        component TEXT NOT NULL, at REAL NOT NULL DEFAULT 0,
        outcome TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
        dead_letters INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_desks (
        desk TEXT PRIMARY KEY, chat_id TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS typed_components (
        name TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT ''
    )
    """,
)


def _sqlite_claims_derivation(self) -> list:
    """The claims derivation in the fixture's form: the
    archived SQLite branch of the store's own derivation —
    the standing_claims presence check by sqlite_master,
    the rows read with the projection's SQLite form."""
    with self._lock:
        row = self._exec(
            "SELECT name FROM sqlite_master"
            " WHERE type = 'table' AND name = 'standing_claims'"
        ).fetchone()
        if row is None:
            return []
        from gameright.signal.standing import read_claims

        rows = read_claims(self._db, postgres=False)
        known = {
            str(r[0])
            for r in self._exec(
                "SELECT DISTINCT repo FROM typed_issues"
            ).fetchall()
        }
        self._close_read()
    by_tail: dict = {}
    for full in known:
        by_tail.setdefault(full.rsplit("/", 1)[-1], full)
    for row in rows:
        if row["repo"] not in known:
            full = by_tail.get(row["repo"].rsplit("/", 1)[-1])
            if full is not None:
                row["repo"] = full
    return rows


def FakeTypedStore(_db=None):
    """A real ``TypedStore`` in every method, over an
    in-memory database: its tables stood from the fixture
    DDL, its claims derivation in the fixture's form."""
    from gameright.signal.standing import ensure as ensure_standing
    from gameright.signal.typedstore import TypedStore

    db = _db if _db is not None else sqlite3.connect(
        ":memory:", timeout=30.0, check_same_thread=False)
    db.execute("PRAGMA foreign_keys=ON")
    store = object.__new__(TypedStore)
    store._claims_derivation = types.MethodType(
        _sqlite_claims_derivation, store)
    store._lock = threading.Lock()
    store._pg = False
    store._lock_not_available = ()
    store._db = db
    for statement in _TYPED_DDL:
        db.execute(statement)
    # The standing projection stands where an events
    # table stands (the pair's shared database); a store
    # fixture without one answers no holders, the
    # interchange form's bound.
    if db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
            " AND name = 'events'").fetchone():
        ensure_standing(db, postgres=False)
    db.commit()
    return store


def fake_journal_and_store():
    """One in-memory database under both fixtures: the
    journal fake and the typed-store fake sharing a
    connection, so the append's standing projection stands
    where the store's claim reads read — the shared-file
    coupling the suites' fixtures stood on, in memory."""
    db = sqlite3.connect(":memory:", timeout=30.0,
                         check_same_thread=False)
    return FakeJournal(_db=db), FakeTypedStore(_db=db)
