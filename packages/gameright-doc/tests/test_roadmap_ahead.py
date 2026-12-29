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
from test_roadmap_derivation import DERIVE_SOURCE
from roadmapkit import FakeGh, README, TreeCase, gh_issue


# ---------------------------------------------------------------------------
# #757: a stated state ahead of a single open issue — the
# `ahead:` mark names the evidence a cited item's stored status
# rests on when it stands ahead of the state its issues derive;
# derivation honors it as the item's state and names it apart
# from the board-moved divergence. `done` stays the board's
# word alone.
# ---------------------------------------------------------------------------


AHEAD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
  - id: twin-piece
    title: Twin piece
    milestone: M1
    issue: 22
    status: in-progress
  - id: done-piece
    title: Done piece
    milestone: M1
    issue: 23
    ahead: finished in every respect but the paperwork
    status: done
  - id: caught-piece
    title: Caught piece
    milestone: M1
    issue: 24
    ahead: stated while the work was in flight
    status: in-progress
"""


DERIVED_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
"""


def ahead_gh():
    """The board for AHEAD_SOURCE: #21, #22 and #23 open,
    #24 closed. programme-piece's issue derives planned
    against its stated in-progress; twin-piece is the
    same shape with no mark; done-piece claims done over an
    open issue; caught-piece's board has caught up with it."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            21: gh_issue(21, "OPEN", [], "Programme"),
            22: gh_issue(22, "OPEN", [], "Twin"),
            23: gh_issue(23, "OPEN", [], "Done"),
            24: gh_issue(24, "CLOSED", [], "Caught"),
        },
    )


class DerivedUnitTests(unittest.TestCase):
    def test_the_predicate_honors_only_a_standing_lead(self):
        def mark(status, board, text="the evidence"):
            it = Item(fields={
                "status": status, "ahead": text, "issue": "21",
            })
            return roadmap_mod._derived(it, board)

        self.assertTrue(mark("in-progress", "planned"))
        self.assertTrue(mark("pending-verification", "in-progress"))
        self.assertTrue(mark("pending-verification", "planned"))
        # No lead, no honor: equal states and a board ahead of
        # the stored status derive as usual.
        self.assertFalse(mark("in-progress", "in-progress"))
        self.assertFalse(mark("in-progress", "done"))
        self.assertFalse(mark("planned", "planned"))
        # Done is the board's word alone, mark or no mark.
        self.assertFalse(mark("done", "planned"))
        self.assertFalse(mark("done", "in-progress"))
        # A mark with no text states nothing.
        self.assertFalse(mark("in-progress", "planned", text="  "))

    def test_citation_problems_cover_the_ahead_shapes(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: empty\n    title: Empty\n    milestone: M1\n"
            "    issue: 7\n    ahead:\n"
            "  - id: unmoored\n    title: Unmoored\n"
            "    milestone: M1\n    manual: kept by hand\n"
            "    ahead: evidence with nothing to stand ahead of\n"
            "  - id: fine\n    title: Fine\n    milestone: M1\n"
            "    issue: 9\n    ahead: the evidence, named\n"
        )
        problems = roadmap_mod.citation_problems(rm)
        joined = "\n".join(problems)
        self.assertIn(
            "item empty is marked `ahead:` with no stated evidence",
            joined,
        )
        self.assertIn(
            "item unmoored is marked `ahead:` but cites no issue",
            joined,
        )
        self.assertNotIn("item fine", joined)


class CitationCheckTests(TreeCase):
    def test_no_issue_no_manual_fails_check(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("item bare cites no issue and is not marked `manual:`"
                in ln for ln in found.lines),
            found.lines,
        )

    def test_manual_with_reason_passes_and_keeps_its_state(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: hand\n    title: Hand\n    milestone: M1\n"
            "    manual: kept by hand — no board for this tree\n"
            "    status: in-progress\n",
        )
        self.write("README.md", README)
        self.assertEqual(self.roadmap("render").status, "PASS")
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        listed = self.roadmap("list", all=True)
        self.assertIn(
            "open: hand — Hand (in-progress)", "\n".join(listed.lines)
        )
        shown = self.roadmap("show", id="hand")
        self.assertIn(
            "manual: kept by hand — no board for this tree", shown.lines
        )
        # No citation anywhere: no derivation note is owed.
        self.assertFalse(
            any("derived" in ln for ln in found.lines), found.lines
        )

    def test_set_manual_marks_then_clears(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n",
        )
        self.assertEqual(self.roadmap("check").status, "FAIL")
        found = self.roadmap(
            "set", id="bare", manual="kept by hand — no board"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("manual: >-", self.source_text())
        self.assertIn("kept by hand — no board", self.source_text())
        self.assertEqual(self.roadmap("check").status, "PASS")
        found = self.roadmap("set", id="bare", manual="")
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("manual", self.source_text())
        self.assertEqual(self.roadmap("check").status, "FAIL")

    def test_set_issue_accepts_a_list_and_refuses_repeats(self):
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        found = self.roadmap("set", id="hand-piece", issue="20, 21")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            parse_roadmap(self.source_text())
            .item_by_id("hand-piece").issues,
            [20, 21],
        )
        found = self.roadmap("set", id="hand-piece", issue="22, 22")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("repeats", found.lines[0])
        found = self.roadmap("set", id="hand-piece", issue="11")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("already named by item landed-piece",
                      found.lines[0])
