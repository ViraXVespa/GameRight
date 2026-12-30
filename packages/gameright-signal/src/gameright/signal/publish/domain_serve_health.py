from __future__ import annotations
import threading


class PublicDocumentComposer:
    """The public document's composition (GR #2420,
    slice 3), standing in the refresher's neighbourhood:
    at each whole refresh the composer takes the
    standing full document, walks the marks over it,
    projects the page's shape, and stores the result
    in the read layer's maintained projection — so the
    serve's public read is one row read and a send, and
    the per-request composition stage 1 priced (the
    fetch and parse of the stored document, the marks
    walk, the per-row projection, the serialization)
    stands paid once per generation instead of once
    per poll per viewer.

    The marks are the layer's own (GR #2580): the
    composer reads the layer's marks record at compose
    time, on the refresher's connection, and composes
    under it — never under the composing serve's own
    deployment marks, which govern only that serve's
    credentialed answers. Any serve stood against the
    layer therefore composes the same censorship, and
    a serve holding lesser marks of its own cannot
    un-compose the shared document. The composer
    remembers the marks it composed under, and the
    refresher's loop reads :meth:`marks_changed` each
    cycle — a change in the record forces a refresh,
    and the recomposition follows it, never a request.
    A deferred refresh composes nothing: its panels
    stand part-refreshed, and the retry that completes
    it composes then."""

    def __init__(self):
        self._composed_marks = None
        self._composed_read_at = None

    def marks_changed(self, db) -> bool:
        """Whether the layer's marks record differs from
        the marks the standing public document was
        composed under. Before the first composition the
        answer is yes — a document composed under no
        recorded marks is not known to stand under
        these. Where no record stands, a composition is
        owed only where no document stands either: where
        one stands, the refusal at the seam in
        :meth:`compose` holds it, and the record's own
        landing is what this read answers to then."""
        from .. import domainread

        standing = domainread.read_layer_marks(db)
        if standing is None:
            return self._composed_marks is None and \
                domainread.read_public_state(db) is None
        marks, read_at = standing
        if self._composed_marks is None:
            return True
        return marks.fulls != self._composed_marks.fulls or \
            read_at != self._composed_read_at

    def compose(self, db, record) -> None:
        """Compose and store the public document from
        the standing full document, on the refresher's
        own connection, at the refresh the record
        names. The stored document carries the full
        document's own generation — the version it was
        composed from, whatever cycle carried it.

        The refusal at the seam (GR #2580): where a
        public document already stands and the layer's
        marks record does not, composing here would
        store an unmarked composition over a standing
        one — the composer stores nothing, and the
        document stands as last composed until the
        record lands. Where no document stands yet,
        composition proceeds under no marks; there is
        nothing to un-compose."""
        if record["deferred"]:
            return
        from .. import domainread, privacy, statevocabulary
        from .page_shape import (
            project_public_state, withhold_marked_titles)

        standing = domainread.read_layer_marks(db)
        if standing is None:
            if domainread.read_public_state(db) is not None:
                return
            marks, read_at = privacy.EMPTY_MARKS, None
        else:
            marks, read_at = standing
        document = domainread.read_state(db)
        withhold_marked_titles(document["state"], marks)
        public = project_public_state({
            "envelope": statevocabulary.STATE_ENVELOPE,
            "state": document["state"],
            "presentation": document["presentation"],
        })
        generation = public["presentation"]["generation"]
        domainread.store_public_state(db, generation, public)
        self._composed_marks = marks
        self._composed_read_at = read_at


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
        try:
            db = self._connect()
            try:
                db.execute(
                    "INSERT INTO samples (at, viewers, desks, workers,"
                    " users) VALUES (to_timestamp(%s), %s, %s, %s, %s)",
                    (at, viewers, desks, len(open_set), viewers))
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
        layer's marks record moved under the standing
        public document — a move marks a refresh, so
        the recomposition follows the refresh — and
        each completed refresh hands the composer its
        record on this same connection. A refresh that
        completes whole also publishes its generation
        to the serve's wake hub (GR #2687), after the
        compose, so the pages the wake wakes re-read
        the composition that landed, never one still
        in flight."""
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
                                and public_composer.marks_changed(conn):
                            refresher.mark("marks")
                        refresher.poll(timeout=5.0)
                        record = refresher.refresh_pending()
                        if record is not None \
                                and public_composer is not None:
                            public_composer.compose(conn, record)
                        if record is not None \
                                and not record["deferred"]:
                            # The page's wake (GR #2687):
                            # a refresh that completed whole
                            # — its public composition stored
                            # by the compose above — wakes the
                            # pages holding the push channel,
                            # carrying the generation it
                            # landed. A deferred cycle wakes
                            # nothing: its retry completes
                            # the refresh, and wakes then.
                            hub = getattr(self, "wake_hub", None)
                            if hub is not None:
                                hub.publish(record["generation"])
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
