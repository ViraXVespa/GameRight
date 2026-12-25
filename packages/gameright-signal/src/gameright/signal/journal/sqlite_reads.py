from __future__ import annotations
import json
from ..envelope import Event, UnknownSchema
from .results import GENESIS, HealthResult, ReadResult, VerifyResult, _chain


class SqliteReads:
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
        from ..standing import census_total

        with self._lock:
            return census_total(self._db, postgres=False)

    def standing_record(self, now: float | None = None) -> tuple[int, dict]:
        from ..standing import read_record

        with self._lock:
            return read_record(self._db, postgres=False, now=now)

    def standing_series(self) -> dict:
        from ..standing import series

        with self._lock:
            return series(self._db, postgres=False)

    def standing_counts_at(self, at: float) -> dict:
        from ..standing import counts_at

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
