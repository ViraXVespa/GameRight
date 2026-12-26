from __future__ import annotations
from domainshadowkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
    domainwrite,
)


class DomainShadowShapeTests(unittest.TestCase):
    """The machinery's form, no server: the standing
    experiment is the standing draw, the grading
    classes are the design record's five, and the
    module's imports carry no journal and no GitHub
    reader — the computation reads the domain tables
    alone."""

    def test_standing_experiment_is_the_standing_draw(self):
        self.assertEqual(
            domainshadow.EXPERIMENT_STANDING_DRAW, "standing-draw")
        self.assertEqual(
            domainconsume.RefillConsumer.SHADOW_EXPERIMENT,
            domainshadow.EXPERIMENT_STANDING_DRAW)

    def test_grade_classes_are_the_designs_five(self):
        self.assertEqual(
            set(domainshadow.GRADES),
            {"agreement", "chose-differently", "shadow-unfilled",
             "actual-over-leg", "stale-face"})

    def test_imports_carry_no_journal_and_no_reader(self):
        source = Path(domainshadow.__file__).read_text(encoding="utf-8")
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "domainwrite", "domainread"):
            self.assertNotIn(absent, whole)

    def test_shadow_table_stands_twinned_with_its_pairs(self):
        spec = next(
            spec for spec in domainschema.TABLES
            if spec["name"] == "assignment_shadow")
        self.assertTrue(spec["twin"])
        constraints = " ".join(spec["constraints"])
        self.assertIn("num_nonnulls(pick, leg) = 1", constraints)
        self.assertIn("(grade IS NULL) = (graded_at IS NULL)",
                      constraints)
