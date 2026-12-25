from statusclaimssweepkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from statusclaimssweepkit import FakeGh, NOW, claim_block, comment, issue, release_block, sweep


class LabelReconciliationTests(unittest.TestCase):
    def test_a_live_claim_without_its_labels_is_labelled(self):
        gh = FakeGh([issue(7, [claim_block("hq", NOW - timedelta(hours=2))])])
        self.assertEqual(sweep(gh), [(7, "labelled+active-labelled")])
        self.assertEqual(gh.added, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])

    def test_the_board_labels_are_created_when_the_board_lacks_them(self):
        gh = FakeGh(
            [issue(7, [claim_block("hq", NOW - timedelta(hours=2))])],
            board=[],
        )
        self.assertEqual(sweep(gh), [(7, "labelled+active-labelled")])
        self.assertEqual(gh.created, ["claimed", "active"])

    def test_a_live_claim_with_its_labels_is_held_and_untouched(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed", "active"])
        ])
        self.assertEqual(sweep(gh), [(7, "held")])
        self.assertEqual((gh.posted, gh.added, gh.removed), ([], [], []))

    def test_a_live_claim_missing_only_its_active_label_gets_it(self):
        # The pair's first mismatch form (issue #1184): a
        # hold the pre-pair claim act left standing —
        # claimed without active — is completed, not
        # disturbed.
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed"])
        ])
        self.assertEqual(sweep(gh), [(7, "active-labelled")])
        self.assertEqual(gh.added, [(7, "active")])
        self.assertEqual(gh.posted, [])

    def test_a_released_claims_label_comes_off_silently(self):
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=5)),
                release_block("hq", NOW - timedelta(hours=1)),
            ], labels=["claimed"])
        ])
        self.assertEqual(sweep(gh), [(7, "label-removed (released)")])
        self.assertEqual(gh.posted, [])

    def test_a_released_claims_pair_comes_off_together(self):
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=5)),
                release_block("hq", NOW - timedelta(hours=1)),
            ], labels=["claimed", "active"])
        ])
        self.assertEqual(
            sweep(gh),
            [(7, "label-removed (released)"
                 "+active-label-removed (released)")],
        )
        self.assertEqual(gh.removed, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])

    def test_a_label_with_no_claim_under_it_comes_off(self):
        gh = FakeGh([issue(7, [comment("just a note", NOW)], labels=["claimed"])])
        self.assertEqual(sweep(gh), [(7, "label-removed (no claim)")])

    def test_an_active_label_with_no_claim_under_it_comes_off(self):
        # The pair's second mismatch form: the companion
        # standing alone, with no hold under it at all.
        gh = FakeGh([issue(7, [comment("just a note", NOW)], labels=["active"])])
        self.assertEqual(
            sweep(gh), [(7, "active-label-removed (no claim)")]
        )
        self.assertEqual(gh.removed, [(7, "active")])

    def test_a_closed_issue_wearing_the_label_loses_it(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed"], state="closed")
        ])
        self.assertEqual(sweep(gh), [(7, "closed-label-removed")])
        self.assertEqual(gh.removed, [(7, "claimed")])

    def test_a_closed_issue_wearing_the_pair_loses_both(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed", "active"], state="closed")
        ])
        self.assertEqual(
            sweep(gh),
            [(7, "closed-label-removed+closed-active-label-removed")],
        )
        self.assertEqual(gh.removed, [(7, "claimed"), (7, "active")])

    def test_an_issue_with_nothing_claim_shaped_is_not_walked(self):
        gh = FakeGh([issue(7, [comment("just a note", NOW)])])
        self.assertEqual(sweep(gh), [])
