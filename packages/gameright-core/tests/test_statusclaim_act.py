from __future__ import annotations
from statusclaimkit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import found, statusclaim, statusclaimboard, statusclaimtext
from gameright.core.statusclaim import run_claim
from gameright.core.statusclaims import parse_claim_record
from statusclaimkit import ClaimCase, DOOR, ME, NOW, OTHER, REPO, ROW_BODY, claim_comment, make_root


class ClaimAct(ClaimCase):
    def test_the_happy_path_posts_keys_and_labels(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.status, "PASS")
        record = parse_claim_record(self.comments(7)[-1]["body"])
        self.assertEqual(record["row"], "gameright-core")
        self.assertEqual(record["batch"], "claim command")
        self.assertIn("claimed", self.labels(7))
        self.assertIn("active", self.labels(7))
        entry = self.entry(7)
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["agent"], ME)

    def test_a_door_record_claims_the_door_without_a_batch(self):
        self.board.add_issue(8, body="Work.", comments=[DOOR])
        run = self.act(8)
        self.assertEqual(run.status, "PASS")
        record = parse_claim_record(self.comments(8)[-1]["body"])
        self.assertEqual(record["door"], "docs")

    def test_a_door_record_refuses_a_batch(self):
        self.board.add_issue(8, body="Work.", comments=[DOOR])
        run = self.act(8, batch="nope")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(len(self.comments(8)), 1)

    def test_a_task_group_name_is_not_a_door(self):
        self.board.add_issue(
            13, body="Work.\n\nRow: none — door:claims\n")
        with mock.patch.object(
            statusclaimtext, "declared_doors",
            return_value=({"status"}, ""),
        ):
            run = self.act(13)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertTrue(any(
            "design/routes.yaml" in line for line in run.lines))
        self.assertTrue(any("task:*" in line for line in run.lines))
        self.assertEqual(self.comments(13), [])

    def test_an_unread_routes_file_refuses_a_door(self):
        self.board.add_issue(
            14, body="Work.\n\nRow: none — door:status\n")
        with mock.patch.object(
            statusclaimtext, "declared_doors",
            return_value=(
                None, "the GitHub read of design/routes.yaml failed",
            ),
        ):
            run = self.act(14)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertTrue(any("not read" in line for line in run.lines))
        self.assertEqual(self.comments(14), [])

    def test_no_record_refuses_and_posts_nothing(self):
        self.board.add_issue(9, body="Undifferentiated work.")
        run = self.act(9, batch="x")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.comments(9), [])

    def test_a_programme_record_refuses(self):
        self.board.add_issue(10,
                             body="Work.\n\nRow: none — programme\n")
        run = self.act(10, batch="x")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.comments(10), [])

    def test_a_row_record_without_a_batch_refuses(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.comments(7), [])

    def test_another_agents_live_claim_refuses(self):
        self.board.add_issue(11, body=ROW_BODY,
                             comments=[claim_comment(OTHER)])
        run = self.act(11, batch="mine")
        self.assertEqual(run.fields["error"], "held-by-another")
        self.assertEqual(len(self.comments(11)), 1)

    def test_ones_own_standing_claim_completes_idempotently(self):
        self.board.add_issue(12, body=ROW_BODY,
                             comments=[claim_comment(ME)])
        run = self.act(12, batch="theirs")
        self.assertEqual(run.status, "PASS")
        self.assertEqual(len(self.comments(12)), 1)
        self.assertIn("claimed", self.labels(12))
        self.assertIn("active", self.labels(12))

    def test_the_labels_are_created_when_the_board_lacks_them(self):
        self.board.labels[REPO] = ["bug"]
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.status, "PASS")
        self.assertIn("claimed", self.board.labels[REPO])
        self.assertIn("active", self.board.labels[REPO])
        self.assertTrue(any("created it" in line
                            for line in run.lines))

    def test_a_failed_label_application_is_a_named_half_act(self):
        self.board.fail.add("label-add")
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.fields["error"], "half-act-label")
        self.assertEqual(len(self.comments(7)), 1)

    def test_a_failed_active_application_is_a_named_half_act(self):
        # The pair's own half-act (issue #1184): the claim
        # and its claimed label land, the active companion
        # does not — the act names it rather than passing.
        self.board.fail.add("label-add:active")
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.fields["error"], "half-act-label")
        self.assertEqual(len(self.comments(7)), 1)
        self.assertIn("claimed", self.labels(7))
        self.assertNotIn("active", self.labels(7))

    def test_a_closed_issue_refuses(self):
        self.board.add_issue(13, body=ROW_BODY, state="CLOSED")
        run = self.act(13, batch="x")
        self.assertEqual(run.fields["error"], "closed-issue")
        self.assertEqual(self.comments(13), [])

    def test_missing_inputs_refuse_in_plain_words(self):
        base = dict(root=self.root, now=NOW)
        self.assertEqual(run_claim(repo="", issue=7, agent=ME,
                                   **base).fields["error"],
                         "no-repo")
        self.assertEqual(run_claim(repo=REPO, issue=0, agent=ME,
                                   **base).fields["error"],
                         "no-issue")
        self.assertEqual(run_claim(repo=REPO, issue=7, agent="",
                                   **base).fields["error"],
                         "no-agent")

    def test_an_off_board_refuses_naming_the_mode(self):
        root = make_root("claims_mode:\n  default: read\n"
                         f"  {REPO}: off\n")
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, root=root, batch="x")
        self.assertEqual(run.fields["error"], "claims-off")
        self.assertEqual(self.comments(7), [])


if __name__ == "__main__":
    unittest.main()
