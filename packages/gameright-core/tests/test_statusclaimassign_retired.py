from __future__ import annotations
from statusclaimassignkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from gameright.core import (
    found,
    statusclaim,
    statusclaimjournal,
    statusclaims,
    statusclaimssweep,
)
from statusclaimassignkit import ME, NOW, ROW_BODY, RetiredActCase, stamp, standing


class RetiredActTests(RetiredActCase):
    def test_a_claim_declines_and_writes_nothing(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="b1")
        self.assert_retired(run, 7)

    def test_a_release_declines_and_writes_nothing(self):
        self.board.add_issue(7, body=ROW_BODY, assignees=["acme"])
        run = self.act(7, release=True)
        self.assert_retired(run, 7, assignees=["acme"])

    def test_no_row_record_changes_nothing(self):
        # The gate is retired, not relocated: an issue
        # whose body carries no Row record gets the same
        # refusal — the door leg retired with the acts.
        self.board.add_issue(9, body="No record stands here.")
        run = self.act(9)
        self.assert_retired(run, 9)


class LedgerTests(unittest.TestCase):
    def entry(self, assignees, claims, comments=()):
        return statusclaims.issue_ledger_assignment(
            7, list(comments), assignees, claims, [], NOW)

    def test_a_standing_hold_reads_standing(self):
        entry = self.entry(
            [{"login": "acme"}],
            [standing(ME, NOW - timedelta(hours=1))],
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["state"], "standing")
        self.assertEqual(entry["claims"][0]["agent"], ME)

    def test_a_hold_stands_on_the_derivation_alone(self):
        # The assignment field corroborates; it does not
        # constitute. A derived hold with no assignment
        # stands — the sweep's missing board half is its
        # own reconciliation, not the hold's defect.
        entry = self.entry(
            [], [standing(ME, NOW - timedelta(hours=1))])
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["state"], "standing")
        self.assertNotIn("assignment_fossil", entry)

    def test_an_assignment_with_no_derived_hold_is_unrecorded(self):
        entry = self.entry([{"login": "acme"}], [])
        self.assertEqual(entry["claims"][0]["state"], "unrecorded")

    def test_fresh_activity_without_a_hold_is_unrecorded(self):
        # The windowed read's scan-bounded state retired
        # with the window (GR #1729): fresh board
        # activity cannot place a holder beyond the
        # derivation, because the derivation has no
        # beyond — the assignment reads unrecorded.
        entry = self.entry(
            [{"login": "acme"}], [],
            comments=[{
                "body": "work is moving",
                "createdAt": stamp(NOW - timedelta(hours=1)),
            }],
        )
        self.assertEqual(entry["claims"][0]["state"], "unrecorded")

    def test_a_dead_hold_under_a_standing_assignment_is_a_fossil(self):
        entry = self.entry(
            [{"login": "acme"}],
            [standing(ME, NOW - timedelta(hours=72))],
        )
        self.assertEqual(entry["claims"][0]["state"], "lapsed")
        self.assertTrue(entry["assignment_fossil"])

    def test_no_assignment_and_no_hold_is_no_entry(self):
        self.assertIsNone(self.entry([], []))
