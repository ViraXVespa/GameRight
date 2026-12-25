from statuspacketkit import *  # noqa: F401,F403
from statuspacketderivkit import DerivationCases  # noqa: F401
from statuspacketcitekit import AlsoCitesCases  # noqa: F401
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


class RoadmapDerivationTests(DerivationCases, AlsoCitesCases, unittest.TestCase):
    """Issue #264: the summary derives cited items' states from
    the run's live issue read, like gameright.doc.roadmap does
    (#260) — all-closed done, mixed not-done, manual honoured —
    and degrades to a named source-state when no whole board
    read stands behind it. The doc-side pin over these same
    shapes lives in gameright-doc's parity tests."""

    TODAY = datetime(2026, 1, 16).date()












    def test_ahead_item_keeps_its_stated_state(self):
        # Issues #1276/#757: `ahead:` is the schema's own field
        # — it reads through the subset (it once refused the
        # whole file and the packet fell back to a carried
        # figure) — and a cited item whose stored status stands
        # ahead of the board's derivation on that evidence
        # keeps its stored status: named in the derivation's
        # `ahead` list, not `changed`, and counted at the
        # stored state.
        source = """\
milestones:
  M1: Core

items:
  - id: lead-piece
    title: Lead piece
    milestone: M1
    issue: 61
    status: in-progress
    ahead: the programme is mid-flight; its issue closes at the end
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 62
    status: planned
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {61: "OPEN", 62: "CLOSED"},
            head={"source": "github"},
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            section["derivation"],
            {
                "state": "live",
                "changed": ["landed-piece"],
                "ahead": ["lead-piece"],
            },
        )
        self.assertEqual(
            section["stamp"]["items"],
            {"lead-piece": "in-progress", "landed-piece": "done"},
        )
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)

    def test_ahead_derivation_words_name_the_stated_items(self):
        # The summary line's clause, in the doc reader's own
        # words (#757): the stated items stand named as ahead
        # on their evidence, apart from the items that differ.
        words = statuspacket._derivation_words(
            {
                "state": "live",
                "changed": ["landed-piece"],
                "ahead": ["lead-piece"],
            }
        )
        self.assertEqual(
            words,
            "state derived live from GitHub issues: "
            "1 item(s) differ from the source's stored status "
            "(landed-piece); 1 item(s) stand ahead of the "
            "board's derivation on their `ahead:` stated "
            "evidence (lead-piece) — their stored status is "
            "the state the surfaces carry",
        )

    def test_stored_done_is_never_honored_by_ahead(self):
        # Done is the board's word alone (#757): a stored done
        # over an open cited issue derives as usual and lands
        # in `changed`, never in `ahead`.
        source = """\
milestones:
  M1: Core

items:
  - id: claimed-piece
    title: Claimed piece
    milestone: M1
    issue: 63
    status: done
    ahead: the work feels finished at this desk
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {63: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["claimed-piece"]},
        )

    def test_ahead_mark_without_evidence_derives_as_usual(self):
        # An `ahead:` line carrying no stated evidence honors
        # nothing — the schema's own check refuses such a file;
        # the packet's mirror simply derives the item.
        source = """\
milestones:
  M1: Core

items:
  - id: bare-piece
    title: Bare piece
    milestone: M1
    issue: 64
    status: in-progress
    ahead:
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {64: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["bare-piece"]},
        )

    def test_unknown_item_field_still_refuses(self):
        # The cure is the schema's fields being known, not the
        # reader going permissive (#1276): a field the schema
        # does not carry still takes the read down, in plain
        # words naming it.
        source = """\
milestones:
  M1: Core

items:
  - id: odd-piece
    title: Odd piece
    milestone: M1
    bogus: not a schema field
    status: planned
"""
        section, problem = roadmap_summary(source, self.TODAY)
        self.assertIsNone(section)
        self.assertIn("bogus", problem)
