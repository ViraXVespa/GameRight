from __future__ import annotations
from domainlanekit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone  # noqa: E402
from gameright.signal.commands.lane import (  # noqa: E402
    _card_line,
    _parse_parent,
    _pr_clause,
)

NOW = datetime(2026, 12, 30, 3, 0, tzinfo=timezone.utc)


def _card(**over):
    card = {
        "repo_owner": "ViraXVespa", "repo_name": "GameRight",
        "number": 2760, "title": "a card", "state": "closed",
        "worker_name": "gr-lane-seat",
        "last_movement": NOW - timedelta(minutes=41),
        "pr_repo_owner": "ViraXVespa",
        "pr_repo_name": "GameRight", "pr_number": 2855,
        "pr_state": "merged",
        "verdict": {
            "state": "green",
            "fields": {"checks": 5},
            "failing": [], "pending": [],
        },
    }
    card.update(over)
    return card


class LaneLineShapeTests(unittest.TestCase):
    """The command's line shaping, no server (GR
    #2861): the card line is mechanical — the
    standing, the worker and its movement, the
    carrying PR in the verdict composition's
    words — and an absence the layer states
    stands as itself on the line, never filled
    in and never read as a zero."""

    def test_the_whole_line(self):
        line = _card_line(_card(), NOW)
        self.assertIn("GameRight#2760: closed", line)
        self.assertIn("worker gr-lane-seat", line)
        self.assertIn("41m ago", line)
        self.assertIn("PR GameRight#2855 merged", line)
        self.assertIn("checks green (5 runs settled)", line)

    def test_the_absences_stand_as_themselves(self):
        line = _card_line(
            _card(worker_name=None, last_movement=None,
                  pr_number=None, pr_state=None,
                  verdict=None), NOW)
        self.assertIn("no worker stands on its record", line)
        self.assertIn(
            "no carrying PR stands linked in the layer", line)

    def test_the_red_and_unsettled_forms(self):
        red = _pr_clause(_card(verdict={
            "state": "red", "fields": {"checks": 5},
            "failing": ["tests"], "pending": []}))
        self.assertIn("checks red — failing: tests", red)
        waiting = _pr_clause(_card(verdict={
            "state": "unsettled", "fields": {"checks": 5},
            "failing": [], "pending": ["prove"]}))
        self.assertIn("checks unsettled — waiting on prove",
                      waiting)
        bare = _pr_clause(_card(verdict={
            "state": "unsettled", "fields": {"checks": 0},
            "failing": [], "pending": []}))
        self.assertIn("no checks stand on its row", bare)
        unknown = _pr_clause(_card(verdict={
            "state": "unknown", "fields": {"checks": 0},
            "failing": [], "pending": []}))
        self.assertIn("no verdict derived", unknown)

    def test_the_parent_ref_parses_in_its_form(self):
        self.assertEqual(
            _parse_parent("ViraXVespa/GameRight#2709"),
            ("ViraXVespa", "GameRight", 2709))
        self.assertIsNone(_parse_parent("GameRight#2709"))
        self.assertIsNone(_parse_parent("ViraXVespa/GameRight"))
        self.assertIsNone(_parse_parent(""))


if __name__ == "__main__":
    unittest.main()
