from __future__ import annotations
from domainassignkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainassign, domainschema  # noqa: E402


class DomainAssignPostgres_part4:
    def test_assign_grouping_in_takes_the_grouping_whole(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        _umbrella, members = self._grouping(repo, 1920, [1921, 1922])
        trees = [self._tree(repo, "wt-1"), self._tree(repo, "wt-2")]
        self.db.commit()
        grouping = domainassign.staged_grouping(self.db, seat)
        seating = domainassign.assign_grouping_in(self.db, seat, grouping)
        self.assertIsNone(seating.leg)
        self.assertEqual(
            [a.issue_id for a in seating.assignments], members)
        # The take stands in this transaction only: the
        # caller's rollback undoes the whole grouping —
        # every claim, tree, and Job together.
        self.db.rollback()
        for member in members:
            self.assertEqual(
                self.db.execute(
                    "SELECT claimed_by FROM issues WHERE id = %s",
                    (member,)
                ).fetchone()[0],
                None,
            )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records")
            .fetchone()[0],
            0,
        )
        # The caller's commit stands it, whole: both
        # claims, both Jobs, both trees named back.
        grouping = domainassign.staged_grouping(self.db, seat)
        seating = domainassign.assign_grouping_in(self.db, seat, grouping)
        self.db.commit()
        self.assertEqual(len(seating.assignments), 2)
        for assignment, member, tree in zip(
                seating.assignments, members, trees):
            self.assertEqual(assignment.issue_id, member)
            self.assertEqual(
                self.db.execute(
                    "SELECT claimed_by FROM issues WHERE id = %s",
                    (member,)
                ).fetchone()[0],
                seat,
            )
            self.assertEqual(
                self.db.execute(
                    "SELECT state, job_id FROM worktree_queue"
                    " WHERE id = %s", (tree,)
                ).fetchone(),
                ("taken", assignment.job_id),
            )

    def test_assign_grouping_in_falls_together_on_a_member_leg(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        _umbrella, members = self._grouping(repo, 1930, [1931, 1932])
        # One tree for two members: the second member's
        # take stands on the head-unprepared leg, and
        # the first member's claim falls with the
        # caller's rollback — the grouping is never
        # seated in part.
        self._tree(repo, "wt-1")
        self.db.commit()
        grouping = domainassign.staged_grouping(self.db, seat)
        seating = domainassign.assign_grouping_in(self.db, seat, grouping)
        self.db.rollback()
        self.assertEqual(seating.assignments, ())
        self.assertEqual(seating.leg, domainassign.LEG_HEAD_UNPREPARED)
        self.assertEqual(seating.member_issue_id, members[1])
        for member in members:
            self.assertEqual(
                self.db.execute(
                    "SELECT claimed_by FROM issues WHERE id = %s",
                    (member,)
                ).fetchone()[0],
                None,
            )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records")
            .fetchone()[0],
            0,
        )

    def test_the_queue_takes_stand_as_their_own_acts(self):
        repo = self._repo()
        tree = self._tree(repo)
        taken = domainassign.take_worktree_entry(self.db, repo)
        self.assertEqual(taken["id"], tree)
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM worktree_queue WHERE id = %s", (tree,)
            ).fetchone()[0],
            "taken",
        )
        self.assertIsNone(domainassign.take_worktree_entry(self.db, repo))
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind)"
            " VALUES ('gpu', 'job') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        got = domainassign.take_resource_entry(self.db, "gpu")
        self.assertEqual(got["id"], entry)
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM resource_queue WHERE id = %s", (entry,)
            ).fetchone()[0],
            "started",
        )
        self.assertIsNone(domainassign.take_resource_entry(self.db, "gpu"))


if __name__ == "__main__":
    unittest.main()
