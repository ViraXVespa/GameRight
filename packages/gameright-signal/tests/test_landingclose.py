"""Specimens for the landing closing's derivation
(GR #1500): the plan over a merged PR's record, the
record and receipt composed from it, the Prove
summary lifted from the body, the checks summary over
the watcher's read, and the pickup's judgment. Pure —
every specimen hands the derivation its reads as
values, as the router's pass will gather them live.
"""

from __future__ import annotations

import unittest

from gameright.signal.landingclose import (
    checks_summary, has_marker, marker, pickup_disposition,
    plan_closing, prove_summary)
from gameright.signal.landingrecord import (
    Acts, derive_receipt, derive_record)
from gameright.signal.landingcheck import NAMED, SWEEP

REPO = "ViraXVespa/GameRight"
SHA = "f83d698bb03b164ec0e45859fb743759b0aed7d1"

BODY = """The build's prose stands here.

Prove, cheap half (local, preceding): file-cap PASS;
floor-check PASS. The heavy half runs on the board;
its read stands in the landing record.

Refs #1425
"""


def pr(**over):
    payload = {
        "number": 1485, "title": "The thing lands",
        "state": "closed",
        "merged_at": "2026-12-20T02:03:14Z",
        "merge_commit_sha": SHA,
        "html_url": f"https://github.com/{REPO}/pull/1485",
        "head": {"ref": "seat/1425-thing",
                 "sha": "5eafe3d3f34cd32ce094c23e05dd18922de2fda2"},
        "body": BODY,
    }
    payload.update(over)
    return payload


def checks(*runs):
    return {"total_count": len(runs), "check_runs": list(runs)}


def run(name, conclusion="success", status="completed",
        started="2026-12-20T01:50:00Z"):
    return {"name": name, "status": status,
            "conclusion": conclusion, "started_at": started}


GREEN = checks(run("tests"), run("prove"),
               run("tests", started="2026-12-20T01:40:00Z"))


class Plan(unittest.TestCase):
    def test_open_issue_runs_whole(self):
        plan = plan_closing(REPO, pr(), {1425: "open"}, set())
        self.assertEqual(plan.action, "run")
        self.assertEqual(plan.issues[0].action, "close")

    def test_no_refs_stands_down(self):
        plan = plan_closing(REPO, pr(body="no refs here"),
                            {}, set())
        self.assertEqual(plan.action, "no-refs")

    def test_title_names_the_issue_without_a_refs_line(self):
        # The GR #1425 specimen's shape: no Refs line,
        # the title carrying the work's name.
        plan = plan_closing(
            REPO, pr(title="The thing lands (GR #1425)",
                     body="prose only, no refs line"),
            {1425: "open"}, set())
        self.assertEqual(plan.action, "run")
        self.assertEqual(plan.issues[0].number, 1425)
        self.assertIn("its title", plan.issues[0].reason)

    def test_prose_mention_is_never_a_closing_key(self):
        plan = plan_closing(
            REPO, pr(title="The thing lands",
                     body="Kin to GR #1479, which stands open."),
            {}, set())
        self.assertEqual(plan.action, "no-refs")

    def test_unmerged_stands_down(self):
        plan = plan_closing(REPO, pr(merged_at=None), {}, set())
        self.assertEqual(plan.action, "not-merged")

    def test_marked_issue_stands_down(self):
        plan = plan_closing(REPO, pr(), {1425: "open"}, {1425})
        self.assertEqual(plan.issues[0].action, "already")

    def test_closed_without_record_still_earns_the_rest(self):
        plan = plan_closing(REPO, pr(), {1425: "closed"}, set())
        self.assertEqual(plan.issues[0].action, "record-only")


class ProveSummary(unittest.TestCase):
    def test_lifted_whole(self):
        text = prove_summary(BODY)
        self.assertIsNotNone(text)
        self.assertTrue(text.startswith("Prove, cheap half"))
        self.assertIn("file-cap PASS", text)

    def test_absent_names_none(self):
        self.assertIsNone(prove_summary("prose only\n\nRefs #1\n"))
        self.assertIsNone(prove_summary(None))

    def test_proof_word_lifts_too(self):
        text = prove_summary(
            "The build.\n\n**Proof.** Cheap gates local: "
            "setup verify PASS.\n\nMore prose.")
        self.assertIsNotNone(text)
        self.assertIn("Cheap gates local", text)


class ChecksSummary(unittest.TestCase):
    def test_latest_per_name_all_green(self):
        # The older failed run of "tests" is superseded
        # by its later green re-run: latest per name.
        payload = checks(
            run("tests", conclusion="failure",
                started="2026-12-20T01:30:00Z"),
            run("tests"), run("prove"))
        self.assertEqual(
            checks_summary(payload),
            "2 checks on the merged head, all settled green")

    def test_failing_named(self):
        text = checks_summary(checks(run("tests", "failure")))
        self.assertIn("not green (tests)", text)

    def test_unsettled_named(self):
        text = checks_summary(checks(run("tests", None, "in_progress")))
        self.assertIn("unsettled", text)

    def test_unreadable_named(self):
        self.assertIn("could not be taken", checks_summary(None))


class Derivations(unittest.TestCase):
    def test_receipt_is_the_boards_facts(self):
        line = derive_receipt(REPO, pr(), GREEN)
        self.assertTrue(line.startswith(
            "- PR #1485 (merge f83d698b) — GR #1425: "
            "The thing lands."))
        self.assertIn("Merged 2026-12-20T02:03:14Z", line)
        self.assertIn("all settled green", line)
        self.assertNotIn("\n", line)

    def test_record_carries_marker_prove_and_acts(self):
        acts = Acts(pickup="the worktree and branch swept",
                    receipt="appended to the ledger",
                    close="the issue closes in this act",
                    successor="GR #1505, woken by the wake")
        text = derive_record(
            REPO, pr(), GREEN, None, {1425: {"state": "closed"}},
            ("deleted", "the clone it stood in"), acts)
        self.assertIn(marker(REPO, 1485, SHA), text)
        self.assertIn("Prove, cheap half", text)
        self.assertIn("the worktree and branch swept", text)
        self.assertIn("GR #1505, woken by the wake", text)

    def test_marker_read_back(self):
        self.assertTrue(has_marker(
            ["noise", f"x {marker(REPO, 1485, SHA)} y"],
            REPO, 1485, SHA))
        self.assertFalse(has_marker(["noise"], REPO, 1485, SHA))


class Pickup(unittest.TestCase):
    def test_merged_branch_sweeps_at_zero_grace(self):
        disp = pickup_disposition(
            REPO, "/clone", "/wt", "seat/1425-thing", 1485,
            merged_at=1000.0, now=1000.0)
        self.assertEqual(disp.action, SWEEP)

    def test_detached_worktree_is_named(self):
        disp = pickup_disposition(
            REPO, "/clone", "/wt", None, 1485,
            merged_at=1000.0, now=2000.0)
        self.assertEqual(disp.action, NAMED)


if __name__ == "__main__":
    unittest.main()
