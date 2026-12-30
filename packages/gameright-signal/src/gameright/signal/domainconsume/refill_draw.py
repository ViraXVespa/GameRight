from __future__ import annotations

from .. import domainassign, domainorder, domainshadow


class RefillDraw:
    """The draw itself, composed into the refill
    consumer: one finish's standing judgments in
    their order — the dedupe against the standing
    outcome, the desk relation, the root refusal, the
    parked seat, the candidate, the freed line, the
    grouping's staged-and-ready form, the house
    order, the reserve — and the seating under its
    savepoint, or the unfilled outcome naming why the
    seat stands empty. Both entries (the written
    finish's and the observed finish's) run this
    body; the entries differ only in the key they
    hand it and the ground they set for the record."""

    def _draw(self, result, freed, source_key):
        worker_id = int(freed["id"])
        standing = self._row(
            "SELECT id FROM deliveries"
            " WHERE refs->>'source_key' = %s",
            (source_key,))
        if standing is not None:
            result.deduped += 1
            return
        # The cycle's own answered set (GR #2252): an
        # outcome is not the only answer a draw gives —
        # a refusal writes no row — so the standing-rows
        # derivation reads this set beside the outcomes,
        # and no path answers a finish twice in a cycle.
        answered = getattr(self, "_cycle_answered", None)
        if answered is not None:
            answered.add(source_key)
        desk_id = freed["desk_id"]
        desk = freed["desk_name"]
        # A freed worker the derivation assigns no desk
        # (GR #2825: desk_id stands null where no record
        # assigns one — the row is stated under no desk,
        # never as its own) stands in no desk's relation:
        # the relation refusal below is its outcome, in
        # its own words, and no row is written.
        if desk_id is None:
            result.refusals.append(
                f"no desk's relation names {freed['name']}: "
                f"no desk stands over it in the record — "
                f"the derivation assigns it none; no "
                f"recipient stands for its refill; no row "
                f"is written")
            return
        desk_id = int(desk_id)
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
