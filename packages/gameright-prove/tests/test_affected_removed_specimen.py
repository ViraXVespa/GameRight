"""The PR #2119 specimen, replayed (issue #2123).

The removal of the committed renders deleted six surfaces
— generated/catalog.md, generated/jobs.md,
generated/mcp_tools.json, design/code-map.md, ROADMAP.md,
roadmap-badge.json — and the standing selection derived
nothing from the set: every path stood in the no-tests
class, and the suites that read the catalogue at test
time (the showcase build's load_inputs, and the
signaling-demo supply through the same page build) were
found by the board one family per cycle. Replayed against
the cured selection on this tree, the set selects the
showcase and demo-supply tests locally, each with its
chain, and the classify verdict runs the tests.

The specimen stands while its anchors stand: the showcase
family in the root suite, and the catalogue uncommitted
(the publish form — a tree that re-commits it has no
removal to replay, and the test passes over).
"""
from __future__ import annotations

import unittest
from pathlib import Path

from gameright.prove.affected import load_declaration, select_affected
from gameright.prove.ciclassify import classify

ROOT = Path(__file__).resolve().parents[3]

SPECIMEN = [
    "generated/catalog.md",
    "generated/jobs.md",
    "generated/mcp_tools.json",
    "design/code-map.md",
    "ROADMAP.md",
    "roadmap-badge.json",
]

SPECIMEN_STANDS = (ROOT / "tests" / "test_showcase_cards.py").is_file() and not (
    ROOT / "generated" / "catalog.md"
).exists()


@unittest.skipUnless(SPECIMEN_STANDS, "the #2119 specimen's anchors do not stand")
class RemovedSpecimenTests(unittest.TestCase):
    def test_the_specimen_set_selects_the_reading_suites(self):
        decl, problem = load_declaration(ROOT)
        self.assertEqual(problem, "")
        sel = select_affected(ROOT, decl, SPECIMEN)
        self.assertFalse(sel.full_suite)
        for test in (
            "tests/test_showcase_cards.py",
            "tests/test_showcase_freshness.py",
            "tests/test_signaling_demo_supply.py",
        ):
            self.assertIn(test, sel.selected)
            self.assertIn("removed;", sel.selected[test])

    def test_the_specimen_set_runs_the_tests_under_classify(self):
        result = classify(
            ROOT, event="pull_request", base_ref="main", changed=SPECIMEN
        )
        self.assertTrue(result.tests)


if __name__ == "__main__":
    unittest.main()
