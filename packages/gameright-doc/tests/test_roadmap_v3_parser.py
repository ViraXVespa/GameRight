from roadmapkit import *  # noqa: F401,F403
import unittest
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
from roadmapkit import RefusedCase, TreeCase


# ---------------------------------------------------------------------------
# v2 (#118) as converted by v3 (#134): the layered pillars-over-
# milestones shape is retired. LAYERED_SOURCE is the old v2 fixture
# verbatim — it still parses (the parser records what it must
# refuse), and validation refuses it in plain words. PILLAR_SOURCE
# is the same roadmap converted to pillar mode: the pillars are the
# groups, the items name theirs directly.
# ---------------------------------------------------------------------------


LAYERED_SOURCE = """\
# A v2 comment that must survive edits.
pillars:
  P1: Foundations
  P2: "Later: the rest"

milestones:
  M1:
    title: "Core: the foundation"
    pillar: P1
  M2: Toolsets
  M3:
    title: Later work
    pillar: P2

items:
  - id: done-piece
    title: Done piece
    milestone: M1
    status: done
  - id: audited-piece
    title: Audited piece
    milestone: M2
  - id: cpu-piece
    title: CPU piece
    milestone: M3
    status: in-progress
    needs: none
  - id: gpu-piece
    title: GPU piece
    milestone: M3
    needs: gpu
  - id: pen-piece
    title: Pen piece
  - id: pen-wip
    title: Pen wip
    needs: gpu
"""


PILLAR_SOURCE = """\
# A v3 comment that must survive edits.
mode: pillars

pillars:
  P1: Foundations
  P2: Tooling
  P3: "Later: the rest"

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    pillar: P1
    status: done
  - id: audited-piece
    title: Audited piece
    manual: fixture — no GitHub board
    pillar: P2
  - id: cpu-piece
    title: CPU piece
    manual: fixture — no GitHub board
    pillar: P3
    status: in-progress
    needs: none
  - id: gpu-piece
    title: GPU piece
    manual: fixture — no GitHub board
    pillar: P3
    needs: gpu
  - id: pen-piece
    title: Pen piece
    manual: fixture — no GitHub board
  - id: pen-wip
    title: Pen wip
    manual: fixture — no GitHub board
    needs: gpu
"""


class V3ParserTests(RefusedCase, unittest.TestCase):
    def test_pillar_mode_source_parses(self):
        rm = parse_roadmap(PILLAR_SOURCE)
        self.assertEqual(rm.mode, "pillars")
        self.assertEqual([p.id for p in rm.pillars], ["P1", "P2", "P3"])
        self.assertEqual(rm.pillars[2].title, "Later: the rest")
        self.assertEqual(
            [it.id for it in rm.pen_items()], ["pen-piece", "pen-wip"]
        )
        self.assertEqual(rm.item_by_id("gpu-piece").pillar, "P3")
        self.assertEqual(rm.item_by_id("gpu-piece").needs, "gpu")
        self.assertEqual(
            [it.id for it in rm.items_of_group("P2")], ["audited-piece"]
        )

    def test_layered_source_still_parses_for_the_refusal(self):
        rm = parse_roadmap(LAYERED_SOURCE)
        self.assertEqual(rm.mode, "milestones")  # absent mode = milestones
        self.assertEqual(rm.milestones[0].pillar, "P1")

    def test_mode_and_dates_parse(self):
        rm = parse_roadmap(
            "mode: pillars\nstart: 2026-01-01\ndeadline: 2026-03-01\n\n"
            "pillars:\n  P1: X\n\nitems:\n"
        )
        self.assertEqual((rm.mode, rm.start, rm.deadline),
                         ("pillars", "2026-01-01", "2026-03-01"))

    def test_nested_pillar_entry_parses(self):
        rm = parse_roadmap(
            "mode: pillars\n\npillars:\n  P1:\n    title: Foundations\n"
            "    stretch: true\n    by: 2026-02-01\n\nitems:\n"
        )
        p = rm.pillars[0]
        self.assertEqual((p.title, p.stretch, p.by),
                         ("Foundations", "true", "2026-02-01"))
        self.assertTrue(p.nested)

    def test_group_field_parses(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    group: rendering\n"
        )
        self.assertEqual(rm.items[0].group, "rendering")

    def test_folded_nested_title(self):
        rm = parse_roadmap(
            "milestones:\n  M1:\n    title: >-\n      A folded\n      nested title\n"
        )
        self.assertEqual(rm.milestones[0].title, "A folded nested title")

    def test_refuses_unknown_milestone_field(self):
        self.assertRefused(
            "milestones:\n  M1:\n    title: X\n    bogus: y\n", "one of"
        )

    def test_refuses_repeated_milestone_field(self):
        self.assertRefused(
            "milestones:\n  M1:\n    title: X\n    title: Y\n", "repeats"
        )


