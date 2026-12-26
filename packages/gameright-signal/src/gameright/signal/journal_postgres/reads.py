from __future__ import annotations
import json
import time
from ..envelope import Event, UnknownSchema
from ..journal import (
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    AppendResult,
    ChainFrontier,
    HealthResult,
    ReadResult,
    VerifyResult,
    _chain,
)
from .. import journal_postgres as _journal_postgres


class PostgresReads:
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
        from ..standing import census_total

        n = self._run_read(lambda db: census_total(db, postgres=True))
        self._last_count = n
        return n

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
                f"{_journal_postgres.RECOVERY_BOUND_SECONDS:.0f}s bound, {elapsed:.0f}s elapsed — "
                "the count is the last the store answered")
            return result
        events = self.count()
        return self._frontier.result(events)
