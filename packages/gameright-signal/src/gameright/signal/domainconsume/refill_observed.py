from __future__ import annotations


class RefillObserved:
    """The observed finish's join (GR #2180), composed
    into the refill consumer: the Monitor's derivation
    states a seat's finish in the surface member while
    its row may stand open forever, and a finish the
    machinery never wrote is still a freed seat. This
    piece carries the join's whole form — the span
    reads both paths key on, the sweep's read of the
    standing view, and the observed entry that runs
    the consumer's own draw under the observed ground.

    The dedupe keys on the span the finish ended, on
    both paths — the open row's standing span for the
    observed finish, the last span the row stood open
    under for the written one — so an observed finish
    and its later written twin draw once, whichever
    the cycle answers first. The outcome's refs carry
    the ground: which path's finish freed the seat,
    and on the observed path the observation's own
    key. The close itself — folding the observed
    finish into the row — is GR #1951's machinery, a
    sibling join this loop does not wait on: the draw
    reads the row as it stands and leaves it standing."""

    # -- the spans the dedupe keys on --

    def _standing_span(self, worker_id):
        """The row-version span standing for the worker:
        the live row's period opening. For a row standing
        open, this is the span its life stands on."""
        row = self._row(
            "SELECT lower(sys_period) AS version FROM workers"
            " WHERE id = %s",
            (worker_id,))
        return str(row["version"]) if row else ""

    def _closed_span(self, worker_id):
        """The span the standing finish ended: the last
        span the row stood open under, read from the
        history the closing trigger keeps. The finish
        act writes the row more than once — the
        standing flip, then the close's own writes —
        and the versions those later writes mint carry
        the finished standing: they are the finish's
        machinery, not the life it ended. The last
        open-standing version is the life, and it is
        the span the observed draw keyed on while the
        row stood open. Where no open version stands
        in the history (a row the finish itself
        minted, whose first version the flip closed),
        the immediate predecessor names it; where no
        predecessor stands either, the standing span
        is the fallback."""
        row = self._row(
            "SELECT lower(h.sys_period) AS version"
            " FROM workers_history h"
            " WHERE h.id = %s AND h.standing = 'open'"
            " ORDER BY upper(h.sys_period) DESC,"
            "          h.sys_period DESC LIMIT 1",
            (worker_id,))
        if row is not None:
            return str(row["version"])
        row = self._row(
            "SELECT lower(h.sys_period) AS version"
            " FROM workers_history h"
            " JOIN workers w ON w.id = h.id"
            " WHERE h.id = %s"
            "   AND upper(h.sys_period) = lower(w.sys_period)"
            " ORDER BY h.sys_period DESC LIMIT 1",
            (worker_id,))
        if row is not None:
            return str(row["version"])
        return self._standing_span(worker_id)

    # -- the sweep's read --

    def _observed_finishes(self):
        """The observed finishes standing for the draw:
        the standing view stating a worker finished,
        joined to its workers row by name — the read
        layer's one stated join — where the row stands
        open, each carrying the finished observation's
        own key and stamp. Both read at the cycle: a
        row the written path has since finished does
        not stand here, and a worker the view no longer
        states finished (a return) does not either."""
        return self._rows(
            """
            SELECT w.id AS worker_id, w.name AS name,
                   so.state_at AS state_at,
                   o.source_key AS observation_source_key
            FROM standing_surface_observations so
            JOIN workers w ON w.name = so.worker
            JOIN surface_observations o
              ON o.worker = so.worker AND o.kind = 'finished'
             AND o.occurred_at = so.state_at
            WHERE so.state = 'finished' AND w.standing = 'open'
            ORDER BY w.id
            """)

    # -- the observed entry and the sweep --

    def _refill_observed(self, result, match):
        """One observed finish's draw: the standing view
        states the worker finished while its row stands
        open. The row is re-read at the act — a row the
        written path finished since the sweep's read
        (its notice standing in the same cycle, answered
        first) is the written path's to draw, and this
        entry stands down to it. The key names the span
        standing open, the same span the written twin
        will close."""
        worker_id = int(match["worker_id"])
        freed = self._worker_row(worker_id)
        if freed is None or freed["standing"] != "open":
            return
        result.observed += 1
        source_key = (
            f"refill:{worker_id}:{self._standing_span(worker_id)}")
        self._finish_ground = {
            "finish_form": "observed",
            "observation_source_key": match["observation_source_key"],
            "observed_finish_at": match["state_at"].isoformat()
            if match["state_at"] is not None else "",
        }
        try:
            self._draw(result, freed, source_key)
        finally:
            self._finish_ground = None

    def _sweep_observed(self, result):
        """The observed sweep, in the cycle a finished
        observation's notice woke: every finish the
        standing view states for a row standing open,
        read whole at the cycle — a notice missed
        while the consumer stood down is discharged
        here by the next one, not lost. The read
        commits before the first draw, and each
        finish's draw runs in its own transaction
        (GR #2867): the entry's re-read of its row at
        the act is what keeps the grain honest — a
        row the written path finished since the read
        stands down there, exactly as it did inside
        the pass-long span."""
        matches = self._observed_finishes()
        self.db.commit()
        for match in matches:
            self._transact(
                lambda match=match:
                self._refill_observed(result, match))
