from __future__ import annotations
from prverdictkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal import prverdict  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.github_webhook import events_from_webhook  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from prverdictkit import CONFIG, GREEN_RUNS, NOW, RED_RUNS, REPO, SHA, SHA2, SUITES, check_run_payload, checks_facts, issue_payload, pr_payload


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
