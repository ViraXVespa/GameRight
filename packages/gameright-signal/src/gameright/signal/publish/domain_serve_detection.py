from __future__ import annotations

import threading

from .. import domainwake
from ..domainconsume.results import DetectionResult
from ..domainread.notify import CHANNEL as PRESENTATION_CHANNEL
from ..domainwrite import DOMAIN_CHANNEL
from .domain_serve_ear import dict_row, dict_rows, start_ear


#: The detected kind, stated once: the bounded form
#: of died-unexpectedly — a worker standing open with
#: no sign of life past the stale age, pictured by
#: the read layer's branch (domainread's
#: conditions_sql_core) and never fired in the
#: reconciler's day: the kind stands PICTURED, so its
#: instances earned no wake in the firing set, and
#: the firing pass itself retired with the reconciler
#: in the rebuild and was never re-homed. The two
#: arms of the kind are told apart structurally,
#: never by the ground's prose: the bounded arm's
#: workers stand open; the verdict arm's stand died.
DETECTED_CONDITION = "died-unexpectedly"


class DomainServeDetection:
    """The detection cycle in the serve's estate
    (GR #3051 — the runtime-records ferry's
    replacement, the Author's settled design: the
    ferry's detection half, which the export bundled
    with the verdict, stands here on its own).

    The join the cycle performs stands in the read
    layer already: ``standing_worker_movements``
    weighs each open worker's last movement — the
    Surface Monitor's landed observations among its
    trace families — against the feed's head at the
    stale age, and the bounded died-unexpectedly
    branch pictures the workers it names. What never
    stood is the firing: this cycle is the retired
    reconciler's firing act for the bounded kind,
    re-homed beside the database in the estate's form
    (GR #3040 leg 7's precedent — a landed consumer's
    cycle implemented in the estate, not revived as a
    consumer). Each cycle re-reads the bounded
    instances from ``standing_conditions`` and, for
    each one no detection wake stands for, records a
    standing-condition wake in the firing pass's own
    dedupe form — the wake keyed by the instance
    (subject the worker's name; refs carrying the
    condition, the table, the row, the instance's
    since, and the branch's ground), its notice fired
    inside the write's own transaction. The wake is
    the detection's landing as an act: the layer's
    own record that the signature fired, routed by
    the standing wake derivation to the worker's
    desk, and the trigger the on-need pull consumes
    (the verdict itself is the pull's to land, never
    this cycle's — detection states a silence, not a
    death).

    Dedupe is the firing pass's: one wake per
    instance, over every wake row that stands for it
    whatever its disposition — a discharged instance
    earns no second wake; a new instance (movement
    landing, a new since standing) earns a new one.
    The grain is the instance, as the condition
    route's stands: the standing instances are
    enumerated under a read that commits first, and
    each instance's dedupe read and wake write run
    in that instance's own transaction on the serve's
    write connection under the write lock. The ear is
    the estate's (domain_serve_ear): its own
    connection, the stand-up re-read at its stand, no
    cadence under it — the cycle wakes on the
    channels the join's inputs move on (the read
    layer's presentation channel, which the workers
    and observations tables stand in the notified set
    of, and the domain channel the write side notes
    its worker writes on)."""

    def derive_detection_cycle(self) -> DetectionResult:
        """One detection cycle: the bounded instances
        re-read, and one detection wake derived per
        instance standing without one. Returns the
        cycle's record — the wakes fired (the
        worker's key and the wake's id) and the
        instances deduped against a wake already
        standing for them."""
        result = DetectionResult()
        with self._write_lock:
            instances = dict_rows(
                self._write_db,
                "SELECT c.condition, c.\"table\", c.row_id,"
                " c.key, c.ground, c.since"
                " FROM standing_conditions c"
                " JOIN workers w ON w.id = c.row_id"
                " WHERE c.condition = %s"
                " AND c.\"table\" = 'workers'"
                " AND w.standing = 'open'"
                " ORDER BY c.row_id",
                (DETECTED_CONDITION,))
            self._write_db.commit()
        for instance in instances:
            self._fire_detection(result, instance)
        return result

    def _fire_detection(self, result, instance):
        """One instance's firing, in its own
        transaction on the write connection under the
        write lock: its dedupe read and the wake
        write it guards together — the firing pass's
        dedupe form (kind, subject, and the refs'
        condition and instance), over every wake row
        standing for the instance. A failure closes
        the instance's transaction alone and raises:
        the instances already fired stand committed,
        the instances unattempted stand for the next
        cycle's re-read."""
        with self._write_lock:
            db = self._write_db
            try:
                self._fire(result, instance)
                db.commit()
            except Exception:
                try:
                    db.rollback()
                except Exception:
                    pass  # a lost connection has nothing
                    # to roll back; the failure is the
                    # record
                raise

    def _fire(self, result, instance):
        db = self._write_db
        since = instance["since"]
        since_iso = (since.isoformat()
                     if since is not None else "")
        key = str(instance["key"])
        standing = dict_row(
            db,
            "SELECT id FROM wake_entries"
            " WHERE kind = %s AND subject = %s"
            " AND refs ->> 'condition' = %s"
            " AND refs ->> 'instance' = %s",
            (domainwake.KIND_STANDING_CONDITION, key,
             DETECTED_CONDITION, since_iso),
        )
        if standing is not None:
            result.deduped += 1
            return
        refs = {"condition": DETECTED_CONDITION,
                "table": instance["table"],
                "row_id": int(instance["row_id"]),
                "instance": since_iso,
                "since": since_iso,
                "ground": str(instance["ground"] or "")}
        wake_id = domainwake.record_wake(
            db, domainwake.KIND_STANDING_CONDITION, key,
            worker_id=int(instance["row_id"]),
            refs=refs)
        # The wake notice fires inside the write's own
        # transaction, delivered at its commit — the
        # write side's discipline, carried by the cycle
        # that writes a wake row of its own.
        db.execute(
            "SELECT pg_notify(%s, %s)",
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, key)))
        result.fired.append((key, wake_id))

    def start_detection_cycle(self, stop: threading.Event) -> None:
        """The detection cycle's standing ear: the
        presentation and domain channels, a stand-up
        cycle before the wait, and a cycle on every
        notice the channels gather (domain_serve_ear's
        form)."""
        self._detection_thread = start_ear(
            self, stop, name="signal-detection-cycle",
            application_name="serve-detection",
            channels=(PRESENTATION_CHANNEL, DOMAIN_CHANNEL),
            cycle=self.derive_detection_cycle)
