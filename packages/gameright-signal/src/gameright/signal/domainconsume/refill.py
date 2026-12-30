from __future__ import annotations

from .. import (domainassign, domainorder,
               domainshadow, domainwake)
from .notices import DOMAIN, WakeReread
from .results import RefillResult, Refilled
from .refill_reads import RefillReads
from .refill_observed import RefillObserved
from .refill_derived import RefillDerived
from .refill_draw import RefillDraw
from .discharge import DischargeWakes
from .seating import SeatGrouping


class RefillConsumer(WakeReread, RefillReads, RefillObserved, RefillDerived, RefillDraw, DischargeWakes, SeatGrouping):
    """The seat-refill loop in the domain layer
    (GR #1826): a worker's finish write wakes the loop,
    and the freed seat's refill is the grouping draw
    called for its desk, its outcome standing in the
    outbox.

    The consumer wakes on the domain channel alone. A
    notice naming a workers row that stands finished is
    the trigger; a notice naming a worker standing open
    (a start) moves nothing, and a notice naming another
    table is counted, not acted on. Each finish's act
    runs in its own transaction (GR #2867): the reads
    that judge it, the draw itself under a savepoint,
    and the outcome row — so the seating and its
    record stand or fall together.

    The draw keys on the observed finish beside the
    written one (GR #2180): a finished observation's
    landing fires a domain notice naming
    surface_observations (the schema's trigger, in
    the presentation trigger's idiom), and the cycle
    it wakes runs the observed sweep in the same
    cycle — the join's whole form (the sweep's
    read, the span the twins dedupe on, the ground
    the outcomes carry) stands in the observed piece
    composed into this class.

    The candidate set derives from the standing rows
    (GR #2252): every cycle, after the notices it was
    handed, the consumer sweeps the workers standing
    finished and the workers standing open and not
    alive (GR #2239's stamp) and runs the draw for
    each whose outcome does not yet stand — a notice
    missed while the consumer stood down, and a seat
    that simply stopped, derive their refill there
    instead of standing unjudged (GR #2233's leg B).

    The shadow mode rides the same cycle (GR #1187,
    slice S1): the experiment named by
    :data:`SHADOW_EXPERIMENT` stands computed at every
    finish the loop answers with a draw, and graded
    against the cycle's outcome in the outcome's own
    act — see :mod:`domainshadow`. Standing it down is
    the experiment's own act (the name set to None);
    the loop's seating never reads the computation.

    The house order judges the same cycle (GR #1558):
    the standing order that scopes the freed seat's
    desk, read at draw time from the board record it
    stands on — see :mod:`domainorder` — judges the
    draw's pick beside readiness and the reserve, and
    a pick it excludes stands unfilled with the order
    as its named leg. The order is a judgment among
    this consumer's own, not a draw behaviour: the
    draw and the shadow computation stand untouched
    by it."""

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-refill"

    #: The standing shadow experiment: the standing
    #: draw itself, the control GR #1187's design
    #: record names for the machinery's first landing.
    SHADOW_EXPERIMENT = domainshadow.EXPERIMENT_STANDING_DRAW

    # -- the cycle's reads --


    # -- the outcome's write --


    # -- one finish's refill --

    def _refill(self, result, worker_id):
        freed = self._worker_row(worker_id)
        if freed is None or freed["standing"] != "finished":
            # A start's notice, or a row the table no
            # longer holds: no exit stands to refill.
            result.no_row += 1
            return
        # The key names the span the finish ended: the
        # last span the row stood open under, so the
        # observed twin that drew on the standing span
        # before the write landed dedupes against this
        # key, and this draw against its outcome.
        source_key = f"refill:{worker_id}:{self._closed_span(worker_id)}"
        self._finish_ground = {"finish_form": "written"}
        try:
            self._draw(result, freed, source_key)
        finally:
            self._finish_ground = None

    # -- the cycle --

    def _act(self, notices, dead):
        # The grain is the finish (GR #2867): each
        # finish's act — a notice's refill, one observed
        # or derived candidate's draw, one discharge
        # wake's disposition — runs in its own
        # transaction, the draw's savepoint form inside
        # it untouched. The cycle's memory (the desks
        # answered, the groupings seated, the outcomes
        # standing) is carried in the consumer's own
        # state across the commits, exactly as it was
        # carried across the pass-long transaction's
        # span; the discharge consumption at the cycle's
        # end reads that memory, not the transaction.
        # The form this replaces held the whole cycle —
        # notices, both sweeps, the discharge — in one
        # transaction, and its share locks stood against
        # the layer's adoption for the cycle's whole
        # span (the refill specimen on GR #2867's face).
        result = RefillResult(dead_letters=list(dead))
        self._cycle_desks: dict = {}
        self._cycle_seated: dict = {}
        self._cycle_answered: set = set()
        for notice in notices:
            table = notice.payload.get("table")
            if table == "surface_observations":
                # A finished observation landed (GR
                # #2180): the sweep runs in this
                # cycle, on the standing state.
                self._sweep_observed(result)
                continue
            if table != "workers":
                result.no_row += 1
                continue
            self._transact(
                lambda notice=notice: self._refill(
                    result, int(notice.payload.get("id") or 0)))
        # The standing-rows derivation (GR #2252):
        # the cycle's candidates do not end at the
        # notices it was handed — the finishes and
        # stops the standing rows state derive here,
        # before the discharge consumption reads the
        # cycle's outcomes.
        self._sweep_derived(result)
        self._dispose_discharge_wakes(result)
        return result

    # -- the discharge wakes' consumption (GR #1890) --
