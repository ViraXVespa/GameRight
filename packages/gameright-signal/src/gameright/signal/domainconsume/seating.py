from __future__ import annotations

"""  (``domainassign.assign_grouping_in``): the grouping
  is taken whole — every member standing open claimed,
  a tree per member, the line's gate taken once, a Job
  per member — and the seating and its outcome stand
  or fall together, a failed leg rolling the whole
  take back while the outcome still lands. The outcome
  stands as a delivery in the outbox, addressed to the
  desk — ``seat.refilled`` naming the seated worker,
  the grouping, its members, their Jobs, and their
  trees, or ``seat.unfilled`` naming the reason: no
  seat waiting, no grouping standing for the desk, the
  head grouping standing unready on its record, the
  reserve held, or the draw's own leg (the desk's
  holds at the cap; a member standing blocked or
  otherwise unclaimable in its own right; a member's
  preparation incomplete — the member named, and
  nothing filled past the grouping; no gate entry
  standing; a concurrent take). The reserve is the
  cap's last seat: the loop refills while the desk's
  holds after the refill would stand at or below
  cap − 1, and the refill that would take the last
  seat proceeds only when the grouping stands priority
  (the Priority field's threshold standing on the
  umbrella or any member, GR #3187) — where no cap stands on the
  admitting entry, no reserve stands either. The
  relay's parked state composes by its standing form
  (GR #1821): a worker carrying ``direction_relay_id``
  stands parked (``direction_requested`` in the read
  layer) — a closing worker carrying the flag triggers
  no refill, its outcome standing named as held for
  the wait, and a parked worker is never a refill
  candidate. The outcome's refs carry the movement's
  key (the freed worker and its finish's version), and
  a re-wake of the same finish dedupes against the
  standing row, delivered or not — the act it records
  happened once. An unfilled outcome is also the
  wake surface's fourth class (GR #1855): its wake
  row lands in the outcome's own transaction and
  its notice fires on the wake channel, so the
  exception reaches the orchestrator in the chain's
  own form — the loop's record, announced, with no
  second detector standing beside the loop. The
"""
from .. import domainassign
from .results import Refilled


class SeatGrouping:
    def _seat_grouping(self, result, freed, source_key, desk, seat,
                      door, queue, grouping, umbrella_ref):
        self.db.execute("SAVEPOINT refill_act")
        try:
            seating = domainassign.assign_grouping_in(
                self.db, int(seat["id"]), grouping,
                door=door, queue=queue)
        except domainassign.AssignmentRefusal as refusal:
            self.db.execute("ROLLBACK TO SAVEPOINT refill_act")
            self.db.execute("RELEASE SAVEPOINT refill_act")
            self._unfilled(
                result, desk, freed, source_key, "refused",
                f"{freed['name']}'s seat stands unfilled: "
                f"{refusal}")
            return
        if not seating.assignments:
            self.db.execute("ROLLBACK TO SAVEPOINT refill_act")
            self.db.execute("RELEASE SAVEPOINT refill_act")
            member = next(
                (m for m in grouping.members
                 if m.issue_id == seating.member_issue_id), None)
            member_ref = self._member_ref(
                seating.member_repository_id,
                seating.member_issue_number)
            detail = {
                domainassign.LEG_AT_CAP: (
                    f"the grouping {umbrella_ref} would carry "
                    f"{desk}'s holds past the admitting entry's "
                    f"seat cap — the draw takes no more"),
                domainassign.LEG_CONTENDED: (
                    f"the grouping {umbrella_ref}'s member "
                    f"{member_ref} stood under a concurrent "
                    f"take — the seat stands unfilled this wake"),
                domainassign.LEG_MEMBER_STANDING: (
                    f"the grouping {umbrella_ref}'s member "
                    f"{member_ref} "
                    f"{self._member_standing(member) if member else 'no longer stands claimable'}"
                    f" — the grouping seats whole or not at "
                    f"all, and the refill fills nothing past it"),
                domainassign.LEG_HEAD_UNPREPARED: (
                    f"the grouping {umbrella_ref}'s member "
                    f"{member_ref} stands claimable but no "
                    f"dispatch-born worktree stands for its "
                    f"repository — its dispatch is "
                    f"incomplete, and the refill fills nothing "
                    f"past the grouping"),
                domainassign.LEG_GATE_EMPTY: (
                    f"no entry stands queued in the {queue} "
                    f"queue for the freed seat's line — the "
                    f"seat stands unfilled"),
            }[seating.leg]
            extra = {"grouping_ref": umbrella_ref,
                     "grouping_issue_id": grouping.umbrella_id}
            if seating.member_issue_id is not None:
                extra["member_issue_id"] = seating.member_issue_id
            self._unfilled(
                result, desk, freed, source_key, seating.leg,
                f"{freed['name']}'s seat stands unfilled: {detail}",
                extra)
            return
        self.db.execute("RELEASE SAVEPOINT refill_act")
        member_refs = tuple(
            self._member_ref(got.repository_id, got.issue_number)
            for got in seating.assignments)
        job_ids = tuple(got.job_id for got in seating.assignments)
        trees = [got.worktree_name for got in seating.assignments]
        self._record(
            result, desk, "seat.refilled",
            f"{freed['name']}'s seat refilled: {seat['name']} "
            f"takes the grouping {umbrella_ref} whole — "
            f"{', '.join(member_refs)} (Jobs "
            f"{', '.join(str(j) for j in job_ids)}, trees "
            f"{', '.join(trees)})",
            {"freed_worker": freed["name"],
             "freed_worker_id": int(freed["id"]),
             "seated_worker": seat["name"],
             "seated_worker_id": int(seat["id"]),
             "grouping_ref": umbrella_ref,
             "grouping_issue_id": grouping.umbrella_id,
             "member_refs": list(member_refs),
             "job_ids": list(job_ids),
             "worktrees": trees,
             "source_key": source_key},
            Refilled(freed["name"], seat["name"], umbrella_ref,
                     member_refs, job_ids))
