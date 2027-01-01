from __future__ import annotations

import threading
from datetime import datetime, timezone


#: The parenting pairs' read: the layer's own records
#: stating a desk for a row whose parent stands null —
#: for each such worker, the desk its latest landed
#: observation states (the lineage's desk, in the
#: Monitor's derivation, carried on the observation
#: row). The serve cycle's reconcile takes its pairs
#: from this read alone: the layer parenting its own
#: rows from its own records (GR #3040's ruling), in
#: place of the Monitor cycle's pairs, which the
#: runtime leg resolved off the layer.
_PAIRS_SQL = """
SELECT worker, desk FROM (
    SELECT DISTINCT ON (o.worker) o.worker AS worker,
           o.desk AS desk
    FROM surface_observations o
    JOIN workers w ON w.name = o.worker
    WHERE w.parent_id IS NULL AND o.desk <> ''
    ORDER BY o.worker, o.occurred_at DESC, o.id DESC
) AS stated
"""


class DomainServeEnrolments:
    def derive_enrolment_cycle(self, now: datetime | None = None) -> dict:
        """One enrolment derivation cycle, in the serve's
        estate (GR #3040, leg 6 — the SQL Design desk's
        ruled form for leg 1's named remainder): the
        enrolment derivation the Monitor's cycle carried
        (``domainenrolment``, GR #2851, wired at
        GR #2883) run beside the database on the serve's
        write connection, under the write lock, through
        the Monitor sink's own pass — the registry
        baseline over the surfaces registry's raw
        enrolled/revoked moments, then the store leg
        for each store standing on the serve's host —
        and the worker-parenting write in the same
        cycle: the sink's lineage reconcile (GR #2825)
        fed with the pairs the layer's own records
        state, so a standing row that lands no movement
        of its own takes the desk its landed
        observations name. The derivation is the sink's:
        its legs commit as they land, its rows stand
        keyed by their source keys, and a re-run over
        the same moments lands nothing twice. Returns
        the cycle's writes: the enrolment writes
        performed and the workers parented."""
        from ..domainmonitor import DomainSurfaceSink

        if now is None:
            now = datetime.now(timezone.utc)
        with self._write_lock:
            sink = DomainSurfaceSink(self._write_db)
            writes = sink.derive_enrolments(now)
            pairs = dict(
                self._write_db.execute(_PAIRS_SQL).fetchall())
            parented = sink.reconcile_worker_desks(pairs)
        return {
            "enrolment_writes": writes,
            "workers_parented": parented,
        }

    def start_enrolment_cycle(self, stop: threading.Event) -> None:
        """The enrolment cycle's standing thread, in the
        wake listener's form (GR #2687's ear, beside it):
        its own connection outside the read bound, in
        autocommit, renamed at its stand (GR #1692), ear
        on the read layer's change channel. The registry
        stands in the notification set, so a registry
        act — an enrolment, a revocation — fires the
        channel at its commit with the table's name as
        its key, and the cycle runs on that notice: no
        cadence stands under it, and the bounded wait
        is the driver's, deriving nothing at its expiry.
        At its stand the thread runs one cycle before it
        listens — the baseline that makes the record
        whole for the moments that landed while no serve
        stood, as the derivation's baseline pass is
        shaped to carry — and a registry movement
        landing while the serve stands down is carried
        by the next stand's pass, never lost.

        The loop survives its cycles in the sampler's
        form: a cycle's failure closes the cycle, never
        the thread — the write connection stands rolled
        back, and the next registry notice retries the
        pass, the derivation's source keys holding what
        already landed. A failure of the ear itself
        closes the connection and re-stands it on the
        next cycle, as the wake listener's ear does.
        Nothing ends the thread but the stop."""
        from ..domainread.notify import CHANNEL

        def cycle() -> None:
            try:
                self.derive_enrolment_cycle()
            except Exception:
                try:
                    self._write_db.rollback()
                except Exception:
                    pass  # a lost connection has nothing
                    # to roll back; the next cycle retries

        def run() -> None:
            conn = None
            try:
                while not stop.is_set():
                    try:
                        if conn is None:
                            conn = self._connect(bound=False)
                            conn.autocommit = True
                            conn.execute(
                                "SET application_name"
                                " TO 'serve-enrolments'")
                            conn.execute(
                                f"LISTEN {CHANNEL}")
                            cycle()
                        notices = list(
                            conn.notifies(timeout=5.0))
                        if any(notice.payload == "surfaces"
                               for notice in notices):
                            cycle()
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

        self._enrolment_thread = threading.Thread(
            target=run, daemon=True, name="signal-enrolment-cycle")
        self._enrolment_thread.start()
