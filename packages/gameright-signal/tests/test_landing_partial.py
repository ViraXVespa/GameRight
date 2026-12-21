"""Partial landings stand the close down (issue #1529),
a close releases the standing claim (issue #1526), and
the receipt's check account is the watcher's settled
set.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.statusclaimtext import claim_block  # noqa: E402
from gameright.core.statusclaims import parse_release_record  # noqa: E402
from gameright.signal.landingclose import plan_closing  # noqa: E402
from gameright.signal.landingread import (  # noqa: E402
    checks_account, checks_summary, release_comment)
from gameright.signal.landingrecord import (  # noqa: E402
    Acts, derive_receipt, derive_record)

from landing_pool import ENTRIES

REPO = "ViraXVespa/GameRight"
SHA = "8bcc8357aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
REMAINDER = "the successor feed remains staged behind GR #1187"


def pr(body):
    return {
        "number": 1496,
        "title": "The staffing consumer (GR #1309)",
        "merged_at": "2026-12-20T08:48:07Z",
        "merge_commit_sha": SHA,
        "body": body,
    }


PROSE = (
    "The successor feed remains staged behind GR #1187 and "
    "the issue stands open on that remainder.\n\n"
    "Refs #1309\n"
)
DECLARED = PROSE + f"\nPartial: #1309 — {REMAINDER}\n"


def claim(agent):
    return claim_block(agent, "none — door:signal", "2026-12-21")


class PartialLanding(unittest.TestCase):
    def test_a_declared_remainder_stays_open(self):
        plan = plan_closing(REPO, pr(DECLARED), {1309: "open"}, set())
        self.assertEqual(plan.action, "run")
        issue = plan.issues[0]
        self.assertEqual(issue.action, "partial")
        self.assertEqual(issue.remainder, REMAINDER)
        self.assertEqual(plan.releases, [])
        record = derive_record(
            REPO, pr(DECLARED), None, None, {1309: {"state": "open"}},
            ("kept", "the worktree"),
            Acts(pickup="swept", receipt="appended",
                 close="the issue stays open",
                 remainder=issue.remainder))
        self.assertIn(f"- Remainder: {REMAINDER}", record)

    def test_prose_without_the_line_still_closes_whole(self):
        plan = plan_closing(REPO, pr(PROSE), {1309: "open"}, set())
        self.assertEqual(plan.issues[0].action, "close")
        self.assertEqual(plan.issues[0].remainder, "")


class ClaimRelease(unittest.TestCase):
    def test_the_holder_is_released_byte_exact(self):
        agent = "Seat Name"
        plan = plan_closing(
            REPO, pr(PROSE), {1309: "open"}, set(),
            claim_comments={1309: [claim(agent)]})
        self.assertEqual(plan.issues[0].action, "close")
        self.assertEqual(len(plan.releases), 1)
        release = plan.releases[0]
        self.assertEqual(release.agent, agent)
        self.assertEqual(release.form, "comment")
        self.assertEqual(release.labels, ("claimed", "active"))
        block = release_comment(release.agent, "2026-12-21")
        parsed = parse_release_record(block)
        self.assertEqual(parsed["agent"], agent)

    def test_a_released_claim_is_not_released_again(self):
        agent = "Seat Name"
        bodies = [claim(agent), release_comment(agent, "2026-12-20")]
        plan = plan_closing(
            REPO, pr(PROSE), {1309: "open"}, set(),
            claim_comments={1309: bodies})
        self.assertEqual(plan.releases, [])

    def test_an_assignment_board_names_the_holder_and_no_labels(self):
        plan = plan_closing(
            REPO, pr(PROSE), {1309: "open"}, set(),
            claims_form="assignment",
            assignment_holders={1309: "Grok Build"})
        release = plan.releases[0]
        self.assertEqual(release.form, "assignment")
        self.assertEqual(release.agent, "Grok Build")
        self.assertEqual(release.labels, ())


class WatcherAccount(unittest.TestCase):
    def test_a_post_merge_unsettled_tag_is_outside_the_set(self):
        entry = ENTRIES[0]
        runs = [dict(run) for run in entry["checks"]["check_runs"]]
        for run in runs:
            if run["name"] == "tag":
                run["status"] = "in_progress"
                run["conclusion"] = None
        payload = {"check_runs": runs}
        merged = entry["pr"]["merged_at"]
        whole = checks_summary(payload)
        self.assertIn("not settled", whole)
        self.assertIn("tag", whole)
        account = checks_account(payload, merged)
        self.assertEqual(
            account, "26 checks on the merged head, all settled green")
        self.assertNotIn("tag", account)
        receipt = derive_receipt(entry["repo"], entry["pr"], payload)
        self.assertIn("26 checks on the merged head, all settled green",
                      receipt)
        self.assertNotIn("not settled", receipt)

    def test_an_unsettled_watcher_check_is_named_with_why(self):
        payload = {"check_runs": [{
            "name": "prove",
            "status": "in_progress",
            "conclusion": None,
            "started_at": "2026-12-20T01:40:00Z",
        }]}
        text = checks_account(payload, "2026-12-20T02:03:14Z")
        self.assertIn("prove (status in_progress, not completed)", text)
        self.assertIn("unsettled", text)


if __name__ == "__main__":
    unittest.main()
