"""Tests for the generalized GDScript articles (issue #1361):
the four article groups and the boundary stand in the carried
document, and no consumer-specific matter stands in it."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.godot import articles


class ArticlesTests(unittest.TestCase):
    def test_the_four_groups_and_the_boundary_stand(self):
        text = articles.gdscript_law()
        for head in ("## Indent", "## Types", "## Warnings",
                     "## Placement", "## What stands apart"):
            self.assertIn(head, text)
        self.assertIn("never graded against them", text)

    def test_no_consumer_specific_matter_stands(self):
        text = articles.gdscript_law()
        # The demo's own calls stay consumer: its project.godot
        # warning value and rationale, its hostify
        # instantiations, its own placement record's paths.
        self.assertNotIn("unused_private_class_variable", text)
        self.assertNotIn("gdscript/warnings", text)
        self.assertNotIn("refactor.md", text)
        self.assertNotIn("tools/lib", text)

    def test_body_starts_at_the_first_section(self):
        body = articles.gdscript_law_body()
        self.assertTrue(body.startswith("## Indent"))
        self.assertIn("## What stands apart", body)


if __name__ == "__main__":
    unittest.main()
