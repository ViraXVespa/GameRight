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
from statusclaimassignkit import FakeJournal, ME, NOW, OTHER, REPO, SweepFakeGh, stamp, standing, sweep_issue


class AssignmentSweepTests(unittest.TestCase):
    def sweep(self, gh, journal):
        return statusclaimssweep.ClaimsSweep(
            gh, dict(statusclaimssweep.DEFAULTS), NOW,
            form="assignment", journal=journal, repo=REPO,
        ).sweep()

    def test_a_fossil_assignment_and_the_retired_pair_come_off(self):
        gh = SweepFakeGh([
            sweep_issue(7, labels=["claimed", "active"],
                        assignees=["acme"]),
        ])
        journal = FakeJournal(
            [standing(ME, NOW - timedelta(hours=72))])
        results = self.sweep(gh, journal)
        self.assertEqual(gh.unassigned, [(7, "acme")])
        self.assertEqual(
            gh.removed_labels, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])
        self.assertIn("assignment-cleared", results[0][1])

    def test_a_live_hold_keeps_its_assignment_and_gains_a_missing_one(self):
        gh = SweepFakeGh([sweep_issue(7), sweep_issue(8, assignees=["acme"])])
        journal = FakeJournal([
            standing(ME, NOW - timedelta(hours=1), issue=7, seq=1),
            standing(OTHER, NOW - timedelta(hours=1), issue=8, seq=2),
        ])
        self.sweep(gh, journal)
        self.assertEqual(gh.assigned, [(7, "acme")])
        self.assertEqual(gh.unassigned, [])
        self.assertEqual(gh.posted, [])

    def test_an_unrecorded_assignment_is_cleared_even_with_fresh_activity(self):
        # The scan-bounded stay retired with the window:
        # fresh board activity no longer shields an
        # assignment the journal never effected — the
        # derivation is whole, and the sweep clears the
        # unrecorded assignment it names.
        record = sweep_issue(7, assignees=["acme"])
        record["comments"] = [{
            "body": "work is moving",
            "createdAt": stamp(NOW - timedelta(hours=1)),
        }]
        gh = SweepFakeGh([record])
        results = self.sweep(gh, FakeJournal())
        self.assertEqual(gh.unassigned, [(7, "acme")])
        self.assertIn("assignment-cleared", results[0][1])


if __name__ == "__main__":
    unittest.main()
