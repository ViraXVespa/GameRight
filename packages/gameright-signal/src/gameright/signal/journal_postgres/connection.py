from __future__ import annotations
import time
from .vocabulary import JournalConnectionLost, RECOVERY_CONNECT_TIMEOUT
from .. import journal_postgres as _journal_postgres


class PostgresConnection:
    def connection_state(self) -> tuple[str, float | None]:
        """The store connection's standing: ``("ok", None)``;
        ``("recovering", since)`` while a re-establishment
        stands inside its bound, ``since`` the outage's first
        moment; ``("lost", since)`` once the bound is
        exhausted."""
        with self._conn_lock:
            if self._fatal:
                return "lost", self._outage_since
            if self._outage_since is not None:
                return "recovering", self._outage_since
            return "ok", None

    def connection_fatal(self) -> bool:
        """True once recovery's bound is exhausted: the serve
        standing on this store ends on this word, so its
        restart-on-failure supervision fires."""
        with self._conn_lock:
            return self._fatal

    def _lost_error(self) -> JournalConnectionLost:
        return JournalConnectionLost(
            "the journal connection was lost and could not be "
            f"re-established inside its {_journal_postgres.RECOVERY_BOUND_SECONDS:.0f}s "
            "bound (GR #1535)")

    def _reconnect_locked(self) -> None:
        """Re-establish the store connection, inside its
        stated bound. Called with the journal lock held, from
        the operation that found the connection lost: attempts
        retry on the bounded backoff until a fresh connection
        answers a probe, and the fresh connection takes the
        lost one's place. The bound exhausted, the store
        latches fatal and raises JournalConnectionLost."""
        psycopg = _journal_postgres._driver()
        with self._conn_lock:
            if self._outage_since is None:
                self._outage_since = time.time()
            since = self._outage_since
        delay = _journal_postgres.RECOVERY_BACKOFF_START
        while True:
            fresh = None
            try:
                fresh = psycopg.connect(
                    self._dsn, connect_timeout=RECOVERY_CONNECT_TIMEOUT)
                fresh.execute("SELECT 1")
            except self._conn_errors:
                if fresh is not None:
                    try:
                        fresh.close()
                    except Exception:
                        pass
                elapsed = time.time() - since
                if elapsed >= _journal_postgres.RECOVERY_BOUND_SECONDS:
                    with self._conn_lock:
                        self._fatal = True
                    raise self._lost_error()
                time.sleep(min(delay, _journal_postgres.RECOVERY_BOUND_SECONDS - elapsed))
                delay = min(delay * 2, _journal_postgres.RECOVERY_BACKOFF_CAP)
                continue
            old, self._db = self._db, fresh
            try:
                old.close()
            except Exception:
                pass  # the lost connection's close is a courtesy
            with self._conn_lock:
                self._outage_since = None
            return

    def _run(self, operation):
        """Run one main-connection operation under the journal
        lock, through the connection's supervision: an
        operation that finds the connection lost hands it to
        the recovery, then retries once on the fresh
        connection — a retry is safe on this interface (reads
        are reads; the append's dedupe discipline reads a
        commit that landed before the loss as the duplicate
        it is). Every other failure is the operation's own
        and propagates as it always has. Once the store
        stands fatal, every operation refuses with the
        reason named."""
        with self._lock:
            if self.connection_fatal():
                raise self._lost_error()
            try:
                return operation(self._db)
            except self._conn_errors:
                self._reconnect_locked()
                return operation(self._db)

    def _run_read(self, operation):
        """Run one read-only main-connection operation,
        closing its transaction as it returns (GR #1685):
        the driver leaves a read's transaction open until a
        commit or rollback, and an open transaction holds the
        locks its reads took — the journal's own readers
        rested in that state between operations, and an
        open-time migration needing the events table's
        exclusive lock queued behind them without bound. A
        read has nothing to keep, so it rolls back: the
        connection returns to idle holding nothing. The state
        reads' autocommit connections (``_state_connection``)
        already carry this shape; the main connection's reads
        take it here."""
        def op(db):
            result = operation(db)
            db.rollback()
            return result

        return self._run(op)
