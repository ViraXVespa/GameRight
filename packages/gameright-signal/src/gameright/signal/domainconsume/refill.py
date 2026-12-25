from __future__ import annotations

from .. import (claiming, domainassign, domainorder,
               domainshadow, domainwake)
from .notices import DOMAIN, WakeReread
from .results import RefillResult, Refilled
from .refill_reads import RefillReads
from .discharge import DischargeWakes
from .seating import SeatGrouping


class RefillConsumer(WakeReread, RefillReads, DischargeWakes, SeatGrouping):
    """The seat-refill loop in the domain layer
    (GR #1826): a worker's finish write wakes the loop,
    and the freed seat's refill is the grouping draw
    called for its desk, its outcome standing in the
    outbox.

    The consumer wakes on the domain channel alone. A
    notice naming a workers row that stands finished is
    the trigger; a notice naming a worker standing open
    (a start) moves nothing, and a notice naming another
    table is counted, not acted on. The cycle's
    transaction carries the whole act per finish: the
    reads that judge it, the draw itself under a
    savepoint, and the outcome row — so the seating and
    its record stand or fall together.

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
        source_key = f"refill:{worker_id}:{self._version(worker_id)}"
        standing = self._row(
            "SELECT id FROM deliveries"
            " WHERE refs->>'source_key' = %s",
            (source_key,))
        if standing is not None:
            result.deduped += 1
            return
        desk_id = int(freed["desk_id"])
        desk = freed["desk_name"]
        # The shadow's other grading occasion (GR
        # #1187, slice S1): a seating a surface took by
        # its own call stands in work_records with no
        # cycle of the loop's to grade against — the
        # desk's ungraded computations grade against it
        # at the next finish the loop answers for the
        # desk, in this cycle's transaction.
        if self.SHADOW_EXPERIMENT is not None:
            domainshadow.grade_standing_against_record(
                self.db, desk=desk)
        relation = self._row(
            "SELECT 1 AS stands FROM assignments"
            " WHERE root_worker_id = %s LIMIT 1",
            (desk_id,))
        if relation is None:
            result.refusals.append(
                f"no desk's relation names {freed['name']}: "
                f"its root {desk} stands in no assignments "
                f"entry — no recipient stands for its "
                f"refill; no row is written")
            return
        if worker_id == desk_id:
            result.refusals.append(
                f"{freed['name']} stands as its desk's root — "
                f"a desk's own close frees no seat; no row "
                f"is written")
            return
        if self._parked(worker_id):
            self._unfilled(
                result, desk, freed, source_key, "parked",
                f"{freed['name']}'s seat stands unfilled: the "
                f"worker stands parked (direction_requested) — "
                f"its seat does not refill out from under "
                f"its wait")
            return
        seat = self._candidate(desk_id)
        if seat is None:
            self._unfilled(
                result, desk, freed, source_key, "no-seat",
                f"{freed['name']}'s seat stands unfilled: no "
                f"seat stands waiting under {desk} — an open "
                f"worker holding no Job and no claim")
            return
        door, queue = self._freed_line(worker_id)
        # The shadow computation (GR #1187, slice S1):
        # the standing experiment's would-be seating
        # for this freed seat, computed through the
        # draw's own acts under a savepoint the
        # computation always rolls back, and recorded —
        # the loop's own draw below reads the standing
        # state untouched by it, and the outcome grades
        # the computation in its own act (see _record).
        self._shadow_pending = None
        if self.SHADOW_EXPERIMENT is not None:
            self._shadow_pending = domainshadow.compute_and_record(
                self.db, experiment=self.SHADOW_EXPERIMENT,
                desk=desk, freed_worker_id=worker_id,
                seat_worker_id=int(seat["id"]),
                door=door, queue=queue)
        grouping = domainassign.staged_grouping(
            self.db, int(seat["id"]), door=door)
        if grouping is None:
            self._unfilled(
                result, desk, freed, source_key, "no-grouping",
                f"{freed['name']}'s seat stands unfilled: no "
                f"prepared grouping stands for {desk} on "
                f"triage's record — the draw takes groupings "
                f"whole, and none stands for the desk")
            return
        umbrella_ref = self._member_ref(
            grouping.umbrella_repository_id, grouping.umbrella_number)
        if not grouping.ready:
            self._unfilled(
                result, desk, freed, source_key, "grouping-unready",
                f"{freed['name']}'s seat stands unfilled: the "
                f"grouping {umbrella_ref} stands named unready "
                f"on its record at triage — its preparation is "
                f"triage's unfinished work, and the refill "
                f"fills nothing past it",
                {"grouping_ref": umbrella_ref,
                 "grouping_issue_id": grouping.umbrella_id})
            return
        order = domainorder.standing_order(self.db, desk)
        if order is not None:
            exclusion = domainorder.excluded_by(
                self.db, order, grouping)
            if exclusion is not None:
                order_ref = self._member_ref(
                    order.repository_id, order.issue_number)
                self._unfilled(
                    result, desk, freed, source_key, "order",
                    f"{freed['name']}'s seat stands unfilled: "
                    f"the grouping {umbrella_ref} stands "
                    f"outside the pool the standing order "
                    f"{order_ref} constrains seating to — "
                    f"{exclusion}; the order is the reason, "
                    f"and the seat takes nothing past it",
                    {"grouping_ref": umbrella_ref,
                     "grouping_issue_id": grouping.umbrella_id,
                     "order_ref": order_ref,
                     "order_issue_id": order.issue_id})
                return
        open_count = len(grouping.open_members)
        if (grouping.seat_cap is not None
                and grouping.holds < grouping.seat_cap
                and grouping.holds + open_count == grouping.seat_cap
                and not self._grouping_priority(grouping)):
            self._unfilled(
                result, desk, freed, source_key, "reserve",
                f"{freed['name']}'s seat stands unfilled: "
                f"{desk}'s holds stand at {grouping.holds} of "
                f"its cap {grouping.seat_cap} — the grouping "
                f"{umbrella_ref} would take the last seat, "
                f"which stands in reserve for priority work, "
                f"and the grouping does not stand priority",
                {"grouping_ref": umbrella_ref,
                 "grouping_issue_id": grouping.umbrella_id})
            return
        self._seat_grouping(
            result, freed, source_key, desk, seat, door, queue,
            grouping, umbrella_ref)

    # -- the cycle --

    def _act(self, notices, dead):
        result = RefillResult(dead_letters=list(dead))
        self._cycle_desks: dict = {}
        self._cycle_seated: dict = {}

        def cycle():
            for notice in notices:
                if notice.payload.get("table") != "workers":
                    result.no_row += 1
                    continue
                self._refill(result, int(notice.payload.get("id") or 0))
            self._dispose_discharge_wakes(result)
            return result

        return self._transact(cycle)

    # -- the discharge wakes' consumption (GR #1890) --
