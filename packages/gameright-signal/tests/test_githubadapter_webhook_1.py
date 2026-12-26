from githubadapterkit import *  # noqa: F401,F403
import unittest


class WebhookIssuesTest(unittest.TestCase):
    def test_open_close_reopen(self):
        for action, want in (("opened", "issue.opened"), ("closed", "issue.closed"),
                             ("reopened", "issue.reopened")):
            events = gw.events_from_webhook(CONFIG, "issues", issue_payload(action), observed_at=NOW)
            self.assertEqual(types(events), [want])
            event = events[0]
            self.assertEqual(event.provenance, "observed")
            self.assertEqual(event.ingress, "github-webhook")
            self.assertEqual(event.repo, DD)
            self.assertEqual(event.refs["issue"], 7)

    def test_opened_key_stamps_created_at(self):
        events = gw.events_from_webhook(
            CONFIG, "issues",
            issue_payload("opened", created="2026-12-17T04:00:00Z", updated="2026-12-17T04:00:00Z"),
            observed_at=NOW)
        self.assertIn("@2026-12-17T04:00:00Z", events[0].source_key)

    def test_closed_key_stamps_closed_at(self):
        events = gw.events_from_webhook(
            CONFIG, "issues",
            issue_payload("closed", state="closed", closed_at="2026-12-17T06:00:00Z",
                          updated="2026-12-17T07:00:00Z"),
            observed_at=NOW)
        self.assertIn("@2026-12-17T06:00:00Z", events[0].source_key)

    def test_claim_label_on_label_board(self):
        events = gw.events_from_webhook(
            CONFIG, "issues", issue_payload("labeled", label="claimed"), observed_at=NOW)
        self.assertEqual(types(events), ["claim.taken"])
        events = gw.events_from_webhook(
            CONFIG, "issues", issue_payload("unlabeled", label="claimed"), observed_at=NOW)
        self.assertEqual(types(events), ["claim.released"])

    def test_claim_label_ignored_on_comment_board(self):
        events = gw.events_from_webhook(
            CONFIG, "issues", issue_payload("labeled", label="claimed", repo=GR), observed_at=NOW)
        self.assertEqual(events, [])

    def test_gate_label_change(self):
        events = gw.events_from_webhook(
            CONFIG, "issues", issue_payload("labeled", label="blocked"), observed_at=NOW)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["label"], "blocked")
        self.assertEqual(events[0].refs["change"], "added")
        events = gw.events_from_webhook(
            CONFIG, "issues", issue_payload("unlabeled", label="blocked"), observed_at=NOW)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["change"], "removed")

    def test_unsubscribed_action_derives_nothing(self):
        events = gw.events_from_webhook(CONFIG, "issues", issue_payload("edited"), observed_at=NOW)
        self.assertEqual(events, [])


class WebhookCommentsTest(unittest.TestCase):
    def test_ordinary_comment(self):
        events = gw.events_from_webhook(CONFIG, "issue_comment", comment_payload(), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created"])
        self.assertEqual(events[0].refs["author"], "SomeWorker")

    def test_principal_comment_is_first_class(self):
        events = gw.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(author="ViraXVespa"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "principal.commented"])

    def test_no_principal_declared_no_principal_event(self):
        # The shipped default declares nobody: the same author
        # under a config with no principal_login is an ordinary
        # comment. The person is the deployment's to declare,
        # never the vocabulary's to assume.
        bare = ga.AdapterConfig(repos=(DD, GR))
        events = gw.events_from_webhook(
            bare, "issue_comment", comment_payload(author="ViraXVespa"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created"])

    def test_principal_review_comment_is_first_class(self):
        payload = comment_payload(author="ViraXVespa")
        payload["pull_request"] = {"number": 9}
        events = gw.events_from_webhook(
            CONFIG, "pull_request_review_comment", payload, observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "principal.commented"])
        self.assertEqual(events[0].refs["pr"], 9)

    def test_claim_comment_on_comment_board(self):
        events = gw.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(body="/claim\nAgent: a seat"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "claim.taken"])

    def test_release_comment_on_comment_board(self):
        events = gw.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(body="/release\nAgent: a seat"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "claim.released"])

    def test_claim_comment_ignored_on_label_board(self):
        events = gw.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(body="/claim\nAgent: a seat", repo=DD),
            observed_at=NOW)
        self.assertEqual(types(events), ["comment.created"])


class WebhookPullRequestsTest(unittest.TestCase):
    def test_open_update_merge_close(self):
        self.assertEqual(
            types(gw.events_from_webhook(CONFIG, "pull_request", pr_payload("opened"), observed_at=NOW)),
            ["pr.opened"])
        events = gw.events_from_webhook(CONFIG, "pull_request", pr_payload("synchronize"), observed_at=NOW)
        self.assertEqual(types(events), ["pr.updated"])
        self.assertIn("abc1234", events[0].source_key)
        self.assertEqual(
            types(gw.events_from_webhook(
                CONFIG, "pull_request",
                pr_payload("closed", merged=True, merged_at="2026-12-17T05:20:00Z"),
                observed_at=NOW)),
            ["pr.merged"])
        self.assertEqual(
            types(gw.events_from_webhook(CONFIG, "pull_request", pr_payload("closed"), observed_at=NOW)),
            ["pr.closed"])
