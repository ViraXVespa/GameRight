from __future__ import annotations


class RefillDerived:
    """The standing-rows derivation (GR #2252,
    stoppage step 2a), composed into the refill
    consumer: the candidate set derives from the
    layer's standing rows, never from registrations
    or the notices a cycle happened to be handed.

    The notice paths stand as the fast paths — the
    written finish's notice, the finished
    observation's notice and its sweep — but a notice
    is not durable: a finish written while the
    consumer stood down, and a seat that simply
    stopped (its row standing open, its liveness
    stamp reading not-alive under GR #2239, no
    finished observation stating it), feed no notice
    and derived nothing, however completely their
    state stood in the layer (GR #2233's leg B, in
    this consumer's own form). This sweep is the
    floor under them: every cycle, after the notices
    it was handed, the consumer reads the standing
    rows whole — the workers standing finished, and
    the workers standing open and not alive — and
    runs its standing draw for each whose outcome
    does not yet stand. The draw is the consumer's
    own: it judges the staged successor work and
    writes the outcome the owning desk consumes, and
    its dedupe keys on the same span keys the notice
    paths key on, so a finish answers once across
    every path that derives it."""

    # -- the sweep's reads --

    def _derived_finishes(self):
        """The written finishes standing for the draw:
        every workers row standing finished, in the
        rows' standing order. The notice path answers
        the same rows by the same span key; the sweep
        exists for the finishes no notice reached."""
        return self._rows(
            "SELECT id FROM workers"
            " WHERE standing = 'finished' ORDER BY id")

    def _derived_stops(self):
        """The stopped seats standing for the draw:
        rows standing open whose liveness stamp reads
        not-alive (GR #2239) — a seat the observation
        states gone while its row never closed, with
        no finished observation required to state it.
        A seat that returns (a newer movement stamps
        it alive) no longer stands here."""
        return self._rows(
            "SELECT id, last_seen FROM workers"
            " WHERE standing = 'open' AND alive IS FALSE"
            " ORDER BY id")

    def _outcome_standing(self, source_key):
        if source_key in getattr(self, "_cycle_answered", ()):
            return True
        return self._row(
            "SELECT id FROM deliveries"
            " WHERE refs->>'source_key' = %s",
            (source_key,)) is not None

    # -- the derived entries --

    def _refill_derived_stop(self, result, match):
        """One stopped seat's draw: the row stands
        open and not alive, so the seat is freed in
        the observation's account while no path has
        closed it. The key names the span standing
        open — the observed path's own key — so an
        observed finish and this derivation draw once
        between them, whichever the cycle answers
        first. The ground names the derivation and
        carries the stamp the stop read at."""
        worker_id = int(match["id"])
        freed = self._worker_row(worker_id)
        if freed is None or freed["standing"] != "open":
            return
        source_key = (
            f"refill:{worker_id}:{self._standing_span(worker_id)}")
        if self._outcome_standing(source_key):
            return
        result.derived += 1
        self._finish_ground = {
            "finish_form": "derived",
            "observed_finish_at": match["last_seen"].isoformat()
            if match["last_seen"] is not None else "",
        }
        try:
            self._draw(result, freed, source_key)
        finally:
            self._finish_ground = None

    def _sweep_derived(self, result):
        """The derivation sweep, in every cycle: the
        standing rows read whole at the cycle — the
        finishes first, in their standing order, then
        the stops. A candidate whose outcome already
        stands is the standing record's, and the sweep
        passes it (the draw's own dedupe is the second
        read of the same fact). Each candidate's draw
        runs in its own transaction (GR #2867): the
        enumerations commit before the draws they
        feed, and each entry re-reads its row and its
        outcome's standing at its act, so the grain
        states nothing the standing rows no longer
        state."""
        finishes = self._derived_finishes()
        self.db.commit()
        for row in finishes:
            worker_id = int(row["id"])
            source_key = (
                f"refill:{worker_id}:{self._closed_span(worker_id)}")
            if self._outcome_standing(source_key):
                continue
            result.derived += 1
            self._transact(
                lambda worker_id=worker_id:
                self._refill(result, worker_id))
        stops = self._derived_stops()
        self.db.commit()
        for match in stops:
            self._transact(
                lambda match=match:
                self._refill_derived_stop(result, match))
