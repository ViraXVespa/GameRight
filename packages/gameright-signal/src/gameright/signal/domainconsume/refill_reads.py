from __future__ import annotations

"""- **The seat-refill loop — built as
  :class:`RefillConsumer` (GR #1826).** The loop the
  three above left open: the assignment act stood, the
  finishes stood as writes, the notice stood as the
  wake — and no consumer closed the path from a finish
  to a refill, so every refill stood prod-driven. The
  Author's test question names the behaviour: at full
  capacity, a worker exits and its seat refills without
  a human prod. The consumer wakes on the domain
  channel; a notice naming a workers row that stands
  finished is a freed seat, and the cycle draws the
  next prepared grouping for the freed seat's desk —
  the root of the finished worker's parentage chain —
  and for the line its finish closed (the door and the
  resource gate standing on the Job the finish closed,
  as they stood). The draw is the Author's settlement
  (2026-12-22: triage's product is prepared grouping
  assignments, and autoassignment assigns from them):
  the grouping is authored once on the board — an
  umbrella issue whose sub-issues are its members —
  and the layer derives its grouping view from that
  record in the chain's standing one-way form
  (``standing_groupings`` in the read layer;
  ``domainassign.staged_grouping`` reads the same
  derivation for the draw). One source of truth, per
  her ruling: no grouping is authored in this layer,
  and no loose card is drawn — a card standing outside
  every grouping is not the draw's to take. The
  grouping's readiness is read off its own record: an
  umbrella carrying triage's unready naming stands
  unready, and the refill names it and fills nothing
  past it — unreadiness is triage's unfinished work,
  never the refill's discovery. A waiting seat is a
  worker under the desk standing open, holding no open
  Job and no claim, seated in standing order, one
  refill per freed seat. The draw runs in the cycle's
  own transaction, under a savepoint, through its
  in-transaction form
"""
import json
from .. import (claiming, domainassign, domainorder,
               domainshadow, domainwake)
from .results import PRIORITY_LABELS, Unfilled


