from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from domainwritekit import REPO, _issue, _payload


class DomainWritePostgres_part3:
    def test_a_moved_head_turns_the_check_set_over(self):
        """GR #1899: the check set is one head's runs.
        A delivery moving the row's head turns the set
        over — the old head's facts leave the judged
        set, a fact already attributed to the new head
        (a run that landed early, by name) stays — and
        a delivery naming no head leaves the standing
        head, and its set, untouched."""
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": [{"number": 1771,
                                  "head": {"sha": "abc1234"}}]}
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run))
        early = dict(run, name="floor", head_sha="bbbb2222")
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=early))
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(sorted(checks), ["floor", "prove"])
        # The head moves: only the new head's fact stays.
        self.writer.github_webhook(
            "pull_request",
            _payload("synchronize",
                     pull_request=self._pr(sha="bbbb2222")))
        row = self._one(
            "SELECT head, checks FROM pull_requests WHERE number = 1771")
        self.assertEqual(row[0], "bbbb2222")
        self.assertEqual(sorted(row[1]), ["floor"])
        # A delivery naming no head states nothing
        # about it: the standing head stands.
        headless = self._pr()
        headless["head"] = {}
        self.writer.github_webhook(
            "pull_request",
            _payload("edited", pull_request=headless))
        self.assertEqual(
            self._one("SELECT head FROM pull_requests"
                      " WHERE number = 1771")[0], "bbbb2222")

    def test_blocked_by_lands_from_its_event(self):
        payload = _payload(
            "blocked_by_added",
            blocked_issue=_issue(1765), blocking_issue=_issue(1700),
            blocked_issue_id=111, blocking_issue_id=222,
            blocking_issue_repo={"full_name": REPO})
        writes = self.writer.github_webhook("issue_dependencies", payload)
        self.assertEqual(writes, ["issue.blocked_by", "wake.blocker-card"])
        blocker = self._one(
            "SELECT b.number FROM issues i JOIN issues b"
            " ON b.id = i.blocked_by WHERE i.number = 1765")
        self.assertEqual(blocker[0], 1700)
        # Redelivery: the same relation, no error.
        self.writer.github_webhook("issue_dependencies", payload)
        self.assertEqual(self._count("issues"), 2)
        # The removal clears it where it names that blocker.
        writes = self.writer.github_webhook(
            "issue_dependencies",
            _payload("blocked_by_removed",
                     blocked_issue=_issue(1765),
                     blocking_issue=_issue(1700),
                     blocking_issue_repo={"full_name": REPO}))
        self.assertEqual(
            writes,
            ["wake.blocker-card.disposed", "issue.blocked_by_cleared"])
        self.assertEqual(
            self._one("SELECT blocked_by FROM issues WHERE number = 1765"),
            (None,))

    def test_parentage_lands_from_its_event(self):
        payload = _payload(
            "parent_issue_added",
            sub_issue=_issue(1765), parent_issue=_issue(1763),
            sub_issue_id=111, parent_issue_id=333,
            parent_issue_repo={"full_name": REPO})
        writes = self.writer.github_webhook("sub_issues", payload)
        self.assertEqual(writes, ["issue.parent"])
        row = self._one(
            "SELECT p.number, i.level FROM issues i JOIN issues p"
            " ON p.id = i.parent_id WHERE i.number = 1765")
        self.assertEqual(row, (1763, 1))
        writes = self.writer.github_webhook(
            "sub_issues",
            _payload("parent_issue_removed",
                     sub_issue=_issue(1765), parent_issue=_issue(1763),
                     parent_issue_repo={"full_name": REPO}))
        self.assertEqual(writes, ["issue.parent_cleared"])
        self.assertEqual(
            self._one("SELECT parent_id, level FROM issues WHERE number = 1765"),
            (None, 0))

    def test_worker_lifecycle_writes_worker_and_job(self):
        self._seed_issue()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": "GameRight desk"},
            label="the write side")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened", "work_record.opened"])
        row = self._one(
            "SELECT standing, current_item FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row, ("open", f"{REPO}#1765"))
        # The parent joined by name, at its derived level.
        levels = dict(self.db.execute(
            "SELECT name, level FROM workers").fetchall())
        self.assertEqual(levels, {"GameRight desk": 0, "gr-seat-a": 1})
        # A redelivered start opens no second Job.
        self.writer.worker_event(started)
        self.assertEqual(self._count("work_records"), 1)
        finished = self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "proof_ref": "PR #1771",
                  "parent": "GameRight desk"})
        writes = self.writer.worker_event(finished)
        self.assertEqual(writes, ["worker.finished", "work_record.closed"])
        job = self._one(
            "SELECT outcome, proof, finished_at IS NOT NULL"
            " FROM work_records")
        self.assertEqual(job, ("finished", "PR #1771", True))
        self.assertEqual(
            self._one("SELECT standing FROM workers WHERE name = 'gr-seat-a'")[0],
            "finished")

    def test_refless_lifecycle_stands_and_closes_on_its_finish(self):
        """GR #1578: a lifecycle naming no issue — the
        investigation seat whose filing does not yet
        exist. Its start stands the row open under its
        label and opens no Job (the Job's item is a
        foreign key, not a string), and its finish
        closes the row on its own matching: the
        ref-less record is refused an end by nothing
        in the write path."""
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-probe",
            sub_contact="GameRight", door="signal.ingress",
            refs={}, label="the investigation")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened"])
        row = self._one(
            "SELECT standing, current_item FROM workers"
            " WHERE name = 'gr-seat-probe'")
        self.assertEqual(row, ("open", "the investigation"))
        self.assertEqual(self._count("work_records"), 0)
        finished = self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-probe",
            sub_contact="GameRight", door="signal.ingress",
            refs={})
        writes = self.writer.worker_event(finished)
        self.assertEqual(writes, ["worker.finished"])
        self.assertEqual(
            self._one("SELECT standing FROM workers"
                      " WHERE name = 'gr-seat-probe'")[0],
            "finished")
        self.assertEqual(self._count("work_records"), 0)

    def test_refless_finish_carrying_the_filed_ref_writes_the_job_whole(self):
        """GR #1578 with GR #2135: the investigation
        seat's finish, emitted once its work has filed,
        carries the filed ref — and the finish writes
        the engagement whole from it, the start having
        opened no Job for the ref to close."""
        self._seed_issue()
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-probe",
            sub_contact="GameRight", door="signal.ingress",
            refs={}, label="the investigation"))
        finished = self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-probe",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765",
                  "proof_ref": "GR #1578"})
        writes = self.writer.worker_event(finished)
        self.assertEqual(
            writes, ["worker.finished", "work_record.written"])
        job = self._one(
            "SELECT outcome, proof, finished_at IS NOT NULL"
            " FROM work_records")
        self.assertEqual(job, ("finished", "GR #1578", True))
        self.assertEqual(
            self._one("SELECT standing FROM workers"
                      " WHERE name = 'gr-seat-probe'")[0],
            "finished")

    def test_finish_clears_the_workers_held_claims(self):
        for number in (1765, 1766, 1767):
            self.writer.github_webhook(
                "issues", _payload("opened", issue=_issue(number)))
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""}, label="x"))
        self._claim_for("gr-seat-a", 1765)
        self._claim_for("gr-seat-a", 1766)
        self.writer.github_webhook(
            "issue_comment",
            self._comment_payload("/claim", author="seat-b", number=1767))
        writes = self._finish()
        # The finish's own writes, then one release per
        # claim the finisher held — no more, no fewer.
        self.assertEqual(
            writes, ["worker.finished", "work_record.closed",
                     "claim.released", "claim.released"])
        for number in (1765, 1766):
            self.assertEqual(
                self._one("SELECT claimed_by, claimed_at FROM issues"
                          " WHERE number = %s", (number,)), (None, None))
        # Another worker's hold is not the finisher's to
        # clear: seat-b's claim on 1767 stands untouched.
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1767")
        self.assertEqual(holder[0], "seat-b")
        # The twin carries the clear: the claim-holding
        # period of 1765 stands closed in issues_history,
        # under the finisher's name.
        closed = self._one(
            "SELECT count(*) FROM issues_history h JOIN workers w"
            " ON w.id = h.claimed_by WHERE h.number = 1765"
            " AND w.name = 'gr-seat-a' AND upper(h.sys_period) IS NOT NULL")
        self.assertGreaterEqual(closed[0], 1)
