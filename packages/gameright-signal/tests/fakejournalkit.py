"""The in-memory journal fake (GR #2037).

The journal stores stand archived — SqliteJournal,
JsonlJournal and the journal's Postgres store are out of
the live tree, preserved on the archive branch. The suites
whose subject is what rides *over* a journal (the router,
the adapters, the reconciler, the standing derivations)
still need a journal-shaped fixture: an append that is
idempotent on the dedupe key, a hash chain that verifies,
reads in seq order, and the standing projection the append
carries. That fixture stands here, in the test tree only:
an in-memory SQLite database under the standing module's
own projection (standing/ is a projection, not a store —
the census's exclusion), with the archived interface's
result shapes mirrored below.

A test whose subject is a store's own behaviour does not
use this kit: those files archived with their subjects.
The kit stands in two pieces beside this facade — the
reads and standing derivations (fakejournalreadskit) and
the typed store's fixture (faketypedstorekit) — each
under the tree's file cap, the facade the one import.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
import threading
import types
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import Event  # noqa: E402
from fakejournalreadskit import (  # noqa: E402
    GENESIS, AppendResult, FakeJournalReads, HealthResult,
    ReadResult, VerifyResult, _chain,
)


class FakeJournal(FakeJournalReads):
    """The journal contract over an in-memory database: the
    archived SQLite store's behaviour, without the store.
    Accepts (and ignores) a path argument so fixture call
    sites keep their shape."""

    def __init__(self, path: str | Path | None = None, *, _db=None):
        self.path = Path(path) if path is not None else None
        self._lock = threading.Lock()
        self._claim_listeners: list = []
        self._db = _db if _db is not None else sqlite3.connect(
            ":memory:", timeout=30.0, check_same_thread=False)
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
            "CREATE UNIQUE INDEX events_dedupe ON events(dedupe_key)"
        )
        from gameright.signal.standing import ensure as ensure_standing
        from gameright.signal.standing import prime as prime_standing
        from gameright.signal.standing import primed as standing_primed

        ensure_standing(self._db, postgres=False)
        self._db.commit()
        if not standing_primed(self._db, postgres=False):
            prime_standing(self._db, postgres=False)
        self._frontier_through = 0
        self._frontier_prev = GENESIS
        self._frontier_ok = True
        self._frontier_first_bad: int | None = None
        self._frontier_detail = ""
        self._frontier_at = 0.0

    # -- append ------------------------------------------------

    def append(self, event: Event) -> AppendResult:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                existing = self._db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = ?",
                    (event.dedupe_key,),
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
                    "INSERT INTO events (event_id, dedupe_key, type,"
                    " occurred_at, observed_at, provenance, repo,"
                    " envelope, chain)"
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
                from gameright.signal.standing import (
                    project as project_standing,
                )

                claim_changes = project_standing(
                    self._db, event, int(cur.lastrowid), postgres=False
                )
                self._db.commit()
            except Exception:
                self._db.rollback()
                existing = self._db.execute(
                    "SELECT seq FROM events WHERE dedupe_key = ?",
                    (event.dedupe_key,),
                ).fetchone()
                if existing is not None:
                    return AppendResult(int(existing[0]), False)
                raise
            for change in claim_changes or []:
                self._notify_claim(change)
            return AppendResult(int(cur.lastrowid), True)

    def add_claim_listener(self, listener) -> None:
        self._claim_listeners.append(listener)

    def _notify_claim(self, change) -> None:
        for listener in list(self._claim_listeners):
            try:
                listener(change)
            except Exception as exc:
                print(
                    f"claim listener {listener!r} raised: {exc}",
                    file=sys.stderr,
                )

    def close(self) -> None:
        with self._lock:
            self._db.close()


