from __future__ import annotations

"""- ``sub_issues`` — the parentage relation, the same
  form: ``parent_issue_added`` / ``sub_issue_added``
  set the sub-issue's ``parent_id`` (its level derived
  by the row's own trigger, the Author's two-column
  form), the removed actions clear it where it names
  that parent.
- ``pull_request_review_comment`` — no domain write: a
  review comment is not state, and its claim form, if
  one were written there, would stand against a pull
  request — the claim's home is the issue row, and a
  pull request's claim is the assignment act's terrain.
  Named here so the family's silence is a stated form,
  not an oversight.
"""
import json

from .. import claiming, domainwake


#: The discharge's notice, in the consumers' own
#: insert form (GR #2271, slice 4): the discharge
#: is a derivation, not an addressed write — its
#: notice stands addressed to the waiting desk the
#: wake's refs name, in the same shape its sibling
#: derivations (the board, refill, and wiring
#: passes) write their rows, and the addressed
#: write holds only addressed writes since the
#: crossing's end retired the desk-addressed form.
_DISCHARGE_NOTICE = (
    "INSERT INTO deliveries (desk, kind, summary, refs)"
    " VALUES (%s, %s, %s, %s) RETURNING id"
)


def _refs_dict(refs) -> dict:
    if isinstance(refs, dict):
        return refs
    if isinstance(refs, str) and refs:
        import json
        try:
            loaded = json.loads(refs)
        except ValueError:
            return {}
        return loaded if isinstance(loaded, dict) else {}
    return {}


def _waiting_desk(refs) -> str:
    desk = _refs_dict(refs).get("waiting_desk")
    if not isinstance(desk, str):
        return ""
    return desk.strip()


