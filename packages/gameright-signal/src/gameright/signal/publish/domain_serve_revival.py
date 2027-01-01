from __future__ import annotations

import threading

from .. import domainwake
from ..domainconsume.results import RevivalResult
from ..domainwrite import DOMAIN_CHANNEL
from .domain_serve_ear import dict_row, dict_rows, start_ear


class DomainServeRevival:
    """The revival cycle in the serve's estate
    (GR #3040, leg 7 — the revival consumer's cycle,
    GR #2253, re-homed on the Author's ruling: the
    landed consumer class deleted, its cycle
    implemented beside the database).

    The derivation is the consumer's, whole: it stands
    on the wake and domain channels — the notices are
    only the trigger — and each cycle re-reads
    ``standing_flag_stops`` for holds standing cleared
    on workers standing open, and for each derives a
    revival candidate: a ``worker-stopped`` wake row,
    form ``flag-revival``, written through
    :func:`domainwake.record_wake` in its own
    transaction with the wake notice fired inside it,
    its refs carrying the hold's whole record. Dedupe
    is the outbox's standing read: one undisposed
    ``flag-revival`` row per stop, and a cycle that
    finds it standing writes no second. The candidate
    derives over cleared holds only — an uncleared
    hold's standing carriers already stand, and a
    third carrier for the same fact would double-route
    it (GR #2245's boundary, carried whole).

    The estate's mapping of the consumer's discipline:
    the cycle body runs on the serve's write connection
    under the write lock, where the consumer's acting
    connection stood — the derivation's read closes
    before any candidate is written, and each
    candidate's write is its own transaction on that
    connection, derivation and notice together, exactly
    as the consumer's per-candidate form stood. The
    ear is the estate's (domain_serve_ear): its own
    connection, the stand-up re-read at its stand, no
    cadence under it."""

    def derive_revival_cycle(self) -> RevivalResult:
        """One revival cycle: the standing cleared
        holds re-read, and one candidate derived per
        hold standing without one. Returns the cycle's
        record — the candidates derived and the holds
        deduped against a standing candidate."""
        result = RevivalResult()
        with self._write_lock:
            db = self._write_db
            rows = dict_rows(
                db,
                "SELECT f.id, f.worker_id, f.worker_name,"
                " f.species, f.act, f.tree, f.stopped_at,"
                " f.cleared_at, f.clearance, f.owner_word"
                " FROM standing_flag_stops f"
                " JOIN workers w ON w.id = f.worker_id"
                " WHERE f.hold_state = 'cleared'"
                " AND w.standing = 'open'"
                " ORDER BY f.id")
            # The derivation's read stands whole in
            # memory; its transaction closes here, before
            # any candidate is written: each candidate's
            # write is its own transaction, so nothing the
            # writes do rides the read's locks.
            db.commit()
            for row in rows:
                self._derive_revival(result, row)
        return result

    def _derive_revival(self, result, row):
        db = self._write_db
        stop_id = int(row["id"])
        standing = dict_row(
            db,
            "SELECT id FROM wake_entries"
            " WHERE kind = %s AND disposition IS NULL"
            " AND refs ->> 'form' = 'flag-revival'"
            " AND refs ->> 'flag_stop_id' = %s",
            (domainwake.KIND_WORKER_STOPPED, str(stop_id)))
        if standing is not None:
            # The outbox's standing read: the candidate
            # for this hold already stands undisposed —
            # the cycle writes no second.
            result.deduped += 1
            db.commit()
            return
        name = str(row["worker_name"])
        clearance = str(row["clearance"] or "")
        owner_word = str(row["owner_word"] or "")
        # The clearance's record in words (GR #2277):
        # its form where a form stands, and the record
        # that the owner's word was given where that
        # record stands — the authority the clearance
        # answers to, never a form of its own.
        record = clearance
        if owner_word:
            record = (f"{record}; the owner's word given"
                      if record else "the owner's word given")
        subject = (
            f"{name} stands cleared of its flag stop"
            f" ({record}) — its revival stands to"
            " land (GR #2253)")
        refs = {"form": "flag-revival",
                "flag_stop_id": stop_id,
                "species": str(row["species"] or ""),
                "act": str(row["act"] or ""),
                "tree": str(row["tree"] or ""),
                "clearance": clearance,
                "stopped_at": _moment(row["stopped_at"]),
                "cleared_at": _moment(row["cleared_at"])}
        if owner_word:
            refs["owner_word"] = owner_word
        wake_id = domainwake.record_wake(
            db, domainwake.KIND_WORKER_STOPPED,
            subject,
            worker_id=int(row["worker_id"]),
            refs=refs)
        # The wake notice fires inside the write's own
        # transaction, delivered at its commit — the
        # write side's discipline, carried by the cycle
        # that writes a wake row of its own.
        db.execute(
            "SELECT record_notice(%s, %s)",
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, name)))
        db.commit()
        result.derived.append(subject)

    def start_revival_cycle(self, stop: threading.Event) -> None:
        """The revival cycle's standing ear: the wake
        and domain channels, a stand-up cycle before
        the wait, and a cycle on every notice the
        channels gather (domain_serve_ear's form)."""
        self._revival_thread = start_ear(
            self, stop, name="signal-revival-cycle",
            application_name="serve-revival",
            channels=(domainwake.WAKE_CHANNEL, DOMAIN_CHANNEL),
            cycle=self.derive_revival_cycle)


def _moment(value):
    """One timestamp as the refs carry it: its ISO
    form, or the empty string where no moment stands."""
    return value.isoformat() if value is not None else ""
