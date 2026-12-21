"""The pr-verdict composition (GR #1698): one PR's verdict
derived from the journal at the serve — the webhook
check events folded by PR and head, judged through the
one judge, in pr-verify's standing output form. A seat
asks the serve and spends no GitHub API; these tests
stand on a journal built from the webhook intake's own
derivations, plus hand-built movements for the shapes
the intake's fixtures do not carry.
"""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.statusprjudge import judge  # noqa: E402
from gameright.signal import prverdict  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.githubadapter import AdapterConfig  # noqa: E402
from gameright.signal.github_webhook import events_from_webhook  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.privacy import PrivacyMarks  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

NOW = 1_800_000_000.0
REPO = "ViraXVespa/GameRight"
CONFIG = AdapterConfig(repos=(REPO,))
SHA = "abc1234def"
SHA2 = "999888777aaa"

GREEN_RUNS = [
    {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
    {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
]
RED_RUNS = [
    {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
    {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
]
SUITES = [{"id": 55, "status": "completed", "expected": 2}]


def checks_facts(runs, suites):
    def read(repo, sha):
        return runs, suites
    return read


def pr_payload(action, *, number=11, sha=SHA, state="open", merged=False,
               merged_at=None, mergeable_state="clean", mergeable=True,
               draft=False):
    return {
        "action": action,
        "repository": {"full_name": REPO},
        "pull_request": {
            "number": number,
            "title": "A fixture PR",
            "state": state,
            "merged": merged,
            "merged_at": merged_at,
            "merge_commit_sha": "fff000eee" if merged else None,
            "mergeable_state": mergeable_state,
            "mergeable": mergeable,
            "draft": draft,
            "created_at": "2026-12-17T04:30:00Z",
            "updated_at": "2026-12-17T05:20:00Z",
            "head": {"sha": sha, "ref": "seat/fixture"},
            "body": "the body",
            "html_url": f"https://github.com/{REPO}/pull/{number}",
        },
    }


def check_run_payload(*, sha=SHA, number=11):
    return {
        "action": "completed",
        "repository": {"full_name": REPO},
        "check_run": {
            "id": 101,
            "name": "tests",
            "head_sha": sha,
            "status": "completed",
            "conclusion": "success",
            "completed_at": "2026-12-17T05:20:00Z",
            "check_suite": {"id": 55},
            "pull_requests": [{
                "number": number,
                "head": {"ref": "seat/fixture", "sha": sha},
                "base": {"ref": "main", "sha": "0000000aaa"},
            }],
            "html_url": f"https://github.com/{REPO}/runs/101",
        },
    }


def issue_payload(action, *, number=30, state="open"):
    return {
        "action": action,
        "repository": {"full_name": REPO},
        "issue": {
            "number": number,
            "title": "A fixture issue",
            "state": state,
            "labels": [],
            "created_at": "2026-12-17T04:00:00Z",
            "updated_at": "2026-12-17T06:00:00Z",
            "closed_at": "2026-12-17T06:00:00Z" if state == "closed" else None,
            "html_url": f"https://github.com/{REPO}/issues/{number}",
        },
    }


class CompositionTest(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def ingest(self, events):
        for event in events:
            self.journal.append(event)

    def pr(self, action, **kwargs):
        self.ingest(events_from_webhook(
            CONFIG, "pull_request", pr_payload(action, **kwargs),
            observed_at=NOW))

    def settle(self, runs, *, sha=SHA, holder=None):
        self.ingest(events_from_webhook(
            CONFIG, "check_run", check_run_payload(sha=sha),
            observed_at=NOW, checks_reader=checks_facts(runs, SUITES),
            holder_reader=holder))

    def verdict(self, number=11, issue=None):
        return prverdict.verdict_for(self.journal, REPO, number, issue)

    def test_settled_green_held_is_mergeable(self):
        self.pr("opened")
        self.settle(GREEN_RUNS, holder=lambda repo, pr: {"holder": "a seat", "issue": 30})
        answer = self.verdict()
        self.assertEqual(answer["status"], "PASS")
        self.assertEqual(answer["state"], "mergeable")
        self.assertEqual(answer["head_sha"], SHA)
        self.assertEqual(answer["fields"]["source"], "journal")
        self.assertEqual(answer["fields"]["checks"], "green")
        self.assertTrue(any("judged checks" in line for line in answer["table"]))
        self.assertEqual(len(answer["table"]), 3)  # header + two runs

    def test_settled_green_unheld_still_verdicts(self):
        # The record stands holder-free (GR #1698): an
        # unheld green composes exactly as a held one.
        self.pr("opened")
        self.settle(GREEN_RUNS, holder=lambda repo, pr: None)
        answer = self.verdict()
        self.assertEqual(answer["status"], "PASS")
        self.assertEqual(answer["state"], "mergeable")

    def test_settled_red_is_red(self):
        self.pr("opened")
        self.settle(RED_RUNS)
        answer = self.verdict()
        self.assertEqual(answer["status"], "FAIL")
        self.assertEqual(answer["state"], "red")
        self.assertEqual(answer["fields"]["failing"], ["tests"])

    def test_unsettled_head_is_a_wait_not_a_colour(self):
        self.pr("opened")
        answer = self.verdict()
        self.assertEqual(answer["status"], "FAIL")
        self.assertEqual(answer["state"], "unsettled")
        self.assertEqual(answer["fields"]["checks"], "unsettled")
        self.assertTrue(any("no settlement stands" in line
                            for line in answer["lines"]))

    def test_a_settlement_on_an_older_head_does_not_judge_the_new_one(self):
        self.pr("opened")
        self.settle(GREEN_RUNS)
        self.pr("synchronize", sha=SHA2)
        answer = self.verdict()
        self.assertEqual(answer["head_sha"], SHA2)
        self.assertEqual(answer["state"], "unsettled")

    def test_an_unknown_pr_is_named_never_green(self):
        answer = self.verdict(number=99)
        self.assertEqual(answer["status"], "FAIL")
        self.assertEqual(answer["state"], "unknown")
        self.assertIsNone(answer["head_sha"])
        self.assertTrue(any("no record" in line for line in answer["lines"]))

    def test_conflicting_record_names_the_branch(self):
        self.pr("opened", mergeable_state="dirty", mergeable=False)
        answer = self.verdict()
        self.assertEqual(answer["state"], "conflicting")
        self.assertEqual(answer["fields"]["mergeability"], "conflicting")

    def test_merged_landing_with_the_issue_closed(self):
        self.pr("opened")
        self.settle(GREEN_RUNS)
        self.ingest(events_from_webhook(
            CONFIG, "issues",
            issue_payload("closed", state="closed"), observed_at=NOW))
        self.pr("closed", state="closed", merged=True,
                merged_at="2026-12-17T05:30:00Z")
        answer = self.verdict(issue=30)
        self.assertEqual(answer["status"], "PASS")
        self.assertEqual(answer["state"], "landed")

    def test_merged_landing_with_the_issue_open(self):
        self.pr("opened")
        self.settle(GREEN_RUNS)
        self.ingest(events_from_webhook(
            CONFIG, "issues", issue_payload("opened"), observed_at=NOW))
        self.pr("closed", state="closed", merged=True,
                merged_at="2026-12-17T05:30:00Z")
        answer = self.verdict(issue=30)
        self.assertEqual(answer["status"], "FAIL")
        self.assertEqual(answer["state"], "landed-issue-open")

    def test_merged_landing_without_an_issue_movement(self):
        # No issue movement stands in the record: the
        # landing's issue half stands unread, named on the
        # verdict — the file form's own discipline over a
        # landing with no issue read handed.
        self.pr("opened")
        self.settle(GREEN_RUNS)
        self.pr("closed", state="closed", merged=True,
                merged_at="2026-12-17T05:30:00Z")
        answer = self.verdict(issue=30)
        self.assertEqual(answer["status"], "PASS")
        self.assertEqual(answer["state"], "landed")
        self.assertTrue(any("unread" in line for line in answer["lines"]))

    def test_closed_unmerged_is_the_judges_closed_verdict(self):
        self.pr("opened")
        self.pr("closed", state="closed")
        answer = self.verdict()
        self.assertEqual(answer["status"], "FAIL")
        self.assertEqual(answer["state"], "closed-unmerged")


class PollShapeRecordTest(unittest.TestCase):
    """The poll path's movements stand in the same journal:
    their refs carry the flag in place of the word, and the
    composition lifts them beside the webhook's."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def test_poll_refs_and_a_settlement_compose(self):
        self.journal.append(make_event(
            "pr.opened", occurred_at=NOW, observed_at=NOW,
            provenance="observed",
            source_key=f"github:{REPO}:pr:11:opened@2026-12-17T04:30:00Z",
            ingress="github-poll", repo=REPO,
            refs={"pr": 11, "head_sha": SHA, "state": "open",
                  "merged": False, "merged_at": "",
                  "merge_commit_sha": "", "draft": False,
                  "mergeable": True},
            summary="opened"))
        self.journal.append(make_event(
            "ci.settled", occurred_at=NOW, observed_at=NOW,
            provenance="observed",
            source_key=f"github:{REPO}:pr:11:ci.settled:green@{SHA}",
            ingress="github-webhook", repo=REPO,
            refs={"pr": 11, "head_sha": SHA, "verdict": "green",
                  "checks_state": "success", "runs": GREEN_RUNS},
            summary="settled green"))
        answer = prverdict.verdict_for(self.journal, REPO, 11)
        # The checks half judges green from the settlement's
        # refs; the mergeability half stands exactly where
        # the judge stands over a handed read carrying the
        # flag without the word: unknown, certifying nothing
        # — the poll record's discipline, not a serve-side
        # upgrade.
        self.assertEqual(answer["fields"]["checks"], "green")
        self.assertEqual(answer["fields"]["mergeability"], "unknown")
        self.assertEqual(answer["status"], "FAIL")
        self.assertEqual(answer["state"], "unverified")


class MergeabilityParityTest(unittest.TestCase):
    """The unsettled form's mergeability half is the
    judge's own branch: across the branch matrix the two
    doors name the same word, and the lines stand equal
    wherever the remedy is the same on both doors."""

    def payload(self, **overrides):
        base = {
            "state": "open", "merged_at": None, "merge_commit_sha": "",
            "mergeable_state": "clean", "mergeable": True, "draft": False,
            "head": {"sha": SHA, "ref": "seat/fixture"}, "body": None,
        }
        base.update(overrides)
        return base

    def refs(self, **overrides):
        base = {
            "pr": 11, "head_sha": SHA, "state": "open", "merged": False,
            "merged_at": "", "merge_commit_sha": "", "draft": False,
            "mergeable_state": "clean", "mergeable": True,
        }
        base.update(overrides)
        return base

    def serve_word_and_lines(self, refs):
        event = make_event(
            "pr.opened", occurred_at=NOW, observed_at=NOW,
            provenance="observed", source_key="k",
            ingress="test", repo=REPO, refs=refs, summary="opened")
        answer = prverdict.compose([(1, event)], REPO, 11)
        return answer["fields"]["mergeability"], answer["lines"]

    def test_the_matrix_agrees(self):
        cases = [
            {"mergeable_state": word}
            for word in ("clean", "unstable", "behind", "blocked",
                         "has_hooks", "dirty")
        ] + [
            {"mergeable_state": None, "mergeable": None},
            {"mergeable_state": None, "mergeable": False},
            {"mergeable_state": None, "mergeable": True},
            {"draft": True},
        ]
        for overrides in cases:
            payload = self.payload(**overrides)
            refs = self.refs(**{
                key: value for key, value in overrides.items()
                if key in ("mergeable_state", "mergeable", "draft")
            })
            if overrides.get("mergeable_state") is None:
                refs.pop("mergeable_state", None)
            if overrides.get("mergeable") is None:
                refs.pop("mergeable", None)
            word, lines = self.serve_word_and_lines(refs)
            found = judge({"check_runs": []}, payload, None)
            self.assertEqual(word, found.fields["mergeability"], overrides)
            if word in ("draft", "conflicting", "mergeable"):
                # The judge's own mergeability line stands in
                # the serve's lines, word for word.
                self.assertTrue(
                    any(line in lines for line in found.lines
                        if "mergeable" in line or "draft" in line
                        or "conflicting" in line),
                    overrides)


class RouteTest(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret",
                         privacy_marks=lambda: PrivacyMarks(
                             ("ViraXVespa/Secret",))))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, query):
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{self.port}/pr-verdict?{query}",
                    timeout=10) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_the_route_serves_the_composition(self):
        for event in events_from_webhook(
                CONFIG, "pull_request", pr_payload("opened"),
                observed_at=NOW):
            self.journal.append(event)
        status, body = self.get(f"repo={REPO}&pr=11")
        self.assertEqual(status, 200)
        self.assertEqual(body["state"], "unsettled")
        self.assertEqual(body["fields"]["source"], "journal")
        self.assertIn("served_at", body)

    def test_a_nameless_read_is_refused_in_plain_words(self):
        status, body = self.get("pr=11")
        self.assertEqual(status, 400)
        self.assertIn("repo", body["error"])
        status, body = self.get(f"repo={REPO}")
        self.assertEqual(status, 400)
        self.assertIn("pr", body["error"])

    def test_a_marked_repo_is_refused_whole(self):
        status, body = self.get("repo=ViraXVespa/Secret&pr=11")
        self.assertEqual(status, 403)
        self.assertIn("privacy marks", body["error"])


if __name__ == "__main__":
    unittest.main()
