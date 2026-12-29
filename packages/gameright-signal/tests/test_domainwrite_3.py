from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from gameright.signal.githubadapter import AdapterConfig  # noqa: E402
from domainwritekit import REPO, _issue, _payload


class DomainWritePostgres_part2:
    def test_claim_record_comment_takes_for_the_named_claimant(self):
        self._seed_issue()
        body = ("Claimant: gr-seat-a\n"
                "Expected next movement: the build lands\n"
                "By when: 2026-12-22 12:00 CST\n")
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload(body))
        self.assertIn("claim.taken", writes)
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1765")
        self.assertEqual(holder[0], "gr-seat-a")
        self.assertIsNotNone(
            self._one("SELECT claimed_at FROM issues WHERE number = 1765")[0])
        # A take against the live hold by another changes
        # zero rows: the first live hold stands.
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload("/claim", author="other"))
        self.assertIn("claim.take_held_by_another", writes)
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1765")
        self.assertEqual(holder[0], "gr-seat-a")
        # The holder's own release clears the pair; a
        # stranger's release changes nothing (already
        # proven standing above — here the holder acts).
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/release", author="gr-seat-a"))
        self.assertIn("claim.released", writes)
        self.assertEqual(
            self._one("SELECT claimed_by, claimed_at FROM issues"
                      " WHERE number = 1765"), (None, None))

    def test_marker_claim_takes_for_the_author(self):
        self._seed_issue()
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload("/claim", author="seat-b"))
        self.assertIn("claim.taken", writes)
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1765")
        self.assertEqual(holder[0], "seat-b")

    def test_label_board_claim_names_no_holder(self):
        config = AdapterConfig(claim_boards={REPO: "label"})
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()), config=config)
        writes = self.writer.github_webhook(
            "issues",
            _payload("labeled", issue=_issue(labels=("claimed",)),
                     label={"name": "claimed"}),
            config=config)
        self.assertIn("claim.no_holder_named", writes)
        # The label lands; the claim columns do not move.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE number = 1765"),
            (None,))
        labels = [r[0] for r in self.db.execute(
            "SELECT label FROM issue_labels").fetchall()]
        self.assertEqual(labels, ["claimed"])

    def test_pull_request_upsert_and_merge_state(self):
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        row = self._one(
            "SELECT title, state, head FROM pull_requests WHERE number = 1771")
        self.assertEqual(row, ("the write side's PR", "open", "abc1234"))
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=self._pr(state="closed",
                                                     merged=True)))
        self.assertEqual(
            self._one("SELECT state FROM pull_requests WHERE number = 1771")[0],
            "merged")
        self.assertEqual(self._count("pull_requests"), 1)

    def test_pull_request_opening_standings_fold_from_the_read(self):
        """GR #2534, leg 2's write leg: the draft and
        armed standings fold from the record the
        upsert already consumes — the delivery's own
        draft, the read's auto_merge — and the armed
        fact carries the instant it was read standing,
        so a later disarm reads as its own movement
        against it."""
        pr = self._pr()
        pr["draft"] = True
        pr["auto_merge"] = None
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=pr))
        row = self._one(
            "SELECT draft, armed, armed_at FROM pull_requests"
            " WHERE number = 1771")
        self.assertEqual(row, (True, False, None))
        # The arming lands on a later read: the armed
        # standing stands, stamped with the record's
        # own moment.
        pr = self._pr()
        pr["auto_merge"] = {"enabled_by": {"login": "seat"}}
        pr["updated_at"] = "2026-12-22T09:05:00Z"
        self.writer.github_webhook(
            "pull_request", _payload("synchronize", pull_request=pr))
        row = self._one(
            "SELECT draft, armed, armed_at FROM pull_requests"
            " WHERE number = 1771")
        self.assertEqual(row[0], False)
        self.assertEqual(row[1], True)
        self.assertEqual(
            row[2].strftime("%Y-%m-%dT%H:%M:%SZ"),
            "2026-12-22T09:05:00Z")
        # The disarm: the standing falls, the instant
        # it last stood stands — the movement reads
        # against it, not over it.
        pr = self._pr()
        pr["auto_merge"] = None
        pr["updated_at"] = "2026-12-22T11:05:00Z"
        self.writer.github_webhook(
            "pull_request", _payload("synchronize", pull_request=pr))
        row = self._one(
            "SELECT armed, armed_at FROM pull_requests"
            " WHERE number = 1771")
        self.assertEqual(row[0], False)
        self.assertEqual(
            row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
            "2026-12-22T09:05:00Z")

    def test_a_record_carrying_neither_fact_leaves_the_standings(self):
        """A read that states nothing about the draft
        or the arming — the issues endpoint's item is
        the standing shape — manufactures no standing:
        both facts stand where the last stating read
        left them."""
        pr = self._pr()
        pr["draft"] = True
        pr["auto_merge"] = {"enabled_by": {"login": "seat"}}
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=pr))
        bare = self._pr()
        del bare["draft"]
        self.writer.github_webhook(
            "pull_request", _payload("synchronize", pull_request=bare))
        row = self._one(
            "SELECT draft, armed FROM pull_requests"
            " WHERE number = 1771")
        self.assertEqual(row, (True, True))

    def test_check_run_fact_merges_onto_the_pr_row(self):
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": [{"number": 1771,
                                  "head": {"sha": "abc1234"}}]}
        payload = _payload("completed", check_run=run)
        writes = self.writer.github_webhook("check_run", payload)
        self.assertEqual(writes, ["pull_request.checks"])
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(checks, {"prove": {"": {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-22T08:20:00Z",
            "head_sha": "abc1234",
            "started_at": "2026-12-22T08:10:00Z",
            "suite": None, "run_id": None}}})
        # Redelivery: the same fact in place, no error,
        # and a second run's fact merges beside the first.
        self.writer.github_webhook("check_run", payload)
        run2 = dict(run, name="floor", conclusion="failure")
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run2))
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(sorted(checks), ["floor", "prove"])
        self.assertEqual(checks["floor"][""]["conclusion"], "failure")
        self.assertEqual(self._count("pull_requests"), 1)

    def test_check_run_fact_lands_by_head_after_the_merge(self):
        """GR #1852: the delivery's named association is
        computed against the PRs standing open, so it
        ends at the merge — the run's own head_sha is
        the fact that survives, and a delivery naming
        no target still lands its fact on the standing
        row whose head it carries, so the carriage
        follows the runs to their settlement past the
        merge instant (PR #1824's frozen row is the
        finding this cures)."""
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=self._pr(state="closed",
                                                     merged=True)))
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": []}
        writes = self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run))
        self.assertEqual(writes, ["pull_request.checks"])
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(checks, {"prove": {"": {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-22T08:20:00Z",
            "head_sha": "abc1234",
            "started_at": "2026-12-22T08:10:00Z",
            "suite": None, "run_id": None}}})
        # A delivery whose head no standing row carries,
        # naming no target, writes nothing.
        run2 = dict(run, name="floor", head_sha="0000ffff")
        writes = self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run2))
        self.assertEqual(writes, [])
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(sorted(checks), ["prove"])
