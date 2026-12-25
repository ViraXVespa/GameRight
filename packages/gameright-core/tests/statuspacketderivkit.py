from statuspacketkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timezone
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)
from statuspacketkit import DERIVE_ROADMAP_SOURCE, DERIVE_STATES, GITHUB_ROADMAP_SOURCE, ROADMAP_SOURCE


class RoadmapSummaryTests(unittest.TestCase):
    def test_pillar_mode_counts_pen_stretch_and_pace(self):
        section, problem = roadmap_summary(
            ROADMAP_SOURCE, datetime(2026, 1, 16).date()
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["mode"], "pillars")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)
        self.assertEqual(section["percent"], 50)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 1})
        self.assertEqual(
            section["stretch"], {"items": 1, "done": 0, "phase": False}
        )
        pace = section["pace"]
        self.assertEqual(pace["state"], "on-pace")
        self.assertEqual(pace["eta"], "2026-01-31")
        self.assertEqual(pace["deadline"], "2026-01-31")

    def test_stretch_joins_the_counts_in_the_stretch_phase(self):
        source = """\
milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: bonus
    title: Bonus
    milestone: M1
    stretch: true
    status: in-progress
"""
        section, problem = roadmap_summary(source, datetime(2026, 1, 16).date())
        self.assertEqual(problem, "")
        self.assertEqual(section["mode"], "milestones")
        self.assertTrue(section["stretch"]["phase"])
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)

    def test_deadline_only_pace(self):
        source = """\
deadline: 2026-01-31

milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: planned
  - id: b
    title: B
    milestone: M1
    status: planned
"""
        section, problem = roadmap_summary(source, datetime(2026, 1, 16).date())
        self.assertEqual(problem, "")
        pace = section["pace"]
        self.assertEqual(pace["state"], "open")
        self.assertEqual(pace["days_remaining"], 15)
        self.assertEqual(pace["open_pieces"], 2)
        self.assertEqual(pace["needed_per_day"], 0.13)

    def test_out_of_subset_source_is_a_problem(self):
        section, problem = roadmap_summary(
            "surprise: true\n", datetime(2026, 1, 16).date()
        )
        self.assertIsNone(section)
        self.assertIn("line 1", problem)

    def test_bad_date_is_a_problem(self):
        section, problem = roadmap_summary(
            "deadline: soon\n", datetime(2026, 1, 16).date()
        )
        self.assertIsNone(section)
        self.assertIn("deadline", problem)


class DerivationCases:
    def test_all_closed_derives_done(self):
        source = """\
milestones:
  M1: Core

items:
  - id: only-piece
    title: Only piece
    milestone: M1
    issue: 31
    status: planned
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {31: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 1)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["only-piece"]},
        )

    def test_mixed_board_derives_each_item_from_its_citations(self):
        # landed: #11 closed → done (stored planned). half: #12
        # closed + #13 open → in-progress, not done. open: #14
        # open → planned (stored done does not survive). hand:
        # manual, keeps in-progress. pen: #15 closed → done.
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY, DERIVE_STATES
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 4)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 1})
        self.assertEqual(
            section["derivation"],
            {
                "state": "live",
                "changed": [
                    "landed-piece", "half-piece", "open-piece",
                    "pen-piece",
                ],
            },
        )

    def test_manual_items_keep_their_declared_state(self):
        source = """\
milestones:
  M1: Core

items:
  - id: hand-done
    title: Hand done
    milestone: M1
    manual: certified by the shipped packages, not by an issue
    status: done
  - id: hand-open
    title: Hand open
    milestone: M1
    manual: kept by hand — no board tracks it
    status: planned
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {99: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)
        # Nothing cites an issue: no derivation entry is owed.
        self.assertNotIn("derivation", section)

    def test_citation_free_source_has_no_derivation_entry(self):
        section, problem = roadmap_summary(
            GITHUB_ROADMAP_SOURCE, self.TODAY, {1: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertNotIn("derivation", section)

    def test_no_board_read_is_named_source_state(self):
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY
        )
        self.assertEqual(problem, "")
        derivation = section["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertIn("local checkout", derivation["reason"])
        # The counts are the stored ones: open-piece's stored
        # done stands, the pen piece is not done.
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 4)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 0})

    def test_partial_read_is_no_read(self):
        states = dict(DERIVE_STATES)
        del states[14]  # open-piece's citation never answered
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY, states
        )
        self.assertEqual(problem, "")
        derivation = section["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertIn("item open-piece (issue 14)", derivation["reason"])
        self.assertIn("a partial read is no read", derivation["reason"])
        # Nothing derived: even landed-piece keeps stored planned,
        # so the counted done is open-piece's stored done alone.
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 0})

    def test_partial_read_names_the_reads_coverage_not_existence(self):
        # Issue #876: the degradation names the read's failure
        # to cover the citation — never the issue's existence,
        # the wording that once sent readers to check data that
        # was right.
        states = dict(DERIVE_STATES)
        del states[14]
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY, states
        )
        self.assertEqual(problem, "")
        reason = section["derivation"]["reason"]
        self.assertIn("the read failed to cover them", reason)
        self.assertNotIn("may not exist", reason)
