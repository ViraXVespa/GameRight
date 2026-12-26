from __future__ import annotations
import time
from .. import journal_postgres as _journal_postgres


class PostgresState:
    def _state_connection(self):
        """A fresh connection for one state read (GR #1300),
        autocommitting: the read is one statement, and the
        staged derivations it stands up are its own session's,
        dropped with the connection."""
        psycopg = _journal_postgres._driver()
        return psycopg.connect(self._dsn, autocommit=True)

    def state_record(self, now: float) -> tuple[int, dict]:
        """The standing rows at the journal's head (GR #1656).

        The read does not call ``signal_record``,
        ``signal_series_json``, or ``signal_facts``.
        """
        return self.standing_record(now)

    def state_initial(self) -> tuple[int, dict, float]:
        """The present, bounded to the open set. The rows
        are already the present; nothing recomputes them
        from the log."""
        from ..statefold import bounded_record

        head, record = self.standing_record(time.time())
        return head, bounded_record(record), time.time()

    def refresh_initial(self, now: float) -> int:
        """The standing head. Kept so the serve's pump has
        a method to call; it does not fold the log."""
        head, _record = self.standing_record(now)
        return head

    def state_subjects(self, max_seq: int, since: float) -> dict:
        """The standing subjects. A cursor does not replay
        the log; the rows are the present."""
        _head, record = self.standing_record()
        return {
            key: record.get(key) or {}
            for key in ("items", "workers", "desks", "gpu", "triggers")
        }

    def state_window_first_seq(self, since: float) -> int | None:
        """No window scan. Callers treat a missing first
        sequence as 'the cursor is still inside the present'."""
        return None

    def state_long_series(self, max_seq: int, since: float,
                          now: float, floor: float) -> dict:
        """The samples written as events landed."""
        return self.standing_series()

    def state_counts_at(self, max_seq: int, since: float, at: float,
                        floor: float) -> dict:
        """The latest standing sample at or before ``at``."""
        return self.standing_counts_at(at)

    def note_viewer_sample(self, at: float, viewers: int,
                           floor: float) -> None:
        """Note one read's viewer count in the journal, and
        prune the samples older than the floor — the list
        prune of the publisher's memory form, at the table."""
        def note(db):
            db.execute(
                "INSERT INTO viewer_samples (at, viewers) VALUES (%s, %s)",
                (at, viewers),
            )
            db.execute(
                "DELETE FROM viewer_samples WHERE at < %s", (floor,)
            )
            db.commit()
        self._run(note)

    def state_samples(self, floor: float) -> list:
        """The standing viewer samples from the floor, in
        the order they were noted."""
        with self._state_connection() as db:
            rows = db.execute(
                "SELECT at, viewers FROM viewer_samples "
                "WHERE at >= %s ORDER BY id",
                (floor,),
            ).fetchall()
        return [(float(at), int(viewers)) for at, viewers in rows]
