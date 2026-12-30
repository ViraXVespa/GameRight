from __future__ import annotations

"""  cycle's end is also where the wake surface's
  discharge class is consumed (GR #1890): a
  ``grouping-discharged`` wake (domainwake) names a
  grouping its desk's draw can now reach, and the
  draw's occasion is the read the wake disposes
  against — acted where this cycle seated the
  grouping, no-act with the grouping's standing in
  plain words where the cycle answered its desk
  without seating it, and left standing where the
  cycle held no occasion at its desk at all. The loop
  also carries the shadow mode (GR #1187, slice S1
  under GR #1925; the machinery is
  :mod:`domainshadow`): at every finish it answers,
  where a waiting seat stands for the draw, it first
  computes the standing experiment's would-be seating
  — the draw's own acts under a savepoint it always
  rolls back — and lands the computation in the
  assignment record, dispatching nothing; the
  cycle's own outcome then grades that computation
  in the same transaction, and a seating grades
  every older ungraded computation of the desk
  standing against it. The experiment standing is
  the standing draw itself, the control the design
  record names; the loop's seating is untouched by
  the computation, and the record is the only trace
  it leaves. A finish with no recipient — a worker
  no desk's relation names, a desk root's own close —
  writes no row and stands named in the cycle's
  result, under the router's refusal discipline. The
  loop is notice-driven, as every consumer here
  stands: a finish whose notice no listener stood for
  leaves its seat to the desk's hand, the build's
  bound stated rather than discovered. The trigger
  fires on every finish, at capacity or below —
  capacity is where its absence was felt, not a
  condition of its firing.
"""
from .. import (domainassign, domainorder,
               domainshadow, domainwake)
from .results import WakeDisposition


class DischargeWakes:
    def _grouping_desk(self, repository_id):
        """The desk a repository's groupings answer to,
        from the assignments table's relations, as the
        router reads them: the entry naming the
        repository first, an unbound entry next; None
        where no relation names the repo."""
        row = self._row(
            """
            SELECT root_name FROM standing_relations
            WHERE repository_id = %s OR repository_id IS NULL
            ORDER BY (repository_id IS NULL), id LIMIT 1
            """,
            (repository_id,),
        )
        return row["root_name"] if row else None

    def _discharge_standing(self, umbrella_id, umbrella_ref,
                            desk, outcome):
        """The grouping's standing at this read, in
        plain words — the no-act reason a discharge
        wake ends in when the draw did not seat it.
        The standing is read, not inferred: the
        grouping's own row on the board's composition,
        its members' claims and blocks, and only then
        the desk's outcome at this occasion."""
        standing = self._row(
            "SELECT ready, open_members FROM standing_groupings"
            " WHERE id = %s",
            (umbrella_id,),
        )
        if standing is None:
            return (f"the grouping {umbrella_ref} no longer stands"
                    " on the board's record — its umbrella stands"
                    " closed or memberless, and no draw can take it")
        if not standing["ready"]:
            return (f"the grouping {umbrella_ref} stands named"
                    " unready on its record at triage — the draw"
                    " fills nothing past it")
        members = self._rows(
            """
            SELECT mr.owner || '/' || mr.name AS mrepo, m.number,
                   m.state, m.claimed_by,
                   br.owner || '/' || br.name AS brepo, b.number
                   AS bnumber
            FROM issues m
            JOIN repositories mr ON mr.id = m.repository_id
            LEFT JOIN issues b ON b.id = m.blocked_by
            LEFT JOIN repositories br ON br.id = b.repository_id
            WHERE m.parent_id = %s ORDER BY m.id
            """,
            (umbrella_id,),
        )
        for member in members:
            member_ref = f"{member['mrepo']}#{member['number']}"
            if member["claimed_by"] is not None:
                return (f"the grouping {umbrella_ref}'s member"
                        f" {member_ref} stands claimed — the"
                        " grouping seats whole or not at all")
            if member["bnumber"] is not None:
                return (f"the grouping {umbrella_ref}'s member"
                        f" {member_ref} stands blocked by"
                        f" {member['brepo']}#{member['bnumber']}")
        if not standing["open_members"]:
            return (f"no member of the grouping {umbrella_ref}"
                    " stands open — its work stands done")
        kind, refs = outcome
        if kind == "seat.refilled":
            return (f"the grouping {umbrella_ref} stands ready on"
                    f" its record; the draw seated"
                    f" {refs.get('grouping_ref', 'another grouping')}"
                    " ahead of it in the record's order at this"
                    " occasion")
        return (f"the grouping {umbrella_ref} stands ready on its"
                f" record; {desk}'s refill at this occasion stood"
                f" unfilled ({refs.get('reason', 'no seat')}) — the"
                " grouping awaits its desk's next seat")

    def _dispose_discharge_wakes(self, result):
        """The discharge class's consumption: the
        draw's occasion is the read a grouping-
        discharged wake disposes against (GR #1890,
        under GR #1855's disposition discipline). A
        wake whose grouping this cycle seated ends
        acted; a wake at a desk this cycle answered
        ends no-act with the grouping's standing in
        plain words; a wake whose desk saw no draw
        occasion this cycle stands undisposed, for
        its own desk's next occasion — the disposition
        is never written against a read that did not
        happen. The enumeration commits first and
        each wake's disposition runs in its own
        transaction (GR #2867): the occasion it reads
        is the cycle's own memory — the seatings and
        answers this cycle recorded — which the
        commits do not touch, and the standing the
        no-act reason names is read at the wake's own
        act."""
        wakes = self._rows(
            "SELECT id, issue_id, refs FROM wake_entries"
            " WHERE kind = %s AND disposition IS NULL ORDER BY id",
            (domainwake.KIND_GROUPING_DISCHARGED,),
        )
        self.db.commit()
        for wake in wakes:
            self._transact(
                lambda wake=wake:
                self._dispose_discharge_wake(result, wake))

    def _dispose_discharge_wake(self, result, wake):
        """One discharge wake's disposition, in its
        own transaction: the occasion judged from the
        cycle's memory, the standing read at the act,
        the disposition written against both."""
        refs = wake["refs"] or {}
        umbrella_ref = (f"{refs.get('repo', '?')}"
                        f"#{refs.get('number', '?')}")
        umbrella_id = int(wake["issue_id"])
        if umbrella_id in self._cycle_seated:
            reason = ("the draw seated it at this occasion — "
                      + self._cycle_seated[umbrella_id])
            domainwake.dispose_wake_in(
                self.db, int(wake["id"]), "acted", reason=reason)
            result.discharges.append(WakeDisposition(
                int(wake["id"]), umbrella_ref, "acted", reason))
            return
        row = self._row(
            "SELECT repository_id FROM issues WHERE id = %s",
            (umbrella_id,))
        desk = (self._grouping_desk(row["repository_id"])
                if row else None)
        if desk is None or desk not in self._cycle_desks:
            return
        reason = self._discharge_standing(
            umbrella_id, umbrella_ref, desk,
            self._cycle_desks[desk])
        domainwake.dispose_wake_in(
            self.db, int(wake["id"]), "no-act", reason=reason)
        result.discharges.append(WakeDisposition(
            int(wake["id"]), umbrella_ref, "no-act", reason))
