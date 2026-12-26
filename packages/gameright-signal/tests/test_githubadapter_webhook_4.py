from githubadapterkit import *  # noqa: F401,F403
import unittest


class CrossPathDedupeTest(unittest.TestCase):
    def test_issue_close_keys_match(self):
        webhook = gw.events_from_webhook(
            CONFIG, "issues",
            issue_payload("closed", state="closed", closed_at="2026-12-17T06:00:00Z",
                          updated="2026-12-17T06:00:00Z"),
            observed_at=NOW)
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        polled, _ = poll(board, state)
        self.assertEqual(webhook[0].dedupe_key, polled[0].dedupe_key)

    def test_claim_taken_keys_match(self):
        webhook = gw.events_from_webhook(
            CONFIG, "issues",
            issue_payload("labeled", label="claimed", updated="2026-12-17T06:00:00Z"),
            observed_at=NOW)
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_issue_labels(DD, 7, ("claimed",))
        polled, _ = poll(board, state)
        self.assertEqual(webhook[0].dedupe_key, polled[0].dedupe_key)

    def test_comment_keys_match(self):
        webhook = gw.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(comment_id="c1"), observed_at=NOW)
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue(repo=GR, number=9))
        state = baselined(board)
        board.now = E("2026-12-17T05:10:00Z")
        board.add_comment(GR, 9, "SomeWorker", "a note")  # the fixture's first comment: id "c1"
        polled, _ = poll(board, state)
        self.assertEqual(webhook[0].dedupe_key, polled[0].dedupe_key)

    def test_source_hash_is_the_record_read(self):
        payload = issue_payload("closed", state="closed")
        events = gw.events_from_webhook(CONFIG, "issues", payload, observed_at=NOW)
        self.assertEqual(events[0].source_hash, hash_record({"issue": payload["issue"]}))

    def test_ci_red_keys_match(self):
        # The settled red by webhook and by poll is one event:
        # the same dedupe key, so the router fires it once
        # whichever path derives it first (GR #1479).
        runs = [
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
        ]
        suites = [{"id": 55, "status": "completed", "expected": 2}]
        webhook = gw.events_from_webhook(
            CONFIG, "check_run", check_run_payload(), observed_at=NOW,
            checks_reader=checks_facts(runs, suites))
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_pr(make_pr(checks="pending"))
        state = baselined(board)
        board.set_pr(DD, 11, checks="failure")
        polled, _ = poll(board, state)
        self.assertEqual(types(polled), ["ci.red"])
        reds = [e for e in webhook if e.type == "ci.red"]
        self.assertEqual(len(reds), 1)
        self.assertEqual(reds[0].dedupe_key, polled[0].dedupe_key)


if __name__ == "__main__":
    unittest.main()
