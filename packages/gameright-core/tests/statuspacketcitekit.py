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


class AlsoCitesCases:
    def test_also_cites_extend_the_citation_set(self):
        source = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: done
    want: >-
      Issue #41; also cites #42
"""
        # Primary closed, also-cited open: NOT done — the whole
        # point of collecting both shapes (#268).
        section, problem = roadmap_summary(
            source, self.TODAY, {41: "CLOSED", 42: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["rel-piece"]},
        )
        # The whole set closed: done, and nothing differs.
        section, problem = roadmap_summary(
            source, self.TODAY, {41: "CLOSED", 42: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(
            section["derivation"], {"state": "live", "changed": []}
        )

    def test_also_cites_collects_every_number_in_the_clause(self):
        source = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: planned
    want: >-
      Issue #41; also cites #42 and #43. Sequenced after #99.
"""
        # #43 open → not done, even though #41/#42 closed and a
        # later sentence names #99 (not a citation, and absent
        # from the board — it must not degrade the read either).
        section, problem = roadmap_summary(
            source, self.TODAY,
            {41: "CLOSED", 42: "CLOSED", 43: "OPEN"},
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(section["derivation"]["state"], "live")
        section, problem = roadmap_summary(
            source, self.TODAY,
            {41: "CLOSED", 42: "CLOSED", 43: "CLOSED"},
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)

    def test_also_cites_consumption_is_strict(self):
        # #268's consumer, mirrored: the list after "also cites"
        # is numbers joined by commas, "and" or "&", and stops
        # at the first other word — a #N later in the prose is a
        # mention, not a citation. Here the consumed list is #42
        # alone; the mentioned #43 is not collected, not read,
        # and cannot degrade or block the derivation.
        source = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: planned
    want: >-
      Issue #41; also cites #42, the related #43 work
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {41: "CLOSED", 42: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["rel-piece"]},
        )

    def test_also_cites_are_read_from_the_title_too(self):
        # The prose fields are `title` and `want` (#268), and
        # the verb may be "cite"/"citing" as well as "cites".
        source = """\
milestones:
  M1: Core

items:
  - id: titled-piece
    title: "Titled piece, also citing #52"
    milestone: M1
    issue: 51
    status: done
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {51: "CLOSED", 52: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["titled-piece"]},
        )