class V3ValidationTests(TreeCase):
    def test_layered_shape_is_refused_naming_the_migration(self):
        self.write("design/roadmap.yaml", LAYERED_SOURCE)
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("declares a `pillars:` section in milestone mode", joined)
        self.assertIn("milestone M1 carries `pillar: P1`", joined)
        self.assertIn("roadmap model v3", joined)
        self.assertIn("set `mode: pillars`", joined)
        # And every other action refuses the same way, in plain words.
        listed = self.roadmap("list")
        self.assertEqual(listed.status, "FAIL")
        self.assertIn("refusing to edit", listed.lines[0])

    def test_duplicate_pillar_and_unknown_item_pillar_are_problems(self):
        self.write(
            "design/roadmap.yaml",
            "mode: pillars\n\npillars:\n  P1: One\n  P1: Again\n\nitems:\n"
            "  - id: a\n    title: A\n    pillar: P9\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("pillar P1 is declared twice", joined)
        self.assertIn("pillar P9 is not declared", joined)

    def test_milestones_section_in_pillar_mode_is_a_problem(self):
        rm = parse_roadmap(
            "mode: pillars\n\npillars:\n  P1: X\n\nmilestones:\n  M1: Y\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(
            any("no milestone layer" in p for p in problems), problems
        )

    def test_wrong_group_field_for_the_mode_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    pillar: P1\n"
        )
        self.assertTrue(
            any("names `pillar: P1` in milestone mode" in p
                for p in roadmap_problems(rm))
        )
        rm = parse_roadmap(
            "mode: pillars\n\npillars:\n  P1: X\n\nitems:\n"
            "  - id: a\n    title: A\n    milestone: M1\n"
        )
        self.assertTrue(
            any("names `milestone: M1` in pillar mode" in p
                for p in roadmap_problems(rm))
        )

    def test_bad_mode_and_bad_dates_are_problems(self):
        rm = parse_roadmap("mode: sideways\nstart: Jan 1\ndeadline: 2026-13-01\n")
        problems = roadmap_problems(rm)
        self.assertTrue(any("`mode:` is 'sideways'" in p for p in problems))
        self.assertTrue(any("`start:` is 'Jan 1'" in p for p in problems))
        self.assertTrue(any("`deadline:` is '2026-13-01'" in p for p in problems))

    def test_pen_item_is_not_a_problem(self):
        self.write("design/roadmap.yaml", PILLAR_SOURCE)
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertIn("3 pillar(s)", found.lines[0])
        self.assertIn("2 in the holding pen", found.lines[0])


class V3StateTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_SOURCE)

    def test_audited_and_skip_audit_states(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "PASS")
        self.assertIn("P2 — Tooling: 0 of 1 done (Audited)", found.lines)
        self.assertIn("P1 — Foundations: 1 of 1 done (Done)", found.lines)
        self.assertIn(
            "P3 — Later: the rest: 0 of 2 done (In Progress)", found.lines
        )
        # Skip-audit: an item starting moves its pillar straight
        # from audited to in-progress.
        self.assertEqual(
            self.roadmap("set", id="audited-piece", status="in-progress").status,
            "PASS",
        )
        found = self.roadmap("list")
        self.assertIn("P2 — Tooling: 0 of 1 done (In Progress)", found.lines)
