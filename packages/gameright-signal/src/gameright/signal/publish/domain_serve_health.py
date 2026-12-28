from __future__ import annotations
import threading


class DomainServeHealth:
    def note_sample(self, at: float, viewers: int, document: dict) -> None:
        """One state read's sample row, in the domain
        samples table's form (the view's series restarts
        at the cut; the old series stands in the archived
        store). A failed sample never fails the read.

        The figures are the standing figures the
        monitors state (GR #1818, the truth pass): the
        workers standing open under a parent, and the
        desks they stand under — the same set the page's
        own counts bind — not the document's whole-table
        extents. (Rows written before that cure carry
        the extents they were written with; the series
        shows the correction as the step it was.)"""
        state = document.get("state") or {}
        workers = state.get("workers") or []
        placed = [row for row in workers
                  if row.get("standing") == "open"
                  and row.get("parent_id") is not None]
        desks = {row.get("desk_name") for row in placed
                 if row.get("desk_name")}
        try:
            db = self._connect()
            try:
                db.execute(
                    "INSERT INTO samples (at, viewers, desks, workers,"
                    " users) VALUES (to_timestamp(%s), %s, %s, %s, %s)",
                    (at, viewers, len(desks), len(placed), viewers))
                db.commit()
            finally:
                db.close()
        except Exception:
            pass

    def health(self) -> dict:
        """The domain layer's standing for the health
        answer: the presentation's generation and the
        domain tables' presence — and, beside the
        standing, the readiness (GR #2142): whether a
        composition stands at all, the one fact a
        consumer needs to tell a standing serve from
        one that has not composed yet."""
        db = self._connect()
        try:
            row = db.execute(
                "SELECT generation, refreshed_at FROM presentation_refreshes"
                " ORDER BY generation DESC LIMIT 1"
            ).fetchone() if _table_stands(db, "presentation_refreshes") else None
            tables = db.execute(
                "SELECT count(*) FROM information_schema.tables"
                " WHERE table_schema = 'public'"
                " AND table_name IN ('repositories', 'workers', 'issues',"
                " 'pull_requests', 'work_records', 'deliveries')"
            ).fetchone()[0]
        finally:
            db.close()
        return {
            "tables_standing": int(tables),
            "presentation_ready": row is not None,
            "presentation_generation": row[0] if row else None,
            "presentation_refreshed_at": (
                row[1].isoformat() if row and row[1] else None),
        }

    def start_refresher(self, stop: threading.Event) -> None:
        """The presentation refresher, standing in the
        serve's process: it listens for the read layer's
        change notices and refreshes the prepared state —
        the database's own machinery is the trigger, this
        thread is only its hands.

        The loop survives its cycles (GR #1891): a
        cycle's failure — a connection the server
        dropped, a refresh the moment refused — closes
        the connection and re-stands the ear on the
        next cycle, the stand's own refresh closing the
        window the failure opened. Nothing in the
        cycle's body ends the thread but the stop: the
        frozen census this cured stood on the thread
        dying silently at its first error while the
        serve answered on with the frozen document."""
        from ..domainread import PresentationRefresher

        def run() -> None:
            conn = None
            refresher = None
            try:
                while not stop.is_set():
                    try:
                        if refresher is None:
                            # The ear stands outside the
                            # read bound (GR #1642): its
                            # poll is a driver wait, and
                            # the composition it drives
                            # is bounded by its own cycle
                            # forms, not the read seam's.
                            conn = self._connect(bound=False)
                            refresher = PresentationRefresher(conn)
                            refresher.listen()
                            refresher.mark("restand")
                        refresher.poll(timeout=5.0)
                        refresher.refresh_pending()
                    except Exception:
                        if conn is not None:
                            try:
                                conn.close()
                            except Exception:
                                pass
                        conn = None
                        refresher = None
                        stop.wait(1.0)
            finally:
                if conn is not None:
                    conn.close()

        self._refresher_thread = threading.Thread(
            target=run, daemon=True, name="signal-presentation-refresher")
        self._refresher_thread.start()

    def close(self) -> None:
        self._write_db.close()


def _table_stands(db, name: str) -> bool:
    return db.execute(
        "SELECT 1 FROM information_schema.tables"
        " WHERE table_schema = 'public' AND table_name = %s",
        (name,)).fetchone() is not None
