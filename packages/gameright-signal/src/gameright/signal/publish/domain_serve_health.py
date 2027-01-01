from __future__ import annotations
import threading


class LayerMarksWatch:
    """The refresher loop's marks watch (GR #2580,
    carried to the read by GR #2776): the layer's
    marks record, watched across cycles. The public
    read censors under the record at read time, so
    no recomposition follows a change — but the
    pages holding the standing generation must
    learn the record moved, and the generation is
    what they hold: where the record's read moment
    differs from the one this watch last stood
    under, the loop marks a refresh, the refresh
    advances the generation, and the wake carries
    the pages to a re-read under the new record.
    A cycle where no record stands marks nothing —
    the read's own refusal names that case."""

    def __init__(self):
        self._read_at = None

    def changed(self, db) -> bool:
        from .. import domainread

        standing = domainread.read_layer_marks(db)
        if standing is None:
            return False
        _marks, read_at = standing
        if self._read_at is None:
            self._read_at = read_at
            return False
        if read_at != self._read_at:
            self._read_at = read_at
            return True
        return False


class DomainServeHealth:
    def note_sample(self, at: float, viewers: int, document: dict) -> None:
        """One sample row, in the domain samples table's
        form (the view's series restarts at the cut; the
        old series stands in the archived store). A
        failed sample never fails its caller.

        The figures are the standing figures the
        monitors state (GR #1818, the truth pass): the
        workers of the open set (GR #2680) — a standing
        row that is placed, not stale, and under no
        open flag stop, the same set the page's own
        counts state in both of the bar's binds — and
        the desks of the layer's declared desk set
        standing among them (GR #2669) — the rows of
        kind ``desk``, the set the assignments name,
        which is the same set the page's own counts
        bind (GR #2008: the standing set). The record's desk set is
        declared, not derived from activity
        (GR #1436): the figure counts the desk rows
        themselves, never a census of the root names
        the standing rows carry — a seat standing as
        its own root names itself as its own desk, and
        a string census over those names counts seats
        as desks. (Rows written before those cures
        carry the figures they were written with; the
        series shows the corrections as the steps they
        were.)"""
        state = document.get("state") or {}
        workers = state.get("workers") or []
        standing = [row for row in workers
                    if row.get("standing") == "open"]
        desks = sum(1 for row in standing
                    if row.get("kind") == "desk")
        stopped = {row.get("worker_id")
                   for row in state.get("flag_stops") or []
                   if row.get("open")}
        open_set = [row for row in standing
                    if row.get("id") is not None
                    and row.get("desk_name")
                    and row.get("stale") is not True
                    and row.get("id") not in stopped]
        # The extent the read layer states is the one
        # derivation (GR #3016): when the document
        # carries it, the sample binds it, and the
        # derivation above stands only for a document
        # the layer did not state an extent for.
        extents = state.get("extents") or {}
        workers_count = len(open_set)
        if isinstance(extents.get("workers"), int):
            workers_count = extents["workers"]
        if isinstance(extents.get("desks"), int):
            desks = extents["desks"]
        try:
            db = self._connect()
            try:
                db.execute(
                    "INSERT INTO samples (at, viewers, desks, workers,"
                    " users) VALUES (to_timestamp(%s), %s, %s, %s, %s)",
                    (at, viewers, desks, workers_count, viewers))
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
        from .. import domainread

        db = self._connect()
        try:
            generation = domainread.read_generation(db)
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
            "presentation_ready": generation is not None,
            "presentation_generation": generation,
            "presentation_refreshed_at": generation,
        }

    def start_wake_listener(self, stop: threading.Event) -> None:
        """The page's wake ear, standing in the serve's
        process (GR #2687's channel, in Step 6e's form):
        it listens for the read layer's change notices
        and publishes the standing generation to the
        serve's wake hub, so the pages the wake wakes
        re-read the state that landed. It composes
        nothing — until Step 6e (GR #2993) this thread
        was the presentation refresher, refreshing the
        prepared panels and the composed state on each
        notice; with the composition retired, the ear is
        all that stands: the database's own machinery
        is the trigger, this thread only carries its
        notice to the hub.

        The loop survives its cycles (GR #1891's form):
        a cycle's failure closes the connection and
        re-stands the ear on the next cycle. Nothing in
        the cycle's body ends the thread but the stop.

        Each cycle also reads the marks watch
        (GR #2580, carried to the read by GR #2776):
        where the layer's marks record moved, the
        generation is published again, so the pages
        re-read under the new record — the public read
        censors at read time, and the wake is the
        pages' notice that their held answer's
        censorship is stale."""
        from .. import domainread
        from ..domainread.notify import CHANNEL

        def publish_generation(db) -> None:
            hub = getattr(self, "wake_hub", None)
            if hub is None:
                return
            generation = domainread.read_generation(db)
            if generation is not None:
                hub.publish(generation)

        def run() -> None:
            conn = None
            marks_watch = LayerMarksWatch()
            try:
                while not stop.is_set():
                    try:
                        if conn is None:
                            # The ear stands outside the
                            # read bound (GR #1642): its
                            # wait is a driver wait, not a
                            # statement.
                            conn = self._connect(bound=False)
                            # The ear stands in autocommit:
                            # Postgres delivers a notice to
                            # a listening session only
                            # between transactions, and the
                            # cycle's reads (the generation,
                            # the marks watch) would hold
                            # the ear inside one — deaf to
                            # the movement it stands to
                            # carry. Each of the ear's
                            # statements stands alone.
                            conn.autocommit = True
                            # The ear renames its stand
                            # (GR #1692): the connections
                            # census names the serve's
                            # standing ear apart from its
                            # request reads, as it named
                            # the refresher's ear before
                            # the retirement.
                            conn.execute(
                                "SET application_name"
                                " TO 'serve-refresh'")
                            conn.execute(
                                f"LISTEN {CHANNEL}")
                            publish_generation(conn)
                        if marks_watch.changed(conn):
                            publish_generation(conn)
                        # A bounded wait for notices; the
                        # marks watch rides the same cycle.
                        notices = list(
                            conn.notifies(timeout=5.0))
                        if notices:
                            publish_generation(conn)
                    except Exception:
                        if conn is not None:
                            try:
                                conn.close()
                            except Exception:
                                pass
                        conn = None
                        stop.wait(1.0)
            finally:
                if conn is not None:
                    conn.close()

        self._refresher_thread = threading.Thread(
            target=run, daemon=True, name="signal-wake-listener")
        self._refresher_thread.start()

    def close(self) -> None:
        self._write_db.close()


def _table_stands(db, name: str) -> bool:
    return db.execute(
        "SELECT 1 FROM information_schema.tables"
        " WHERE table_schema = 'public' AND table_name = %s",
        (name,)).fetchone() is not None
