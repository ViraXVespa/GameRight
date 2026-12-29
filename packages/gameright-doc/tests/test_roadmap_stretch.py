from roadmapkit import *  # noqa: F401,F403
import json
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
from roadmapkit import README, TreeCase


# ---------------------------------------------------------------------------
# v3 (#134): stretch work — excluded from every count while the
# plan is unfinished, counted once the plan completes.
# ---------------------------------------------------------------------------


STRETCH_SOURCE = """\
milestones:
  M1: Core
  M2:
    title: Bonus round
    stretch: true

items:
  - id: core-piece
    title: Core piece
    milestone: M1
    status: in-progress
  - id: core-open
    title: Core open
    milestone: M1
  - id: bonus-piece
    title: Bonus piece
    milestone: M2
  - id: bonus-done
    title: Bonus done
    milestone: M2
    status: done
  - id: loose-stretch
    title: Loose stretch
    milestone: M1
    stretch: true
"""


class StretchTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", STRETCH_SOURCE)
        self.write("README.md", README)

    def test_stretch_excluded_from_every_surface_while_plan_open(self):
        rm = parse_roadmap(STRETCH_SOURCE)
        self.assertEqual(
            [it.id for it in rm.plan_items()], ["core-piece", "core-open"]
        )
        self.assertEqual(len(rm.stretch_items()), 3)
        self.assertFalse(rm.stretch_phase())
        # Progress line + badge: plan counts only, stretch named apart.
        self.assertIn(
            "**0 of 2 pieces done (0%), and 3 stretch items beyond the plan.**",
            roadmap_mod._progress_line(rm),
        )
        badge = json.loads(badge_text(rm))
        self.assertEqual(badge["message"], "0 of 2 done · 0%")
        # README block: the stretch group reads Stretch at 0 of 0.
        block = readme_block(rm)
        self.assertIn("M1 — Core: 0 of 2 done (In Progress)", block)
        self.assertIn("M2 — Bonus round: 0 of 0 done (Stretch)", block)
        # ROADMAP.md: stretch items are in their own section, never
        # in what-remains or the completed count.
        doc = roadmap_doc(rm)
        self.assertIn("## What remains (2)", doc)
        self.assertIn("## Stretch (3)", doc)
        self.assertIn("## Completed (0)", doc)
        stretch_section = doc.split("## Stretch", 1)[1].split("## ", 1)[0]
        self.assertIn("**Bonus piece**", stretch_section)
        self.assertIn("**Loose stretch**", stretch_section)
        self.assertIn("**Bonus done**", stretch_section)
        remains = doc.split("## What remains", 1)[1].split("## Stretch", 1)[0]
        self.assertNotIn("Bonus piece", remains)
        # list: header counts the plan, stretch named in the header
        # and listed in its own section in the whole read.
        listed = self.roadmap("list", all=True)
        self.assertIn("2 items, 0 done, 3 stretch beyond the plan",
                      listed.lines[0])
        self.assertIn("Stretch — beyond the plan", listed.lines)

    def test_stretch_phase_flip_counts_stretch_everywhere(self):
        self.roadmap("set", id="core-piece", status="done")
        self.roadmap("set", id="core-open", status="done")
        rm = parse_roadmap(self.source_text())
        self.assertTrue(rm.stretch_phase())
        self.assertEqual(len(rm.counted_items()), 5)
        line = roadmap_mod._progress_line(rm)
        self.assertIn("**3 of 5 pieces done (60%)", line)
        self.assertIn("stretch phase", line)
        badge = json.loads(badge_text(rm))
        self.assertEqual(badge["message"], "3 of 5 done · 60%")
        doc = roadmap_doc(rm)
        self.assertNotIn("## Stretch (", doc)
        self.assertIn("## What remains (2)", doc)
        self.assertIn("## Completed (3)", doc)
        block = readme_block(rm)
        self.assertIn("M2 — Bonus round: 1 of 2 done (In Progress)", block)

    def test_item_and_group_stretch_flags_via_commands(self):
        # An item-level flag removes the item from the plan.
        found = self.roadmap("set", id="core-open", stretch="true")
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual([it.id for it in rm.plan_items()], ["core-piece"])
        self.assertIn("    stretch: true", self.source_text())
        found = self.roadmap("set", id="core-open", stretch="false")
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(len(rm.plan_items()), 2)
        # Clearing the group's flag brings its items into the plan.
        found = self.roadmap("milestone", id="M2", stretch="false")
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(len(rm.plan_items()), 4)
        self.assertEqual(len(rm.stretch_items()), 1)  # loose-stretch only

    def test_bad_stretch_value_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    stretch: maybe\n"
        )
        self.assertTrue(
            any("`stretch:` is 'maybe'" in p for p in roadmap_problems(rm))
        )
