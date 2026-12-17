"""The GitHub adapter (plan §3.1, issue #952 Tranche 2) — the
adapter of record as ruled on #952's face (2026-12-17).

Fixture-driven throughout: webhook deliveries are built in the
shapes GitHub hands over, and the poll path is driven by
``sources.py``'s fixture board (``FixtureGitHub``), so the
adapter is tested against the same records the live source
returns. No test touches the network. The properties under test
are the contract's, not the fixtures': webhook-first intake with
polling as reconciliation fallback; one source_key per source
movement across both paths, so a movement seen twice fires once;
a comment by Vira as a first-class event (§5 #19); claims read
the way each board carries them (§4.0), taken and released; a
zero-CI conflict named as a conflict, not a CI failure (§5 #6).
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import githubadapter as ga
from gameright.signal.envelope import hash_record
from gameright.signal.sources import FixtureGitHub, IssueRecord, PRRecord

NOW = 1_800_000_000.0
DD = "ViraXVespa/DepthDriver"
GR = "ViraXVespa/GameRight"

CONFIG = ga.AdapterConfig(
    repos=(DD, GR),
    claim_boards={DD: ga.CLAIM_VIA_LABEL, GR: ga.CLAIM_VIA_COMMENT},
)

E = ga.parse_ts  # an ISO string as the epoch the records carry


def types(events):
    return [event.type for event in events]


# ----------------------------------------------------------------
# Webhook fixtures
# ----------------------------------------------------------------


def issue_payload(action, *, number=7, state="open", updated="2026-12-17T05:00:00Z",
                  created="2026-12-17T04:00:00Z", closed_at=None, label=None, repo=DD):
    payload = {
        "action": action,
        "repository": {"full_name": repo},
        "issue": {
            "number": number,
            "title": "A fixture issue",
            "state": state,
            "labels": [],
            "created_at": created,
            "updated_at": updated,
            "closed_at": closed_at,
            "html_url": f"https://github.com/{repo}/issues/{number}",
        },
    }
    if label:
        payload["label"] = {"name": label}
    return payload


def comment_payload(*, author="SomeWorker", body="a note", on_pr=False,
                    comment_id=4242, repo=GR, number=9):
    issue = {"number": number, "title": "A fixture issue"}
    if on_pr:
        issue["pull_request"] = {"url": "https://api.github.com/x"}
    return {
        "action": "created",
        "repository": {"full_name": repo},
        "issue": issue,
        "comment": {
            "id": comment_id,
            "body": body,
            "user": {"login": author},
            "created_at": "2026-12-17T05:10:00Z",
            "html_url": f"https://github.com/{repo}/issues/{number}#issuecomment-{comment_id}",
        },
    }


def pr_payload(action, *, number=11, merged=False, sha="abc1234def",
               merged_at=None, repo=DD):
    return {
        "action": action,
        "repository": {"full_name": repo},
        "pull_request": {
            "number": number,
            "title": "A fixture PR",
            "state": "closed" if action == "closed" else "open",
            "merged": merged,
            "created_at": "2026-12-17T04:30:00Z",
            "updated_at": "2026-12-17T05:20:00Z",
            "merged_at": merged_at,
            "head": {"sha": sha},
            "html_url": f"https://github.com/{repo}/pull/{number}",
        },
    }


class WebhookIssuesTest(unittest.TestCase):
    def test_open_close_reopen(self):
        for action, want in (("opened", "issue.opened"), ("closed", "issue.closed"),
                             ("reopened", "issue.reopened")):
            events = ga.events_from_webhook(CONFIG, "issues", issue_payload(action), observed_at=NOW)
            self.assertEqual(types(events), [want])
            event = events[0]
            self.assertEqual(event.provenance, "observed")
            self.assertEqual(event.ingress, "github-webhook")
            self.assertEqual(event.repo, DD)
            self.assertEqual(event.refs["issue"], 7)

    def test_opened_key_stamps_created_at(self):
        events = ga.events_from_webhook(
            CONFIG, "issues",
            issue_payload("opened", created="2026-12-17T04:00:00Z", updated="2026-12-17T04:00:00Z"),
            observed_at=NOW)
        self.assertIn("@2026-12-17T04:00:00Z", events[0].source_key)

    def test_closed_key_stamps_closed_at(self):
        events = ga.events_from_webhook(
            CONFIG, "issues",
            issue_payload("closed", state="closed", closed_at="2026-12-17T06:00:00Z",
                          updated="2026-12-17T07:00:00Z"),
            observed_at=NOW)
        self.assertIn("@2026-12-17T06:00:00Z", events[0].source_key)

    def test_claim_label_on_label_board(self):
        events = ga.events_from_webhook(
            CONFIG, "issues", issue_payload("labeled", label="claimed"), observed_at=NOW)
        self.assertEqual(types(events), ["claim.taken"])
        events = ga.events_from_webhook(
            CONFIG, "issues", issue_payload("unlabeled", label="claimed"), observed_at=NOW)
        self.assertEqual(types(events), ["claim.released"])

    def test_claim_label_ignored_on_comment_board(self):
        events = ga.events_from_webhook(
            CONFIG, "issues", issue_payload("labeled", label="claimed", repo=GR), observed_at=NOW)
        self.assertEqual(events, [])

    def test_gate_label_change(self):
        events = ga.events_from_webhook(
            CONFIG, "issues", issue_payload("labeled", label="blocked"), observed_at=NOW)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["label"], "blocked")
        self.assertEqual(events[0].refs["change"], "added")
        events = ga.events_from_webhook(
            CONFIG, "issues", issue_payload("unlabeled", label="blocked"), observed_at=NOW)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["change"], "removed")

    def test_unsubscribed_action_derives_nothing(self):
        events = ga.events_from_webhook(CONFIG, "issues", issue_payload("edited"), observed_at=NOW)
        self.assertEqual(events, [])


class WebhookCommentsTest(unittest.TestCase):
    def test_ordinary_comment(self):
        events = ga.events_from_webhook(CONFIG, "issue_comment", comment_payload(), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created"])
        self.assertEqual(events[0].refs["author"], "SomeWorker")

    def test_vira_comment_is_first_class(self):
        events = ga.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(author="ViraXVespa"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "vira.commented"])

    def test_vira_review_comment_is_first_class(self):
        payload = comment_payload(author="ViraXVespa")
        payload["pull_request"] = {"number": 9}
        events = ga.events_from_webhook(
            CONFIG, "pull_request_review_comment", payload, observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "vira.commented"])
        self.assertEqual(events[0].refs["pr"], 9)

    def test_claim_comment_on_comment_board(self):
        events = ga.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(body="/claim\nAgent: a seat"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "claim.taken"])

    def test_release_comment_on_comment_board(self):
        events = ga.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(body="/release\nAgent: a seat"), observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "claim.released"])

    def test_claim_comment_ignored_on_label_board(self):
        events = ga.events_from_webhook(
            CONFIG, "issue_comment", comment_payload(body="/claim\nAgent: a seat", repo=DD),
            observed_at=NOW)
        self.assertEqual(types(events), ["comment.created"])


class WebhookPullRequestsTest(unittest.TestCase):
    def test_open_update_merge_close(self):
        self.assertEqual(
            types(ga.events_from_webhook(CONFIG, "pull_request", pr_payload("opened"), observed_at=NOW)),
            ["pr.opened"])
        events = ga.events_from_webhook(CONFIG, "pull_request", pr_payload("synchronize"), observed_at=NOW)
        self.assertEqual(types(events), ["pr.updated"])
        self.assertIn("abc1234", events[0].source_key)
        self.assertEqual(
            types(ga.events_from_webhook(
                CONFIG, "pull_request",
                pr_payload("closed", merged=True, merged_at="2026-12-17T05:20:00Z"),
                observed_at=NOW)),
            ["pr.merged"])
        self.assertEqual(
            types(ga.events_from_webhook(CONFIG, "pull_request", pr_payload("closed"), observed_at=NOW)),
            ["pr.closed"])


# ----------------------------------------------------------------
# Poll fixtures — the sources.py fixture board. The board's clock
# stamps every mutation, so a step in a test is: set the clock to
# the movement's time, mutate, poll.
# ----------------------------------------------------------------


def make_issue(repo=DD, number=7, **overrides):
    fields = dict(
        repo=repo, number=number, title="A fixture issue", state="open",
        created_at=E("2026-12-17T04:00:00Z"),
    )
    fields.update(overrides)
    return IssueRecord(**fields)


def make_pr(repo=DD, number=11, **overrides):
    fields = dict(
        repo=repo, number=number, title="A fixture PR", state="open",
        created_at=E("2026-12-17T04:30:00Z"), head_sha="abc1234def",
        mergeable=True, checks="none",
    )
    fields.update(overrides)
    return PRRecord(**fields)


def baselined(board):
    """A board polled once: the baseline poll, which must be silent."""
    events, state = ga.poll_once(CONFIG, board, ga.PollState(), observed_at=NOW)
    assert events == [], f"baseline poll was not silent: {types(events)}"
    return state


def poll(board, state):
    return ga.poll_once(CONFIG, board, state, observed_at=NOW)


class PollBaselineTest(unittest.TestCase):
    def test_first_poll_emits_nothing(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        board.add_pr(make_pr())
        events, state = ga.poll_once(CONFIG, board, ga.PollState(), observed_at=NOW)
        self.assertEqual(events, [])
        self.assertTrue(state.baselined)

    def test_state_round_trips_through_json(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        state = baselined(board)
        restored = ga.PollState.from_dict(json.loads(json.dumps(state.to_dict())))
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        events, _ = poll(board, restored)
        self.assertEqual(types(events), ["issue.closed"])


class PollIssuesTest(unittest.TestCase):
    def board(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        return board

    def test_close_and_reopen(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        events, state = poll(board, state)
        self.assertEqual(types(events), ["issue.closed"])
        board.now = E("2026-12-17T06:30:00Z")
        board.reopen_issue(DD, 7)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["issue.reopened"])

    def test_new_issue_after_baseline(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        state = baselined(board)
        board.add_issue(make_issue())
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["issue.opened"])

    def test_claim_label_diff(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_issue_labels(DD, 7, ("claimed",))
        events, state = poll(board, state)
        self.assertEqual(types(events), ["claim.taken"])
        board.now = E("2026-12-17T06:30:00Z")
        board.set_issue_labels(DD, 7, ())
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["claim.released"])

    def test_gate_label_diff_added_and_removed(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_issue_labels(DD, 7, ("blocked",))
        events, state = poll(board, state)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["change"], "added")
        board.now = E("2026-12-17T06:30:00Z")
        board.set_issue_labels(DD, 7, ())
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["change"], "removed")


class PollPullRequestsTest(unittest.TestCase):
    def board(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr())
        return board

    def test_merge_and_close(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_pr(DD, 11, state="closed", merged=True, merged_at=E("2026-12-17T06:00:00Z"))
        events, state = poll(board, state)
        self.assertEqual(types(events), ["pr.merged"])
        board = self.board()
        state = baselined(board)
        board.set_pr(DD, 11, state="closed")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.closed"])

    def test_head_change_is_an_update(self):
        board = self.board()
        state = baselined(board)
        board.set_pr(DD, 11, head_sha="fff9999aaa")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.updated"])

    def test_conflicted_with_zero_ci_names_the_conflict(self):
        board = self.board()
        state = baselined(board)
        board.set_pr(DD, 11, mergeable=False)  # checks stays "none": zero runs
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.conflicted"])
        self.assertEqual(events[0].refs["checks"], 0)
        self.assertEqual(events[0].refs["checks_state"], "none")
        self.assertIn("not a CI failure", events[0].summary)

    def test_conflicted_with_ci_carries_the_rollup_word(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(checks="success"))
        state = baselined(board)
        board.set_pr(DD, 11, mergeable=False)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.conflicted"])
        self.assertEqual(events[0].refs["checks_state"], "success")
        self.assertNotIn("0 CI runs", events[0].summary)

    def test_conflict_cleared_is_an_update(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(mergeable=False))
        state = baselined(board)
        board.set_pr(DD, 11, mergeable=True)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.updated"])
        self.assertIn("conflict cleared", events[0].summary)

    def test_ci_transitions(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(checks="pending"))
        state = baselined(board)
        board.set_pr(DD, 11, checks="success")
        events, state = poll(board, state)
        self.assertEqual(types(events), ["ci.green"])
        board.set_pr(DD, 11, checks="failure")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["ci.red"])

    def test_pending_to_none_is_not_a_ci_event(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(checks="pending"))
        state = baselined(board)
        board.set_pr(DD, 11, checks="none")
        events, _ = poll(board, state)
        self.assertEqual(events, [])


class PollCommentsTest(unittest.TestCase):
    def board(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue(repo=GR, number=9))
        return board

    def test_vira_comment_fires_once(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T05:10:00Z")
        board.add_comment(GR, 9, "ViraXVespa", "a ruling")
        events, state = poll(board, state)
        self.assertEqual(types(events), ["comment.created", "vira.commented"])
        events, _ = poll(board, state)
        self.assertEqual(events, [])

    def test_claim_and_release_comments_on_comment_board(self):
        board = self.board()
        state = baselined(board)
        board.add_comment(GR, 9, "SomeWorker", "/claim\nAgent: a seat")
        events, state = poll(board, state)
        self.assertEqual(types(events), ["comment.created", "claim.taken"])
        board.add_comment(GR, 9, "SomeWorker", "/release\nAgent: a seat")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["comment.created", "claim.released"])

    def test_comment_on_pr(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(repo=GR, number=9))
        state = baselined(board)
        board.add_comment(GR, 9, "SomeWorker", "a note", pr=True)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["comment.created"])
        self.assertEqual(events[0].refs["pr"], 9)


# ----------------------------------------------------------------
# Cross-path dedupe: the same movement, one key
# ----------------------------------------------------------------


class CrossPathDedupeTest(unittest.TestCase):
    def test_issue_close_keys_match(self):
        webhook = ga.events_from_webhook(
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
        webhook = ga.events_from_webhook(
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
        webhook = ga.events_from_webhook(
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
        events = ga.events_from_webhook(CONFIG, "issues", payload, observed_at=NOW)
        self.assertEqual(events[0].source_hash, hash_record({"issue": payload["issue"]}))


# ----------------------------------------------------------------
# The rollup read and the gh mapping
# ----------------------------------------------------------------


def run(conclusion=None, status="COMPLETED"):
    return {"status": status, "conclusion": conclusion}


class ChecksStateTest(unittest.TestCase):
    def test_states(self):
        self.assertEqual(ga.checks_state([]), ("none", 0))
        self.assertEqual(ga.checks_state([run("SUCCESS")]), ("success", 1))
        self.assertEqual(ga.checks_state([run("FAILURE")]), ("failure", 1))
        self.assertEqual(ga.checks_state([run(status="IN_PROGRESS")]), ("pending", 1))
        self.assertEqual(ga.checks_state([run("SUCCESS"), run("FAILURE")])[0], "failure")


class GhCliSourceTest(unittest.TestCase):
    """The live source's mapping, over a fake `gh` runner: records
    out, in sources.py's shapes, with the fields the derivations
    read populated."""

    ISSUES = [{
        "number": 9, "title": "An issue", "state": "OPEN",
        "labels": [{"name": "claimed"}], "author": {"login": "ViraXVespa"},
        "body": "the body", "createdAt": "2026-12-17T04:00:00Z",
        "updatedAt": "2026-12-17T05:00:00Z", "closedAt": None,
        "url": "https://github.com/ViraXVespa/GameRight/issues/9",
    }]
    PRS = [{
        "number": 11, "title": "A PR", "state": "OPEN",
        "labels": [], "author": {"login": "SomeWorker"}, "body": "",
        "createdAt": "2026-12-17T04:30:00Z", "updatedAt": "2026-12-17T05:20:00Z",
        "mergedAt": None, "headRefOid": "abc1234def", "mergeable": "CONFLICTING",
        "mergeStateStatus": "DIRTY",
        "statusCheckRollup": [{"status": "COMPLETED", "conclusion": "FAILURE"}],
        "closingIssuesReferences": [{"number": 9}],
        "url": "https://github.com/ViraXVespa/GameRight/pull/11",
    }]
    ISSUE_COMMENTS = [{
        "id": 50, "body": "a note", "user": {"login": "SomeWorker"},
        "created_at": "2026-12-17T05:10:00Z", "updated_at": "2026-12-17T05:10:00Z",
        "issue_url": "https://api.github.com/repos/ViraXVespa/GameRight/issues/9",
    }]
    REVIEW_COMMENTS = [{
        "id": 90, "body": "a review note", "user": {"login": "ViraXVespa"},
        "created_at": "2026-12-17T05:30:00Z", "updated_at": "2026-12-17T05:30:00Z",
        "pull_request_url": "https://api.github.com/repos/ViraXVespa/GameRight/pulls/11",
    }]

    def runner(self, argv):
        joined = " ".join(argv)
        if "issue" in argv and "list" in argv:
            return json.dumps(self.ISSUES)
        if "pr" in argv and "list" in argv:
            return json.dumps(self.PRS)
        if "issues/comments" in joined:
            return json.dumps(self.ISSUE_COMMENTS)
        if "pulls/comments" in joined:
            return json.dumps(self.REVIEW_COMMENTS)
        return "[]"

    def test_issue_records(self):
        source = ga.GhCliSource(runner=self.runner)
        (issue,) = source.issues(GR)
        self.assertEqual(issue.state, "open")
        self.assertEqual(issue.labels, ("claimed",))
        self.assertEqual(issue.author, "ViraXVespa")
        self.assertEqual([c.id for c in issue.comments], ["50"])
        self.assertIsNone(issue.closed_at)

    def test_pr_records_populate_the_derivation_fields(self):
        source = ga.GhCliSource(runner=self.runner)
        (pr,) = source.prs(GR)
        self.assertEqual(pr.state, "open")
        self.assertIs(pr.mergeable, False)
        self.assertEqual(pr.checks, "failure")
        self.assertEqual(pr.closing_refs, (9,))
        self.assertEqual(pr.head_sha, "abc1234def")
        # The review comment rides on the PR record, beside the
        # conversation comments.
        self.assertEqual([c.id for c in pr.comments], ["90"])
        self.assertEqual(pr.comments[0].author, "ViraXVespa")


class AdapterTest(unittest.TestCase):
    def test_sink_receives_webhook_events(self):
        sent = []
        adapter = ga.GitHubAdapter(CONFIG, sent.append)
        adapter.handle_webhook("issues", issue_payload("opened"))
        self.assertEqual(types(sent), ["issue.opened"])

    def test_poll_requires_a_source(self):
        adapter = ga.GitHubAdapter(CONFIG, lambda event: None)
        with self.assertRaises(RuntimeError):
            adapter.poll()

    def test_poll_drives_the_fixture_board_through_the_sink(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        sent = []
        adapter = ga.GitHubAdapter(CONFIG, sent.append, source=board, clock=lambda: NOW)
        adapter.poll()  # the baseline: silent
        self.assertEqual(sent, [])
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        adapter.poll()
        self.assertEqual(types(sent), ["issue.closed"])
        self.assertEqual(sent[0].ingress, "github-poll")


if __name__ == "__main__":
    unittest.main()
