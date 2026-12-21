"""The GitHub adapter's webhook intake (github_webhook), and
the cross-path identity: the same movement by webhook and by
poll is one event."""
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


class WebhookCheckRunSettlementTest(unittest.TestCase):
    """The settlement derivation (GR #1479, GR #1538,
    GR #1698): a
    completed check run's delivery judged against the
    head's whole check set, through the verdict core.
    Every settlement emits its record (ci.settled),
    holder-free, before any routing form. A
    settled red emits ci.red; a settled green emits the
    addressed wake (ci.wake) when a holder reader is
    wired and the claims record names a holder — red-
    so-far is a silence, and a delivery alone never
    fabricates a settlement."""

    RED_RUNS = [
        {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
        {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
    ]
    GREEN_RUNS = [
        {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
        {"name": "docs", "status": "completed", "conclusion": "skipped", "suite": 55},
    ]
    SUITES = [{"id": 55, "status": "completed", "expected": 2}]

    def derive(self, payload, reader):
        return gw.events_from_webhook(CONFIG, "check_run", payload,
                                      observed_at=NOW, checks_reader=reader)

    def derive_held(self, payload, reader, holder):
        return gw.events_from_webhook(CONFIG, "check_run", payload,
                                      observed_at=NOW, checks_reader=reader,
                                      holder_reader=holder)

    def test_settled_red_fires_ci_red(self):
        events = self.derive(check_run_payload(), checks_facts(self.RED_RUNS, self.SUITES))
        self.assertEqual(types(events), ["ci.settled", "ci.red"])
        record = events[0]
        # The settlement's record (GR #1698): the fact
        # itself, carrying the whole run set the serve's
        # composition judges from.
        self.assertEqual(record.refs["pr"], 11)
        self.assertEqual(record.refs["verdict"], "red")
        self.assertEqual(record.refs["checks_state"], "failure")
        self.assertEqual(record.refs["head_sha"], "abc1234def")
        self.assertEqual(record.refs["failing"], ["tests"])
        # The run set rides the refs — the journal persists
        # the envelope, never the source record, so the refs
        # are what the serve's composition re-judges.
        self.assertEqual(record.refs["runs"], self.RED_RUNS)
        self.assertEqual(
            record.source_key,
            f"github:{DD}:pr:11:ci.settled:red@abc1234def")
        event = events[1]
        self.assertEqual(event.provenance, "observed")
        self.assertEqual(event.ingress, "github-webhook")
        self.assertEqual(event.repo, DD)
        self.assertEqual(event.refs["pr"], 11)
        self.assertEqual(event.refs["head_sha"], "abc1234def")
        self.assertEqual(event.refs["checks_state"], "failure")
        self.assertEqual(event.refs["failing"], ["tests"])
        self.assertIn("tests (failure)", event.summary)
        # The poll path's own key: the two paths' settled reds
        # are one event to the router.
        self.assertEqual(event.source_key, f"github:{DD}:pr:11:ci.red@abc1234def")

    def test_red_so_far_fires_nothing(self):
        runs = [
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "in_progress", "conclusion": None, "suite": 55},
        ]
        events = self.derive(check_run_payload(), checks_facts(runs, self.SUITES))
        self.assertEqual(events, [])

    def test_a_suite_still_open_fires_nothing(self):
        suites = [{"id": 55, "status": "in_progress", "expected": 2}]
        events = self.derive(check_run_payload(), checks_facts(self.RED_RUNS, suites))
        self.assertEqual(events, [])

    def test_a_suite_count_unmet_fires_nothing(self):
        suites = [{"id": 55, "status": "completed", "expected": 3}]
        events = self.derive(check_run_payload(), checks_facts(self.RED_RUNS, suites))
        self.assertEqual(events, [])

    def test_the_glitch_shape_holds_the_verdict(self):
        # A conclusion riding an uncompleted status: the
        # verdict core's held shape, never fired on.
        runs = [
            {"name": "tests", "status": "in_progress", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
        ]
        events = self.derive(check_run_payload(), checks_facts(runs, self.SUITES))
        self.assertEqual(events, [])

    def test_settled_green_without_a_holder_reader_records_only(self):
        # No holder reader wired: the bare intake's green
        # wakes no one — but its record stands (GR #1698):
        # the holder gate governs addressing, never the fact.
        runs = [
            {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
            {"name": "docs", "status": "completed", "conclusion": "skipped", "suite": 55},
        ]
        events = self.derive(check_run_payload(), checks_facts(runs, self.SUITES))
        self.assertEqual(types(events), ["ci.settled"])
        self.assertEqual(events[0].refs["verdict"], "green")
        self.assertEqual(events[0].refs["checks_state"], "success")

    def test_settled_green_wakes_the_holder(self):
        holder = lambda repo, pr: {"holder": "a seat", "issue": 30}
        events = self.derive_held(check_run_payload(),
                                  checks_facts(self.GREEN_RUNS, self.SUITES), holder)
        self.assertEqual(types(events), ["ci.settled", "ci.wake"])
        event = events[1]
        self.assertEqual(event.provenance, "observed")
        self.assertEqual(event.ingress, "github-webhook")
        self.assertEqual(event.repo, DD)
        self.assertEqual(event.refs["pr"], 11)
        self.assertEqual(event.refs["issue"], 30)
        self.assertEqual(event.refs["holder"], "a seat")
        self.assertEqual(event.refs["checks_state"], "success")
        self.assertEqual(event.refs["head_sha"], "abc1234def")
        self.assertIn("a seat", event.summary)
        self.assertEqual(event.source_key, f"github:{DD}:pr:11:ci.wake@abc1234def")

    def test_settled_green_unheld_records_only(self):
        # The claims record names no holder: silence by
        # addressing for the wake — the record stands
        # regardless (GR #1698).
        events = self.derive_held(check_run_payload(),
                                  checks_facts(self.GREEN_RUNS, self.SUITES),
                                  lambda repo, pr: None)
        self.assertEqual(types(events), ["ci.settled"])

    def test_two_prs_only_the_held_one_wakes(self):
        def holder(repo, pr):
            return {"holder": "a seat", "issue": 30} if pr == 11 else None

        events = self.derive_held(check_run_payload(prs=(11, 12)),
                                  checks_facts(self.GREEN_RUNS, self.SUITES), holder)
        self.assertEqual(types(events), ["ci.settled", "ci.settled", "ci.wake"])
        self.assertEqual(events[2].refs["pr"], 11)

    def test_settled_red_with_a_holder_reader_fires_red_and_its_record(self):
        holder = lambda repo, pr: {"holder": "a seat", "issue": 30}
        events = self.derive_held(check_run_payload(),
                                  checks_facts(self.RED_RUNS, self.SUITES), holder)
        self.assertEqual(types(events), ["ci.settled", "ci.red"])

    def test_no_reader_derives_nothing(self):
        events = gw.events_from_webhook(CONFIG, "check_run", check_run_payload(),
                                        observed_at=NOW)
        self.assertEqual(events, [])

    def test_a_failed_read_derives_nothing(self):
        events = self.derive(check_run_payload(), lambda repo, sha: None)
        self.assertEqual(events, [])

    def test_an_uncompleted_action_never_reads(self):
        def forbidden(repo, sha):
            raise AssertionError("the read was consulted for an uncompleted delivery")

        events = self.derive(check_run_payload(action="created"), forbidden)
        self.assertEqual(events, [])

    def test_a_head_the_pr_left_behind_derives_nothing(self):
        payload = check_run_payload()
        payload["check_run"]["pull_requests"][0]["head"]["sha"] = "someolderhead"
        def forbidden(repo, sha):
            raise AssertionError("the read was consulted for a stale head")

        events = self.derive(payload, forbidden)
        self.assertEqual(events, [])

    def test_two_prs_on_one_head_each_fire(self):
        events = self.derive(check_run_payload(prs=(11, 12)),
                             checks_facts(self.RED_RUNS, self.SUITES))
        self.assertEqual(
            types(events),
            ["ci.settled", "ci.settled", "ci.red", "ci.red"])
        self.assertEqual(
            [e.refs["pr"] for e in events if e.type == "ci.red"], [11, 12])

    def test_a_settlement_flip_on_one_head_records_both(self):
        # The verdict word rides the record's key, so a
        # re-run flip on the same head lands as its own
        # movement instead of colliding with the first
        # settlement's dedupe key (GR #1698).
        green = self.derive(check_run_payload(),
                            checks_facts(self.GREEN_RUNS, self.SUITES))
        red = self.derive(check_run_payload(),
                          checks_facts(self.RED_RUNS, self.SUITES))
        self.assertNotEqual(green[0].dedupe_key, red[0].dedupe_key)
        self.assertEqual(green[0].refs["head_sha"], red[0].refs["head_sha"])


# ----------------------------------------------------------------
# Poll fixtures — the sources.py fixture board. The board's clock
# stamps every mutation, so a step in a test is: set the clock to
# the movement's time, mutate, poll.
# ----------------------------------------------------------------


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


# ----------------------------------------------------------------
# The rollup read and the gh mapping
# ----------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
