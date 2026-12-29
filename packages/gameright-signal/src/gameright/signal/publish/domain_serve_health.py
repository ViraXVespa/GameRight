from __future__ import annotations
import threading
import time


#: The standing sampler's interval (GR #2010): one
#: sample per thirty seconds — fine against the series'
#: six-hundred-second window (twenty points stand in it
#: at the cadence) and cheap against the store (one
#: bounded read and one row per interval).
SAMPLE_INTERVAL_SECONDS = 30.0


class PublicDocumentComposer:
    """The public document's composition (GR #2420,
    slice 3), standing in the refresher's neighbourhood:
    at each whole refresh the composer takes the
    standing full document, walks the deployment's
    marks over it, projects the page's shape, and
    stores the result in the read layer's maintained
    projection — so the serve's public read is one row
    read and a send, and the per-request composition
    stage 1 priced (the fetch and parse of the stored
    document, the marks walk, the per-row projection,
    the serialization) stands paid once per generation
    instead of once per poll per viewer.

    The marks are configuration: the composer
    remembers the marks it composed under, and the
    refresher's loop reads :meth:`marks_changed` each
    cycle — a change forces a refresh, and the
    recomposition follows it, never a request. A
    deferred refresh composes nothing: its panels
    stand part-refreshed, and the retry that completes
    it composes then."""

    def __init__(self, marks_provider=None):
        self._marks_provider = marks_provider
        self._composed_marks = None

    def _marks(self):
        from .. import privacy

        if self._marks_provider is None:
            return privacy.EMPTY_MARKS
        return self._marks_provider()

    def marks_changed(self) -> bool:
        """Whether the standing marks differ from the
        marks the standing public document was composed
        under. Before the first composition the answer
        is yes — a document composed under no recorded
        marks is not known to stand under these."""
        composed = (
            self._composed_marks.fulls
            if self._composed_marks is not None else None)
        return self._marks().fulls != composed

    def compose(self, db, record) -> None:
        """Compose and store the public document from
        the standing full document, on the refresher's
        own connection, at the refresh the record
        names. The stored document carries the full
        document's own generation — the version it was
        composed from, whatever cycle carried it."""
        if record["deferred"]:
            return
        from .. import domainread, statefold
        from .page_shape import (
            project_public_state, withhold_marked_titles)

        document = domainread.read_state(db)
        marks = self._marks()
        withhold_marked_titles(document["state"], marks)
        public = project_public_state({
            "envelope": statefold.STATE_ENVELOPE,
            "state": document["state"],
            "presentation": document["presentation"],
        })
        generation = public["presentation"]["generation"]
        domainread.store_public_state(db, generation, public)
        self._composed_marks = marks


class DomainServeHealth:
    def note_sample(self, at: float, viewers: int, document: dict) -> None:
        """One sample row, in the domain samples table's
        form (the view's series restarts at the cut; the
        old series stands in the archived store). A
        failed sample never fails its caller.

        The figures are the standing figures the
        monitors state (GR #1818, the truth pass): the
        workers standing open, and the desks they stand
        under — the same set the page's own counts bind
        (GR #2008: the standing set, roots placed as
        roots) — not the document's whole-table extents.
        (Rows written before those cures carry the
        figures they were written with; the series shows
        the corrections as the steps they were.)"""
        state = document.get("state") or {}
        workers = state.get("workers") or []
        standing = [row for row in workers
                    if row.get("standing") == "open"]
        desks = {row.get("desk_name") for row in standing
                 if row.get("desk_name")}
        try:
            db = self._connect()
            try:
                db.execute(
                    "INSERT INTO samples (at, viewers, desks, workers,"
                    " users) VALUES (to_timestamp(%s), %s, %s, %s, %s)",
                    (at, viewers, len(desks), len(standing), viewers))
                db.commit()
            finally:
                db.close()
        except Exception:
            pass

    def start_sampler(self, stop: threading.Event,
                      viewers=None) -> None:
        """The standing sampler (GR #2010): one sample
        per interval, written from the standing document
        through :meth:`note_sample`'s own derivation —
        a wall-clock writer for the series' wall-clock
        window. It stands because the read-triggered
        writer starved the window: a sample landed only
        on a full state read, the page's polls are
        answered conditionally (GR #2420) while the
        generation stands, and the window emptied to the
        last reader's own point. The sampler reads the
        standing document on the interval whatever any
        reader does, so the window carries the standing
        figures at the cadence whatever the traffic.

        The loop survives its cycles in the refresher's
        form: a cycle's failure closes the cycle, never
        the thread, and a failed sample never fails the
        serve — :meth:`note_sample` already swallows its
        own. The sample rows accumulate at this bounded
        cadence; their retention stands under
        GR #1760's open history question, which this
        build does not decide."""
        from .. import domainread

        def run() -> None:
            while not stop.is_set():
                try:
                    db = self._connect()
                    try:
                        document = domainread.read_state(db)
                    finally:
                        db.close()
                    count = viewers() if viewers is not None else 0
                    self.note_sample(
                        time.time(), count, document)
                except Exception:
                    pass
                stop.wait(SAMPLE_INTERVAL_SECONDS)

        self._sampler_thread = threading.Thread(
            target=run, daemon=True, name="signal-samples-sampler")
        self._sampler_thread.start()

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

    def start_refresher(self, stop: threading.Event,
                        public_composer=None) -> None:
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
        serve answered on with the frozen document.

        Where a public composer stands (GR #2420,
        slice 3), each cycle first asks it whether the
        deployment's marks moved under the standing
        public document — a move marks a refresh, so
        the recomposition follows the refresh — and
        each completed refresh hands the composer its
        record on this same connection."""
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
                        if public_composer is not None \
                                and public_composer.marks_changed():
                            refresher.mark("marks")
                        refresher.poll(timeout=5.0)
                        record = refresher.refresh_pending()
                        if record is not None \
                                and public_composer is not None:
                            public_composer.compose(conn, record)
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
