"""The journal fake's vocabulary and reads (GR #2037):
the archived interface's result shapes and chain, and
the standing derivations, seq reads and chain
verification of fakejournalkit's FakeJournal, standing
as a mixin the facade carries — the house's
facade-and-pieces form, each piece under the tree's
file cap."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field

from gameright.signal.envelope import Event, UnknownSchema  # noqa: E402


@dataclass
class VerifyResult:
    ok: bool
    checked: int
    first_bad_seq: int | None = None
    detail: str = ""


@dataclass
class AppendResult:
    """Append is idempotent on the dedupe key: a duplicate
    reports the standing seq with ``inserted`` false and
    never raises."""

    seq: int
    inserted: bool


@dataclass
class ReadResult:
    events: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class HealthResult:
    events: int
    chain_ok: bool
    chain_verified_through: int
    chain_verified_at: float
    chain_first_bad_seq: int | None = None
    chain_detail: str = ""
    store_state: str = "ok"
    store_detail: str = ""


GENESIS = "genesis"


def _chain(prev_chain: str, event: Event) -> str:
    return hashlib.sha256(
        f"{prev_chain}|{event.canonical()}".encode("utf-8")
    ).hexdigest()


class FakeJournalReads:

    # -- standing reads -----------------------------------------

    def standing_claims(self) -> list[dict]:
        from gameright.signal.standing import read_claims

        with self._lock:
            return read_claims(self._db, postgres=False)

    def standing_worktrees(self) -> list[dict]:
        from gameright.signal.standing import read_worktrees

        with self._lock:
            return read_worktrees(self._db, postgres=False)

    def standing_record(self, now: float | None = None):
        from gameright.signal.standing import read_record

        with self._lock:
            return read_record(self._db, postgres=False, now=now)

    def standing_series(self) -> dict:
        from gameright.signal.standing import series

        with self._lock:
            return series(self._db, postgres=False)

    def standing_counts_at(self, at: float) -> dict:
        from gameright.signal.standing import counts_at

        with self._lock:
            return counts_at(self._db, at, postgres=False)

    def count(self) -> int:
        from gameright.signal.standing import census_total

        with self._lock:
            return census_total(self._db, postgres=False)

    # -- reads ---------------------------------------------------

    def _rows(self, sql: str, params: tuple = ()) -> ReadResult:
        result = ReadResult()
        for seq, envelope_text in self._db.execute(sql, params):
            try:
                result.events.append(
                    (seq, Event.from_dict(json.loads(envelope_text))))
            except (UnknownSchema, ValueError, TypeError) as exc:
                result.dead_letters.append(
                    (seq, f"{type(exc).__name__}: {exc}"))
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
                "SELECT seq, envelope FROM events ORDER BY seq DESC"
                " LIMIT ?", (n,)
            )
        result.events.reverse()
        return result

    def read_window(self, since: float, page: int = 4096) -> ReadResult:
        n = page
        while True:
            result = self.tail(n)
            if len(result.events) < n or not result.events:
                break
            if min(ev.occurred_at for _, ev in result.events) <= since:
                break
            n *= 2
        result.events = [
            (s, ev) for s, ev in result.events if ev.occurred_at >= since
        ]
        return result

    # -- verification ---------------------------------------------

    def verify(self) -> VerifyResult:
        with self._lock:
            rows = self._db.execute(
                "SELECT seq, envelope, chain FROM events ORDER BY seq"
            ).fetchall()
        prev = GENESIS
        for seq, envelope_text, chain in rows:
            try:
                event = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError) as exc:
                return VerifyResult(
                    False, seq - 1, seq, f"unreadable row: {exc}")
            if _chain(prev, event) != chain:
                return VerifyResult(
                    False, seq - 1, seq,
                    "chain hash mismatch — history altered or reordered")
            prev = chain
        return VerifyResult(True, len(rows), None, "chain intact")

    def advance_verification(self, max_rows: int) -> int:
        """Move the fake's chain frontier over at most
        ``max_rows`` rows, in the archived frontier's form."""
        if not self._frontier_ok:
            return 0
        with self._lock:
            rows = self._db.execute(
                "SELECT seq, envelope, chain FROM events WHERE seq > ?"
                " ORDER BY seq LIMIT ?",
                (self._frontier_through, max_rows),
            ).fetchall()
        moved = 0
        for seq, envelope_text, chain in rows:
            if seq <= self._frontier_through:
                continue
            try:
                event = Event.from_dict(json.loads(envelope_text))
            except (UnknownSchema, ValueError, TypeError) as exc:
                self._frontier_ok = False
                self._frontier_first_bad = seq
                self._frontier_detail = f"unreadable row: {exc}"
                break
            if _chain(self._frontier_prev, event) != chain:
                self._frontier_ok = False
                self._frontier_first_bad = seq
                self._frontier_detail = (
                    "chain hash mismatch — history altered or reordered")
                break
            self._frontier_prev = chain
            self._frontier_through = seq
            moved += 1
        if moved:
            self._frontier_at = time.time()
        return moved

    def health(self) -> HealthResult:
        return HealthResult(
            self.count(), self._frontier_ok, self._frontier_through,
            self._frontier_at, self._frontier_first_bad,
            self._frontier_detail,
        )

