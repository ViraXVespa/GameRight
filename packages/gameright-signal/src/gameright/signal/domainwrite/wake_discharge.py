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
from .. import claiming, domainwake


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
        A grouping already standing an undisposed
        discharge wake for this blocker lands no
        second: the discharge is one fact, however
        many writes carry it."""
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
            return []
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
        writes = []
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
