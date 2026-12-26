from __future__ import annotations
from domainassignkit import *  # noqa: F401,F403
from gameright.signal import domainassign, domainschema  # noqa: E402


class DomainAssignPostgres_part3:
    def test_assign_next_in_commits_nothing_itself(self):
        _root, seat, _repo, issue, _tree = self._desk()
        seating = domainassign.assign_next_in(self.db, seat)
        self.assertIsNotNone(seating.assignment)
        self.assertIsNone(seating.leg)
        # The seating stands in this transaction only:
        # the caller's rollback undoes the whole act —
        # claim, tree take, and Job together.
        self.db.rollback()
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records").fetchone()[0],
            0,
        )
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM worktree_queue WHERE repository_id = %s",
                (_repo,),
            ).fetchone()[0],
            "prepped",
        )
        # And the caller's commit stands it, whole.
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.commit()
        self.assertEqual(seating.assignment.issue_id, issue)
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            seat,
        )

    def test_assign_next_in_names_its_legs(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        self.db.commit()
        # No claimable work stands: the no-work leg.
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.rollback()
        self.assertIsNone(seating.assignment)
        self.assertEqual(seating.leg, domainassign.LEG_NO_WORK)
        # Work stands, its preparation does not: the
        # head-unprepared leg, naming the head.
        issue = self._issue(repo, 1766)
        self.db.commit()
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.rollback()
        self.assertEqual(seating.leg, domainassign.LEG_HEAD_UNPREPARED)
        self.assertEqual(seating.head_issue_id, issue)
        self.assertEqual(seating.head_issue_number, 1766)
        self.assertEqual(seating.head_repository_id, repo)
        # The claim the act took on the way stood in the
        # caller's transaction and fell with its rollback.
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        # A tree stands, the named gate does not: the
        # gate-empty leg.
        self._tree(repo)
        self.db.commit()
        seating = domainassign.assign_next_in(
            self.db, seat, queue="heavy-cpu")
        self.db.rollback()
        self.assertEqual(seating.leg, domainassign.LEG_GATE_EMPTY)
        self.assertEqual(seating.head_issue_id, issue)

    def test_assign_next_in_names_the_cap_leg(self):
        root = self._worker("GameRight desk")
        seat_a = self._worker("seat-a", parent=root)
        seat_b = self._worker("seat-b", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo, cap=1)
        first = self._issue(repo, 1766)
        second = self._issue(repo, 1767)
        self._tree(repo, "wt-1")
        self._tree(repo, "wt-2")
        self.db.commit()
        got = domainassign.assign_next(self.db, seat_a)
        self.assertIsNotNone(got)
        # The desk's one seat stands filled and a second
        # issue stands claimable with a tree ready: the
        # claim takes nothing, and the leg is the cap —
        # told from no-work by the standing head.
        seating = domainassign.assign_next_in(self.db, seat_b)
        self.db.rollback()
        self.assertIsNone(seating.assignment)
        self.assertEqual(seating.leg, domainassign.LEG_AT_CAP)
        self.assertEqual(seating.head_issue_id, second)

    def test_assign_next_in_names_a_contended_head(self):
        import psycopg

        _root, seat, _repo, issue, _tree = self._desk()
        other = psycopg.connect(self.dsn)
        try:
            other.execute(
                "SELECT id FROM issues WHERE id = %s FOR UPDATE",
                (issue,))
            # The head's row stands locked by another
            # transaction: the claim skips it rather than
            # wait, and the leg names the contention —
            # the work stands and the cap stands open.
            seating = domainassign.assign_next_in(self.db, seat)
            self.db.rollback()
            self.assertIsNone(seating.assignment)
            self.assertEqual(seating.leg, domainassign.LEG_CONTENDED)
            self.assertEqual(seating.head_issue_id, issue)
        finally:
            other.rollback()
            other.close()
        # The lock gone, the same calling seats.
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.rollback()
        self.assertIsNotNone(seating.assignment)

    def test_staged_grouping_reads_the_draw_without_taking(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo, cap=5)
        loose = self._issue(repo, 1766)
        self.db.commit()
        # A loose card is not a grouping: the draw
        # reads none standing.
        self.assertIsNone(domainassign.staged_grouping(self.db, seat))
        umbrella, members = self._grouping(repo, 1900, [1901, 1902])
        head = domainassign.staged_grouping(self.db, seat)
        self.assertEqual(head.umbrella_id, umbrella)
        self.assertEqual(head.umbrella_number, 1900)
        self.assertTrue(head.ready)
        self.assertEqual(
            [m.issue_id for m in head.members], members)
        self.assertEqual(
            [m.issue_id for m in head.open_members], members)
        self.assertEqual(head.desk, "GameRight")
        self.assertEqual(head.seat_cap, 5)
        self.assertEqual(head.holds, 0)
        # The read took nothing.
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s",
                (members[0],)
            ).fetchone()[0],
            None,
        )
        # A member standing claimed is a grouping
        # already taken: it leaves the draw, and no
        # grouping stands in its place here.
        holder = self._worker("seat-b", parent=root)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, members[0]),
        )
        self.db.commit()
        self.assertIsNone(domainassign.staged_grouping(self.db, seat))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s",
                (loose,)
            ).fetchone()[0],
            None,
        )

    def test_staged_grouping_reads_readiness_off_the_record(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        umbrella, _members = self._grouping(
            repo, 1910, [1911], unready=True)
        head = domainassign.staged_grouping(self.db, seat)
        self.assertEqual(head.umbrella_id, umbrella)
        self.assertFalse(head.ready)
        # The naming lifted on the board, the grouping
        # stands prepared — the read follows the record.
        self.db.execute(
            "DELETE FROM issue_labels WHERE issue_id = %s",
            (umbrella,))
        self.db.commit()
        head = domainassign.staged_grouping(self.db, seat)
        self.assertTrue(head.ready)
