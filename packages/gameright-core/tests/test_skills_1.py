from skillskit import *  # noqa: F401,F403
import unittest
from gameright.core.skills import (
    ROUTES,
    Skill,
    SkillError,
    check_variants,
    load_skills,
    load_store,
    load_variants,
    parse_skill,
    resolve_form,
)
from skillskit import GOOD


class ParseTests(unittest.TestCase):
    def test_a_well_formed_skill_parses(self):
        skill = parse_skill(GOOD, "demo")
        self.assertEqual(skill.name, "demo")
        self.assertEqual(skill.version, 2)
        self.assertEqual(skill.applies_when, "a demo is needed")
        self.assertEqual(skill.text, GOOD)

    def test_a_name_that_disagrees_with_the_filename_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(GOOD, "other")

    def test_a_missing_header_line_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(GOOD.replace("Summary: Demonstrate the shape.\n", ""), "demo")

    def test_a_non_integer_version_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(GOOD.replace("Version: 2", "Version: two"), "demo")

    def test_an_over_budget_skill_is_refused(self):
        big = GOOD + ("padding to push the file over its byte budget. " * 200)
        with self.assertRaises(SkillError):
            parse_skill(big, "demo")
        many_lines = GOOD + ("\n" * 40)
        with self.assertRaises(SkillError):
            parse_skill(many_lines, "demo")

    def test_a_governed_text_is_not_judged_on_its_stored_size(self):
        # Issue #1441: a governed text's stored form
        # carries every form its settings can shape and
        # is never served whole — parse does not refuse
        # it for its stored size; the budgets judge its
        # renders at the store's load (the render-side
        # judgment is pinned in test_skillsettings).
        passage = "padding " * 400
        governed = GOOD.replace("Body line.", "\n".join(
            line for mode in ("pooled", "sequential", "labelled")
            for line in (
                f"<!-- gameright-setting:changelog_mode:{mode}:start -->",
                passage,
                f"<!-- gameright-setting:changelog_mode:{mode}:end -->")))
        self.assertGreater(len(governed.encode("utf-8")), 4000)
        skill = parse_skill(governed, "demo")
        self.assertEqual(skill.name, "demo")