class WakeDischargeWrites:
    def _discharge_wakes(self, blocker_id, blocker_ref, *,
                         how, surface, member_ids=None):
        """The wake surface's discharge class
        (GR #1890): a write that discharges a staged
        grouping's blocked-by lands its wake in this
        write's own transaction. The members read here
        are the open issues standing blocked by the
        discharged card under an open umbrella — a
        staged grouping in the draw's own form. The
        discharge is real in the record first: each
        such member's ``blocked_by`` clears in this
        same transaction (a satisfied relation does
        not stand — the claim derivation reads the
        column as the standing block, and a closed
        blocker blocks nothing on the board this
        record derives from). Then one wake per
        grouping, naming the umbrella as its subject
        and the discharged relation in its refs. A
        discharge with no staged grouping behind it
        — a loose card, a closed umbrella — lands no
        wake and clears nothing: the class is the
        grouping's, and the rest stands as it stood.
        A beginning that recorded a waiting desk writes
        that desk a delivery in the disposal below; the
        delivery is not a grouping wake, and a beginning
        that recorded no desk writes none.
        A grouping already standing an undisposed
        discharge wake for this blocker lands no
        second: the discharge is one fact, however
        many writes carry it.

        The discharge also closes the beginning's own
        record (GR #2134): the wait a blocked-by
        beginning's wake announced ends at this
        discharge, and the discharge is its consuming
        act — the beginning's undisposed blocker-card
        rows for the relation this write ends are
        disposed here, in this transaction, acted,
        whether or not a staged grouping stands behind
        the member. The grouping wake below is a
        different row with a different consumer (the
        draw); the beginning's row ends here."""
        writes = self._dispose_beginning_wakes(
            blocker_id, blocker_ref, how=how,
            member_ids=member_ids)
        rows = self.db.execute(
            "SELECT m.id, u.id"
            " FROM issues m"
            " JOIN issues u ON u.id = m.parent_id"
            " WHERE m.blocked_by = %s AND m.state = 'open'"
            " AND u.state = 'open'"
            " ORDER BY u.id, m.id",
            (blocker_id,),
        ).fetchall()
        if member_ids is not None:
            wanted = {int(m) for m in member_ids}
            rows = [row for row in rows if int(row[0]) in wanted]
        if not rows:
            return writes
        by_umbrella: dict[int, list[int]] = {}
        for member_id, umbrella_id in rows:
            by_umbrella.setdefault(int(umbrella_id), []).append(
                int(member_id))
        involved = {int(blocker_id)}
        involved.update(by_umbrella)
        for members in by_umbrella.values():
            involved.update(members)
        refs_by_id = {
            int(row[0]): f"{row[1]}#{int(row[2])}"
            for row in self.db.execute(
                "SELECT i.id, r.owner || '/' || r.name, i.number"
                " FROM issues i"
                " JOIN repositories r ON r.id = i.repository_id"
                " WHERE i.id = ANY(%s)",
                (sorted(involved),),
            ).fetchall()
        }
        for umbrella_id, members in sorted(by_umbrella.items()):
            umbrella_ref = refs_by_id[umbrella_id]
            member_refs = [refs_by_id[m] for m in members]
            for member_id in members:
                self.db.execute(
                    "UPDATE issues SET blocked_by = NULL"
                    " WHERE id = %s AND blocked_by = %s",
                    (member_id, blocker_id),
                )
                self._note("issues", member_id,
                           refs_by_id[member_id])
            standing = self.db.execute(
                "SELECT 1 FROM wake_entries"
                " WHERE kind = %s AND issue_id = %s"
                " AND disposition IS NULL"
                " AND refs->>'blocker_issue_id' = %s",
                (domainwake.KIND_GROUPING_DISCHARGED,
                 umbrella_id, str(int(blocker_id))),
            ).fetchone()
            if standing is not None:
                continue
            named = ", ".join(member_refs)
            if how == "blocker-closed":
                subject = (
                    f"{umbrella_ref} stands discharged: {named} "
                    f"stood blocked by {blocker_ref}, which closed")
            else:
                subject = (
                    f"{umbrella_ref} stands discharged: {named} "
                    f"stood blocked by {blocker_ref}, whose "
                    "relation was removed")
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_GROUPING_DISCHARGED,
                subject,
                issue_id=umbrella_id,
                refs={"repo": umbrella_ref.rsplit("#", 1)[0],
                      "number": int(umbrella_ref.rsplit("#", 1)[1]),
                      "umbrella_issue_id": umbrella_id,
                      "member_issue_ids": members,
                      "member_refs": member_refs,
                      "blocker_issue_id": int(blocker_id),
                      "blocker_ref": blocker_ref,
                      "discharged_by": how,
                      "surface": surface})
            self._note_wake(wake_id, umbrella_ref)
            writes.append("wake.grouping-discharged")
        return writes

    def _dispose_beginning_wakes(self, blocker_id, blocker_ref, *,
                                 how, member_ids=None):
        """The beginning's disposal (GR #2134): every
        undisposed blocker-card row the blocked-by
        beginning wrote for the relation this discharge
        ends, disposed in this write's transaction —
        acted, its reason the discharge itself. The
        members are the discharge's own set: the named
        member on a relation's removal, every card
        standing blocked by the blocker on its close.
        The beginning's rows are known by their surface
        (the issue_dependencies entry) — a priority
        entry's blocker-card row on the same card is a
        different wake with a different consumer (main's
        retriage) and stands untouched here."""
        if member_ids is not None:
            members = [int(m) for m in member_ids]
        else:
            members = [int(row[0]) for row in self.db.execute(
                "SELECT id FROM issues WHERE blocked_by = %s",
                (blocker_id,),
            ).fetchall()]
        if not members:
            return []
        rows = self.db.execute(
            "SELECT id, issue_id, refs FROM wake_entries"
            " WHERE kind = %s AND disposition IS NULL"
            " AND issue_id = ANY(%s)"
            " AND refs->>'surface' ="
            " 'github issue_dependencies blocked_by_added'"
            " ORDER BY id",
            (domainwake.KIND_BLOCKER_CARD, members),
        ).fetchall()
        if not rows:
            return []
        ending = ("closed" if how == "blocker-closed"
                  else "was removed")
        reason = (f"the wait it announced ended: {blocker_ref} "
                  f"{ending} — the discharge is the consuming "
                  "act (GR #2134)")
        writes = []
        told: set[tuple[str, int]] = set()
        for wake_id, issue_id, refs in rows:
            desk = _waiting_desk(refs)
            member = int(issue_id)
            if desk and (desk, member) not in told:
                told.add((desk, member))
                body = _refs_dict(refs)
                repo = body.get("repo")
                number = body.get("number")
                member_ref = (f"{repo}#{number}"
                              if repo and number is not None
                              else str(member))
                self.db.execute(
                    _DISCHARGE_NOTICE,
                    (desk, "desk.notice",
                     f"{member_ref} can proceed: it stood"
                     f" blocked by {blocker_ref}, which"
                     f" {ending}",
                     json.dumps(
                         {"issue": member_ref,
                          "blocker": blocker_ref,
                          "cleared_by": how},
                         sort_keys=True)))
                writes.append("delivery.block-cleared")
            domainwake.dispose_wake_in(
                self.db, int(wake_id), "acted", reason=reason)
        writes.append("wake.blocker-card.disposed")
        return writes
