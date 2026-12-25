from roadmapkit import *  # noqa: F401,F403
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
from test_roadmap_v3_parser import PILLAR_SOURCE
from roadmapkit import SOURCE, TreeCase


class V3EditTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_pillar_action_refuses_in_milestone_mode(self):
        before = self.source_text()
        found = self.roadmap("pillar", id="P1", title="Foundations")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("in milestones mode", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_milestone_pillar_flag_is_the_retired_shape(self):
        before = self.source_text()
        found = self.roadmap("milestone", id="M3", title="X", pillar="P1")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no longer join pillars", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_group_extras_set_on_existing_milestone(self):
        found = self.roadmap("milestone", id="M2", stretch="true", by="2026-02-01")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        # The scalar milestone converted to the nested shape, its
        # title carried over, the comment above untouched.
        self.assertIn(
            "  M2:\n    title: Toolsets\n    stretch: true\n    by: 2026-02-01",
            text,
        )
        self.assertIn("# A comment that must survive edits.", text)
        rm = parse_roadmap(text)
        self.assertEqual(rm.milestone_by_id("M2").stretch, "true")
        self.assertEqual(rm.milestone_by_id("M2").by, "2026-02-01")
        cleared = self.roadmap("milestone", id="M2", stretch="false", by="")
        self.assertEqual(cleared.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.milestone_by_id("M2").stretch, "")
        self.assertEqual(rm.milestone_by_id("M2").by, "")
        self.assertEqual(rm.milestone_by_id("M2").title, "Toolsets")

    def test_group_create_with_extras_writes_nested_block(self):
        found = self.roadmap(
            "milestone", id="M3", title="Bonus round", stretch="true"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "  M3:\n    title: Bonus round\n    stretch: true",
            self.source_text(),
        )

    def test_bad_stretch_and_by_values_refuse(self):
        before = self.source_text()
        self.assertEqual(
            self.roadmap("milestone", id="M2", stretch="maybe").status, "FAIL"
        )
        self.assertEqual(
            self.roadmap("milestone", id="M2", by="next spring").status, "FAIL"
        )
        self.assertEqual(self.source_text(), before)


class V3PillarEditTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_SOURCE)

    def test_pillar_add_appends_and_refuses_dup(self):
        found = self.roadmap("pillar", id="P4", title="Someday")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("  P4: Someday", text)
        self.assertIn("# A v3 comment that must survive edits.", text)
        dup = self.roadmap("pillar", id="P4", title="Again")
        self.assertEqual(dup.status, "FAIL")
        self.assertEqual(self.source_text(), text)

    def test_milestone_action_refuses_in_pillar_mode(self):
        before = self.source_text()
        found = self.roadmap("milestone", id="M1", title="Nope")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("in pillars mode", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_add_assign_and_unassign_by_pillar(self):
        found = self.roadmap("add", id="new-piece", title="New piece", pillar="P2")
        self.assertEqual(found.status, "PASS")
        self.assertIn("    pillar: P2", self.source_text())
        moved = self.roadmap("set", id="new-piece", pillar="P3")
        self.assertEqual(moved.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("new-piece").pillar, "P3")
        back = self.roadmap("set", id="new-piece", pillar="")
        self.assertEqual(back.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("new-piece").pillar, "")
        self.assertIn("new-piece", [it.id for it in rm.pen_items()])

    def test_wrong_mode_group_flags_refuse(self):
        before = self.source_text()
        self.assertEqual(
            self.roadmap("add", id="x", title="X", milestone="M1").status, "FAIL"
        )
        self.assertEqual(
            self.roadmap("set", id="done-piece", milestone="M1").status, "FAIL"
        )
        self.assertEqual(self.source_text(), before)


class V3PenEditTests(TreeCase):
    """The holding-pen edit loop, in milestone mode (SOURCE)."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_add_to_holding_pen_assign_and_back(self):
        found = self.roadmap("add", id="pen-piece", title="Pen piece")
        self.assertEqual(found.status, "PASS")
        self.assertIn("holding pen", found.lines[0])
        text = self.source_text()
        self.assertIn("  - id: pen-piece\n    title: Pen piece\n    status: planned", text)
        rm = parse_roadmap(text)
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "")
        assigned = self.roadmap("set", id="pen-piece", milestone="M1")
        self.assertEqual(assigned.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "M1")
        back = self.roadmap("set", id="pen-piece", milestone="")
        self.assertEqual(back.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "")

    def test_add_and_set_group(self):
        found = self.roadmap(
            "add", id="grouped", title="Grouped", milestone="M1", group="rendering"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("    group: rendering", self.source_text())
        self.assertEqual(
            self.roadmap("set", id="grouped", group="").status, "PASS"
        )
        self.assertNotIn("group: rendering", self.source_text())
