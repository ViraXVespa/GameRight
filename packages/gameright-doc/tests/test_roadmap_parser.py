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
from roadmapkit import RefusedCase, SOURCE, TreeCase, item


class ParserTests(RefusedCase, unittest.TestCase):
    def test_full_sample(self):
        rm = parse_roadmap(SOURCE)
        self.assertEqual([m.id for m in rm.milestones], ["M1", "M2"])
        self.assertEqual(rm.milestones[0].title, "Core: the foundation")
        self.assertEqual(rm.milestones[1].title, "Toolsets")
        self.assertEqual([it.id for it in rm.items], ["first-piece", "second-piece"])
        first, second = rm.items
        self.assertEqual(first.status, "done")
        self.assertEqual(first.want, "A long want that folds across two lines.")
        self.assertEqual(second.title, "Second piece")
        self.assertEqual(second.status, "planned")  # absent means planned
        self.assertEqual(second.needs, "gpu")

    def test_empty_sections(self):
        rm = parse_roadmap("milestones:\n\nitems:\n")
        self.assertEqual(rm.milestones, [])
        self.assertEqual(rm.items, [])

    def test_refuses_tabs(self):
        self.assertRefused("milestones:\n\tM1: X\n", "line 2")

    def test_refuses_literal_block(self):
        self.assertRefused(
            "items:\n  - id: a\n    title: A\n    milestone: M1\n    want: |\n      x\n",
            "literal blocks",
        )

    def test_refuses_unknown_top_level_key(self):
        self.assertRefused("bogus:\n", "line 1")

    def test_refuses_unknown_item_field(self):
        self.assertRefused(
            "items:\n  - id: a\n    bogus: x\n", "one of"
        )

    def test_refuses_bad_indent(self):
        self.assertRefused("milestones:\n   M1: X\n", "line 2")

    def test_refuses_inline_section_value(self):
        self.assertRefused("milestones: {M1: X}\n", "inline value")

    def test_refuses_milestone_list(self):
        self.assertRefused("milestones:\n  - M1\n", "not a list")

    def test_refuses_repeated_field(self):
        self.assertRefused(
            "items:\n  - id: a\n    id: b\n", "repeats"
        )

    def test_refuses_content_before_section(self):
        self.assertRefused("  M1: X\n", "line 1")


class StateTests(unittest.TestCase):
    def test_derived_states(self):
        # planned = no items yet; audited = items exist, none started
        # (the v2 step between planned and in-progress, #118).
        self.assertEqual(milestone_state([]), "planned")
        self.assertEqual(milestone_state([item("planned")]), "audited")
        self.assertEqual(milestone_state([item(None)]), "audited")
        self.assertEqual(milestone_state([item("in-progress")]), "in-progress")
        self.assertEqual(
            milestone_state([item("done"), item("planned")]), "in-progress"
        )
        self.assertEqual(milestone_state([item("done"), item("done")]), "done")
        # pending-verification is built but unconfirmed: never done.
        self.assertEqual(
            milestone_state([item("done"), item("pending-verification")]),
            "in-progress",
        )
        self.assertEqual(
            milestone_state([item("pending-verification")]), "in-progress"
        )


class MissingAndInitTests(TreeCase):
    def test_missing_roadmap_is_info(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "INFO")
        self.assertIn("roadmap init", found.lines[1])

    def test_init_writes_scaffold_then_refuses(self):
        found = self.roadmap("init")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("milestones:", text)
        self.assertIn("DERIVED", text)
        again = self.roadmap("init")
        self.assertEqual(again.status, "FAIL")
        self.assertEqual(self.source_text(), text)
