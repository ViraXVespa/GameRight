from roadmapkit import *  # noqa: F401,F403
from test_roadmap_v3_parser import PILLAR_SOURCE
from roadmapkit import README, TreeCase


PEN_SPLIT_SOURCE = """\
mode: pillars

pillars:
  P1: Foundations

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    pillar: P1
    status: done
  - id: pen-open
    title: Pen open
    manual: fixture — no GitHub board
  - id: pen-wip
    title: Pen wip
    manual: fixture — no GitHub board
    status: pending-verification
  - id: pen-done
    title: Pen done
    manual: fixture — no GitHub board
    status: done
"""


PEN_SPLIT_MILESTONE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    milestone: M1
    status: done
  - id: pen-open
    title: Pen open
    manual: fixture — no GitHub board
  - id: pen-done
    title: Pen done
    manual: fixture — no GitHub board
    status: done
"""


PEN_ALL_DONE_SOURCE = """\
mode: pillars

pillars:
  P1: Foundations

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    pillar: P1
    status: done
  - id: pen-done
    title: Pen done
    manual: fixture — no GitHub board
    status: done
  - id: pen-done-two
    title: Pen done two
    manual: fixture — no GitHub board
    status: done
"""


class PenCountTests(TreeCase):
    """#130: headline pen counts name unfinished work only;
    finished pen items are noted separately, never counted as
    outstanding. pending-verification is unfinished (built, not
    done), exactly as in the group counts."""

    def test_split_pen_counts_unfinished_only(self):
        # PEN_SPLIT_SOURCE's pen: planned + pending-verification
        # open, one done -> 2 outstanding, 1 done.
        self.write("design/roadmap.yaml", PEN_SPLIT_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 1 pieces done (100%), and 2 in the holding pen "
            "(1 done).**",
            readme,
        )
        self.assertIn(
            "- Holding pen — 2 open (1 done), not yet assigned to "
            "a pillar",
            readme,
        )
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn(
            "- Holding pen: 2 open (1 done), not yet assigned to a "
            "pillar (not counted in the progress above).",
            doc,
        )
        # The pen section still enumerates everything it holds.
        self.assertIn("## Holding pen (3)", doc)
        self.assertIn("**Pen done**", doc)

        checked = self.roadmap("check")
        self.assertEqual(checked.status, "PASS")
        self.assertIn("2 in the holding pen (1 done)", checked.lines[0])
        self.assertEqual(checked.fields["pen"], 2)
        self.assertEqual(checked.fields["pen_done"], 1)

        listed = self.roadmap("list")
        self.assertIn("2 in the holding pen (1 done)", listed.lines[0])
        self.assertEqual(listed.fields["pen"], 2)
        self.assertEqual(listed.fields["pen_done"], 1)
        # The whole list's pen enumeration still shows every item.
        whole = self.roadmap("list", all=True)
        self.assertIn("  done: pen-done — Pen done (done)", whole.lines)

        shown = self.roadmap("show")
        self.assertIn("holding pen: 2 open (1 done)", shown.lines)

    def test_split_pen_in_milestone_mode(self):
        self.write("design/roadmap.yaml", PEN_SPLIT_MILESTONE_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 1 pieces done (100%), and 1 in the holding pen "
            "(1 done).**",
            readme,
        )
        self.assertIn(
            "- Holding pen — 1 open (1 done), not yet assigned to "
            "a milestone",
            readme,
        )

    def test_all_done_pen_reads_zero_outstanding(self):
        self.write("design/roadmap.yaml", PEN_ALL_DONE_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 1 pieces done (100%), and 0 in the holding pen "
            "(2 done).**",
            readme,
        )
        self.assertIn(
            "- Holding pen — 0 open (2 done), not yet assigned to "
            "a pillar",
            readme,
        )
        checked = self.roadmap("check")
        self.assertIn("0 in the holding pen (2 done)", checked.lines[0])
        self.assertEqual(checked.fields["pen"], 0)
        self.assertEqual(checked.fields["pen_done"], 2)
        shown = self.roadmap("show")
        self.assertIn("holding pen: 0 open (2 done)", shown.lines)

    def test_empty_pen_has_no_pen_mention(self):
        self.write(
            "design/roadmap.yaml",
            "mode: pillars\n\npillars:\n  P1: Foundations\n\nitems:\n"
            "  - id: done-piece\n    title: Done piece\n"
            "    pillar: P1\n    manual: fixture — no GitHub board\n"
            "    status: done\n",
        )
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("Holding pen", readme)
        checked = self.roadmap("check")
        self.assertNotIn("holding pen", checked.lines[0])
        self.assertEqual(checked.fields["pen"], 0)
        self.assertEqual(checked.fields["pen_done"], 0)

    def test_pen_with_nothing_done_keeps_the_plain_wording(self):
        # PILLAR_SOURCE's pen is two planned items: the lines read
        # exactly as they did before #130 — the split appears only
        # once some pen work is finished.
        self.write("design/roadmap.yaml", PILLAR_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(", and 2 in the holding pen.**", readme)
        self.assertIn(
            "- Holding pen — 2 not yet assigned to a pillar", readme
        )
        checked = self.roadmap("check")
        self.assertEqual(checked.fields["pen"], 2)
        self.assertEqual(checked.fields["pen_done"], 0)
