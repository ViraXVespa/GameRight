"""The GitHub adapter (plan §3.1, issue #952 Tranche 2).

Fixture-driven throughout: webhook deliveries and normalized
poll records are built in the shapes GitHub and `gh` actually
hand over, and no test touches the network. The properties under
test are the contract's, not the fixtures': webhook-first intake
with polling as reconciliation fallback; one source_key per
source movement across both paths, so a movement seen twice
fires once; a comment by Vira as a first-class event (§5 #19);
claims read the way each board carries them (§4.0); a zero-CI
conflict named as a conflict, not a CI failure (§5 #6).
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import githubadapter as ga
from gameright.signal.envelope import hash_record

NOW = 1_800_000_000.0
DD = "ViraXVespa/DepthDriver"
GR = "ViraXVespa/GameRight"

CONFIG = ga.AdapterConfig(
    repos=(DD, GR),
    claim_boards={DD: ga.CLAIM_VIA_LABEL, GR: ga.CLAIM_VIA_COMMENT},
)


def types(events):
    return [event.type for event in events]


# ----------------------------------------------------------------
# Webhook fixtures
# ----------------------------------------------------------------


def issue_payload(action, *, number=7, state="open", updated="2026-12-17T05:00:00Z",
                  created="2026-12-17T04:00:00Z", label=None, repo=DD):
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
# Poll fixtures
# ----------------------------------------------------------------


def issue_record(number=7, state="OPEN", labels=(), updated="2026-12-17T05:00:00Z",
                 created="2026-12-17T04:00:00Z"):
    return {
        "number": number, "title": "A fixture issue", "state": state,
        "labels": [{"name": name} for name in labels],
        "createdAt": created, "updatedAt": updated,
        "url": f"https://github.com/{DD}/issues/{number}",
    }


def pr_record(number=11, state="OPEN", sha="abc1234def", merge_state="CLEAN",
              rollup=(), merged_at=None, updated="2026-12-17T05:20:00Z"):
    return {
        "number": number, "title": "A fixture PR", "state": state,
        "labels": [], "createdAt": "2026-12-17T04:30:00Z", "updatedAt": updated,
        "url": f"https://github.com/{DD}/pull/{number}", "mergedAt": merged_at,
        "headRefOid": sha, "mergeable": "MERGEABLE", "mergeStateStatus": merge_state,
        "statusCheckRollup": list(rollup),
    }


def run(conclusion=None, status="COMPLETED"):
    return {"status": status, "conclusion": conclusion}


class FixtureSource:
    """Hands its fixtures to one repo and empty reads to the
    rest — the poller walks every configured repo, and a fixture
    that answered for all of them would double every event."""

    def __init__(self, issues=(), prs=(), comments=(), repo=DD):
        self._issues = list(issues)
        self._prs = list(prs)
        self._comments = list(comments)
        self._repo = repo

    def issues(self, repo):
        return self._issues if repo == self._repo else []

    def pull_requests(self, repo):
        return self._prs if repo == self._repo else []

    def comments(self, repo, since_id):
        if repo != self._repo:
            return []
        return [c for c in self._comments if c["record"]["id"] > since_id]


def baselined_state(**kwargs):
    source = FixtureSource(**kwargs)
    _, state = ga.poll_once(CONFIG, source, ga.PollState(), observed_at=NOW)
    return source, state


class PollBaselineTest(unittest.TestCase):
    def test_first_poll_emits_nothing(self):
        source = FixtureSource(issues=[issue_record()], prs=[pr_record()])
        events, state = ga.poll_once(CONFIG, source, ga.PollState(), observed_at=NOW)
        self.assertEqual(events, [])
        self.assertTrue(state.baselined)


class PollIssuesTest(unittest.TestCase):
    def test_close_and_reopen(self):
        source, state = baselined_state(issues=[issue_record()])
        source._issues = [issue_record(state="CLOSED", updated="2026-12-17T06:00:00Z")]
        events, state = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["issue.closed"])
        source._issues = [issue_record(state="OPEN", updated="2026-12-17T06:30:00Z")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["issue.reopened"])

    def test_new_issue_after_baseline(self):
        source, state = baselined_state(issues=[])
        source._issues = [issue_record()]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["issue.opened"])

    def test_claim_label_diff(self):
        source, state = baselined_state(issues=[issue_record()])
        source._issues = [issue_record(labels=("claimed",), updated="2026-12-17T06:00:00Z")]
        events, state = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["claim.taken"])
        source._issues = [issue_record(updated="2026-12-17T06:30:00Z")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["claim.released"])

    def test_gate_label_diff(self):
        source, state = baselined_state(issues=[issue_record()])
        source._issues = [issue_record(labels=("blocked",), updated="2026-12-17T06:00:00Z")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["gate.changed"])


class PollPullRequestsTest(unittest.TestCase):
    def test_merge_and_close(self):
        source, state = baselined_state(prs=[pr_record()])
        source._prs = [pr_record(state="MERGED", merged_at="2026-12-17T06:00:00Z")]
        events, state = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["pr.merged"])
        source, state = baselined_state(prs=[pr_record()])
        source._prs = [pr_record(state="CLOSED")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["pr.closed"])

    def test_head_change_is_an_update(self):
        source, state = baselined_state(prs=[pr_record()])
        source._prs = [pr_record(sha="fff9999aaa")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["pr.updated"])

    def test_conflicted_with_zero_ci_names_the_conflict(self):
        source, state = baselined_state(prs=[pr_record()])
        source._prs = [pr_record(merge_state="DIRTY")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["pr.conflicted"])
        self.assertEqual(events[0].refs["checks"], 0)
        self.assertIn("not a CI failure", events[0].summary)

    def test_ci_transitions(self):
        source, state = baselined_state(prs=[pr_record(rollup=[run(status="IN_PROGRESS")])])
        source._prs = [pr_record(rollup=[run("SUCCESS")])]
        events, state = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["ci.green"])
        source._prs = [pr_record(rollup=[run("FAILURE")])]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["ci.red"])

    def test_pending_to_none_is_not_a_ci_event(self):
        source, state = baselined_state(prs=[pr_record(rollup=[run(status="IN_PROGRESS")])])
        source._prs = [pr_record(rollup=[])]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(events, [])


class PollCommentsTest(unittest.TestCase):
    def comment(self, cid, author, body="a note"):
        return {
            "record": {
                "id": cid, "body": body, "user": {"login": author},
                "created_at": "2026-12-17T06:00:00Z",
                "html_url": f"https://github.com/{GR}/issues/9#issuecomment-{cid}",
            },
            "owner_number": 9,
            "on_pr": False,
        }

    def test_vira_comment_and_watermark(self):
        source, state = baselined_state(repo=GR)
        source._comments = [self.comment(100, "ViraXVespa")]
        events, state = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "vira.commented"])
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(events, [])

    def test_release_comment_on_comment_board(self):
        source, state = baselined_state(repo=GR)
        source._comments = [self.comment(101, "SomeWorker", body="/release\nAgent: a seat")]
        events, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(types(events), ["comment.created", "claim.released"])


# ----------------------------------------------------------------
# Cross-path dedupe: the same movement, one key
# ----------------------------------------------------------------


class CrossPathDedupeTest(unittest.TestCase):
    def test_issue_close_keys_match(self):
        webhook = ga.events_from_webhook(
            CONFIG, "issues", issue_payload("closed", state="closed"), observed_at=NOW)
        source, state = baselined_state(issues=[issue_record()])
        source._issues = [issue_record(state="CLOSED")]
        polled, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(webhook[0].dedupe_key, polled[0].dedupe_key)

    def test_comment_keys_match(self):
        webhook = ga.events_from_webhook(CONFIG, "issue_comment", comment_payload(), observed_at=NOW)
        source, state = baselined_state(repo=GR)
        source._comments = [{
            "record": {
                "id": 4242, "body": "a note", "user": {"login": "SomeWorker"},
                "created_at": "2026-12-17T05:10:00Z",
                "html_url": "https://github.com/ViraXVespa/GameRight/issues/9#issuecomment-4242",
            },
            "owner_number": 9, "on_pr": False,
        }]
        polled, _ = ga.poll_once(CONFIG, source, state, observed_at=NOW)
        self.assertEqual(webhook[0].dedupe_key, polled[0].dedupe_key)

    def test_source_hash_is_the_record_read(self):
        payload = issue_payload("closed", state="closed")
        events = ga.events_from_webhook(CONFIG, "issues", payload, observed_at=NOW)
        self.assertEqual(events[0].source_hash, hash_record({"issue": payload["issue"]}))


# ----------------------------------------------------------------
# The rollup read and the gh mapping
# ----------------------------------------------------------------


class ChecksStateTest(unittest.TestCase):
    def test_states(self):
        self.assertEqual(ga.checks_state([]), ("none", 0))
        self.assertEqual(ga.checks_state([run("SUCCESS")]), ("green", 1))
        self.assertEqual(ga.checks_state([run("FAILURE")]), ("red", 1))
        self.assertEqual(ga.checks_state([run(status="IN_PROGRESS")]), ("pending", 1))
        self.assertEqual(ga.checks_state([run("SUCCESS"), run("FAILURE")])[0], "red")


class GhCliSourceTest(unittest.TestCase):
    def test_comments_mapping_filters_and_sorts(self):
        rows = [
            {"id": 50, "body": "old", "user": {"login": "A"},
             "created_at": "2026-12-17T01:00:00Z", "html_url": "u50",
             "issue_url": "https://api.github.com/repos/ViraXVespa/GameRight/issues/9"},
            {"id": 90, "body": "new", "user": {"login": "B"},
             "created_at": "2026-12-17T02:00:00Z", "html_url": "u90",
             "issue_url": "https://api.github.com/repos/ViraXVespa/GameRight/issues/9"},
        ]
        calls = []

        def runner(argv):
            calls.append(argv)
            import json as _json
            return _json.dumps(rows if "issues/comments" in argv[2] else [])

        source = ga.GhCliSource(runner=runner)
        found = source.comments(GR, since_id=60)
        self.assertEqual([item["record"]["id"] for item in found], [90])
        self.assertEqual(found[0]["owner_number"], 9)
        self.assertFalse(found[0]["on_pr"])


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


if __name__ == "__main__":
    unittest.main()
