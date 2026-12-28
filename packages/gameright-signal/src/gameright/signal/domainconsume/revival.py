from __future__ import annotations

"""The revival consumer (GR #2253): the managed
hold's revival leg — step 2, leg b of the stoppage
course (GR #2233).

The managed hold (GR #2245) lands a clearance as a
one-shot wake routed to the seat's owning desk. What
no consumer held was the derivation behind it: a
seat standing **cleared and unresumed** — its
clearance landed, its resumption not standing (the
turn-closed species, whose clearance alone does not
resume it; the desk's follow-up delivered into the
seat is the revival) — was carried by that one wake
alone, and a wake disposed on another ground, or
unread in the desk's pile, left the seat waiting on
a desk's memory. Leg B of the stoppage course's
Understanding: every consumer's candidate set derives
from the layer's standing rows, never from a hand
act or a single firing.

This consumer is that derivation, in the standing
consumer form (the course, the landing): it stands
on the wake and domain channels — the notices are
only the trigger — and each cycle re-reads
``standing_flag_stops`` for holds standing cleared
on workers standing open, and for each derives a
**revival candidate**: a ``worker-stopped`` wake
row, form ``flag-revival``, written through
:func:`domainwake.record_wake` in its own
transaction with the wake notice fired inside it,
its refs carrying the hold's whole record — the
stop's id, its species, the act it blocked, its
tree, the clearance's form and, where it stands,
the record that the owner's word was given, the
stop's and the clearance's moments — and its
subject in plain words. The wake panel's standing derivation routes
the row to the seat's owning desk by the class's own
branch; no routing amendment stands here. Dedupe is
the outbox's standing read: one undisposed
``flag-revival`` row per stop, and a cycle that
finds it standing writes no second.

The candidate's retirement is disposal's, on the
release ground (the disposal consumer's
worker-stopped derivation, the ``flag-revival``
form beside ``flag-clearance``'s): the hold it
announced stands released — its seat observed acting
since its clearance — or its worker's row stands
finished. A hold no consumer touches past its bound
is the escalation leg's terrain (step 2, leg c),
not this one's.

The boundary, stated as GR #2245's closing record
stated it: the candidate derives over cleared holds
only. An uncleared hold's standing carriers already
stand — the stop's own wake to main, and the
``seat-held`` firing to the owning desk — and a
third carrier for the same fact would double-route
it. What this consumer lands is the candidate,
addressed and whole; the revival itself — the desk's
delivery into the seat, or the runtime's resumption
— is consumed from it, and its landing is what the
release ground reads.

Placement is the deployment's: this consumer runs
as a runner beside the standing signal units, on
its channels alone. It polls nothing: a house with
no cleared hold costs it one re-read per wake,
answered from the rows standing.
"""
from .. import domainwake
from .notices import DOMAIN, WakeReread
from .results import RevivalResult


class RevivalConsumer(WakeReread):
    """The cleared hold's consumer: a wake on either
    channel, a re-read of the standing holds, and one
    revival candidate derived per cleared, unresumed
    hold standing on an open worker."""

    CHANNELS = (domainwake.WAKE_CHANNEL, DOMAIN)

    CONNECTION_NAME = "consumer-revival"

    def _act(self, notices, dead):
        result = RevivalResult(dead_letters=list(dead))
        rows = self._rows(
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
        # any candidate is written (GR #2210's form):
        # each candidate's write is its own
        # transaction, so nothing the writes do rides
        # the read's locks.
        self.db.commit()
        for row in rows:
            self._derive(result, row)
        return result

    def _derive(self, result, row):
        stop_id = int(row["id"])
        standing = self._row(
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
            self.db.commit()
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
            self.db, domainwake.KIND_WORKER_STOPPED,
            subject,
            worker_id=int(row["worker_id"]),
            refs=refs)
        # The wake notice fires inside the write's own
        # transaction, delivered at its commit — the
        # write side's discipline, carried by the
        # consumer that writes a wake row of its own.
        self.db.execute(
            "SELECT pg_notify(%s, %s)",
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, name)))
        self.db.commit()
        result.derived.append(subject)


def _moment(value):
    """One timestamp as the refs carry it: its ISO
    form, or the empty string where no moment stands."""
    return value.isoformat() if value is not None else ""
