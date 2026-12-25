from roadmapkit import *  # noqa: F401,F403
import unittest
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)
from roadmapkit import FakeGh, gh_issue


# ---------------------------------------------------------------------------
# #260: derivation — a cited item's state is computed from its
# issues' live states at generation time (list / show / render /
# check); the stored status is the offline fallback, and a manual
# item's declared state. The gh side is the same FakeGh seam as
# the drift read's tests.
# ---------------------------------------------------------------------------


DERIVE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 11
    status: planned
  - id: half-piece
    title: Half piece
    milestone: M1
    issue: 12, 13
    status: planned
  - id: open-piece
    title: Open piece
    milestone: M1
    issue: 14
    status: done
  - id: hand-piece
    title: Hand piece
    milestone: M1
    manual: kept by hand — this fixture's board does not track it
    status: in-progress
"""


def derive_gh():
    """The board for DERIVE_SOURCE: #11 closed (landed-piece
    derives done), #12 closed + #13 open (half-piece derives
    in-progress), #14 open (open-piece derives planned)."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            11: gh_issue(11, "CLOSED", [], "Landed"),
            12: gh_issue(12, "CLOSED", [], "Half A"),
            13: gh_issue(13, "OPEN", [], "Half B"),
            14: gh_issue(14, "OPEN", [], "Open"),
        },
    )


class DerivationUnitTests(unittest.TestCase):
    def test_derived_status_rules(self):
        self.assertEqual(
            roadmap_mod._derived_status(["CLOSED", "CLOSED"]), "done"
        )
        self.assertEqual(
            roadmap_mod._derived_status(["CLOSED", "OPEN"]), "in-progress"
        )
        self.assertEqual(roadmap_mod._derived_status(["OPEN"]), "planned")
        self.assertEqual(roadmap_mod._derived_status(["CLOSED"]), "done")

    def test_multi_issue_field_parses_to_numbers(self):
        rm = parse_roadmap(DERIVE_SOURCE)
        self.assertEqual(rm.item_by_id("half-piece").issues, [12, 13])
        self.assertEqual(rm.item_by_id("landed-piece").issues, [11])
        self.assertEqual(rm.item_by_id("hand-piece").issues, [])
        self.assertIn("kept by hand", rm.item_by_id("hand-piece").manual)

    def test_bad_issue_list_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    issue: 12, x\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(any("`issue:` is '12, x'" in p for p in problems),
                        problems)

    def test_citation_problems_cover_the_shapes(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n"
            "  - id: both\n    title: Both\n    milestone: M1\n"
            "    issue: 7\n    manual: a reason\n"
            "  - id: reasonless\n    title: Reasonless\n"
            "    milestone: M1\n    manual:\n"
            "  - id: fine\n    title: Fine\n    milestone: M1\n"
            "    manual: kept by hand, stated\n"
        )
        problems = roadmap_mod.citation_problems(rm)
        joined = "\n".join(problems)
        self.assertIn("item bare cites no issue", joined)
        self.assertIn("item both cites issue(s) and is marked", joined)
        self.assertIn("item reasonless is marked `manual:` with no reason",
                      joined)
        self.assertNotIn("item fine", joined)