class RefillReads:
    def _worker_row(self, worker_id):
        return self._row(
            "SELECT id, name, standing, desk_id, desk_name"
            " FROM standing_workers WHERE id = %s",
            (worker_id,))

    def _parked(self, worker_id):
        """The relay's parked state, by its standing
        form (GR #1821): the worker row's relay flag
        standing non-null. The flag is the state; no
        second read of the wait stands here."""
        row = self._row(
            "SELECT direction_relay_id FROM workers WHERE id = %s",
            (worker_id,))
        return row is not None and row["direction_relay_id"] is not None

    def _candidate(self, desk_id):
        """The desk's waiting seat: a worker under the
        desk standing open, holding no open Job and no
        claim, and not parked — the oldest standing
        first, the seats' standing order."""
        return self._row(
            """
            SELECT v.id, v.name FROM standing_workers v
            JOIN workers w ON w.id = v.id
            WHERE v.desk_id = %s AND v.id <> %s
              AND v.standing = 'open'
              AND w.direction_relay_id IS NULL
              AND NOT EXISTS (
                  SELECT 1 FROM work_records j
                  WHERE j.worker_id = v.id
                    AND j.finished_at IS NULL)
              AND NOT EXISTS (
                  SELECT 1 FROM issues i WHERE i.claimed_by = v.id)
            ORDER BY v.id LIMIT 1
            """,
            (desk_id, desk_id))

    def _freed_line(self, worker_id):
        """The line the freed seat stood on: the door
        and the resource gate of the Job its finish
        closed — the worker's latest finished Job —
        standing as they stood. No Job, no line: the
        refill call stands undoored and ungated."""
        job = self._row(
            "SELECT door, resource_queue_id FROM work_records"
            " WHERE worker_id = %s AND finished_at IS NOT NULL"
            " ORDER BY finished_at DESC, id DESC LIMIT 1",
            (worker_id,))
        if job is None:
            return None, None
        queue = None
        if job["resource_queue_id"] is not None:
            entry = self._row(
                "SELECT queue FROM resource_queue WHERE id = %s",
                (job["resource_queue_id"],))
            queue = entry["queue"] if entry else None
        return job["door"] or None, queue

    def _repo_name(self, repository_id):
        row = self._row(
            "SELECT owner, name FROM repositories WHERE id = %s",
            (repository_id,))
        return row["name"] if row else ""

    def _member_ref(self, repository_id, number):
        return f"{self._repo_name(repository_id)}#{number}"

    def _grouping_priority(self, grouping):
        """The grouping stands priority when the board's
        priority vocabulary stands on its record — the
        umbrella or any member carrying it, read off the
        derived labels."""
        ids = [grouping.umbrella_id]
        ids += [m.issue_id for m in grouping.members]
        rows = self._rows(
            "SELECT label FROM issue_labels"
            " WHERE issue_id = ANY(%s)",
            (ids,))
        return any(row["label"] in PRIORITY_LABELS for row in rows)

    def _member_standing(self, member):
        """The member's standing in plain words, for a
        leg that names it: closed, blocked (its blocker
        named), or held."""
        row = self._row(
            """
            SELECT m.state, m.claimed_by,
                   b.number AS blocked_number,
                   b.repository_id AS blocked_repo
            FROM issues m
            LEFT JOIN issues b ON b.id = m.blocked_by
            WHERE m.id = %s
            """,
            (member.issue_id,))
        if row is None:
            return "no longer stands in the record"
        if row["claimed_by"] is not None:
            return "stands held by a live claim"
        if row["state"] != "open":
            return f"stands {row['state']}"
        if row["blocked_number"] is not None:
            return ("stands blocked by "
                    + self._member_ref(row["blocked_repo"],
                                        row["blocked_number"]))
        return "stands open and unclaimable"

    def _record(self, result, desk, kind, summary, refs, outcome):
        # The finish's ground rides the outcome's refs
        # (GR #2180): which path's finish freed the
        # seat, and on the observed path the
        # observation's own key and stamp. The entry
        # sets it per draw, never across one.
        ground = getattr(self, "_finish_ground", None)
        if ground:
            refs = {**refs, **ground}
        self._row(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, kind, summary, json.dumps(refs, sort_keys=True)),
        )
        # The cycle's own account of itself, for the
        # discharge wakes' consumption at the cycle's
        # end (GR #1890): the desks this cycle answered
        # a finish for, their outcomes, and the
        # groupings it seated, by umbrella.
        desks = getattr(self, "_cycle_desks", None)
        if desks is not None:
            desks[desk] = (kind, refs)
            if kind == "seat.refilled":
                self._cycle_seated[int(refs["grouping_issue_id"])] = (
                    summary)
        if kind == "seat.unfilled":
            # The wake surface's unrefilled class (GR
            # #1855), in its composed form: the loop has
            # closed the course, so the class's rows are
            # the loop's own unfilled outcomes announced
            # to main — the wake row lands in the
            # outcome's own transaction, carrying its
            # refs and reason, deduped by the outcome's
            # own key above, and the wake notice fires
            # with it (pg_notify inside a transaction is
            # delivered at its commit, as every notice
            # in this layer is). A filled seat writes
            # no wake row.
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_SEAT_UNREFILLED, summary,
                worker_id=int(refs["freed_worker_id"]), refs=refs)
            self.db.execute(
                "SELECT pg_notify(%s, %s)",
                (domainwake.WAKE_CHANNEL,
                 domainwake.wake_payload(
                     wake_id, str(refs["freed_worker"]))))
        if kind == "seat.refilled":
            result.refilled.append(outcome)
        else:
            result.unfilled.append(outcome)
        # The shadow's grading rides the outcome's own
        # act (GR #1187, slice S1): the computation this
        # cycle made grades against this outcome, and a
        # seating grades the desk's older ungraded
        # computations standing against it — all in the
        # cycle's transaction, beside the outcome row.
        pending = getattr(self, "_shadow_pending", None)
        if pending is not None or kind == "seat.refilled":
            domainshadow.grade_cycle_outcome(
                self.db, desk=desk, kind=kind, summary=summary,
                refs=refs, own_row_id=pending)
            self._shadow_pending = None

    def _unfilled(self, result, desk, freed, source_key,
                  reason, detail, extra=None):
        refs = {"freed_worker": freed["name"],
                "freed_worker_id": int(freed["id"]),
                "reason": reason, "source_key": source_key}
        if extra:
            refs.update(extra)
        self._record(
            result, desk, "seat.unfilled", detail, refs,
            Unfilled(freed["name"], reason, detail))
