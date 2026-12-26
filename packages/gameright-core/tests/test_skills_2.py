from skillskit import *  # noqa: F401,F403
import unittest
from gameright.core import skills as skills_mod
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
from skillskit import SKILLS_DIR


class BundledSkillsTests(unittest.TestCase):
    def test_every_bundled_skill_parses_and_names_itself(self):
        found = load_skills()
        self.assertTrue(found, "at least the first skill must be bundled")
        for skill in found:
            path = SKILLS_DIR / f"{skill.name}.md"
            self.assertTrue(path.is_file(), f"{skill.name} must live at {path}")
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                skill.text,
                "the loaded text is the file's text, whole",
            )

    def test_the_first_skill_is_oversized_files(self):
        names = [skill.name for skill in load_skills()]
        self.assertIn("oversized-files", names)

    def test_oversized_files_is_v3_and_claims_all_three_routes(self):
        skill = next(s for s in load_skills() if s.name == "oversized-files")
        self.assertEqual(skill.version, 5)
        self.assertEqual(skill.routes, ROUTES)

    def test_flow_prove_is_the_reduced_contract(self):
        # Issue #724: the prove step's operations are the
        # command's, and the bundled language stands
        # reduced to that contract — it names the command
        # that runs the step and the one judgement in its
        # loop, and carries no procedure of its own.
        # Issue #1443: version 4 serves the text in the
        # declaration's prove binding's form — the
        # binding's passage stands in the stored text
        # under the flow_prove_binding setting's markers,
        # and every serve renders one binding's form.
        skill = next(s for s in load_skills() if s.name == "flow-prove")
        self.assertEqual(skill.version, 5)
        self.assertIn("gameright flow prove", skill.text)
        self.assertIn("corrective edit", skill.text)

    def test_re_save_baseline_is_the_reduced_contract(self):
        # Issue #725: the re-save's operations are the
        # command's, and the bundled language stands
        # reduced to that contract — it names the command
        # that classifies and banks, and the one input the
        # sizes cannot give (a deliberate raise's
        # authorization), and carries no procedure of its own.
        skill = next(s for s in load_skills() if s.name == "re-save-baseline")
        self.assertEqual(skill.version, 4)
        self.assertIn("gameright prove baselines", skill.text)
        self.assertIn("--allow-raise", skill.text)

    def test_run_landing_check_is_the_reduced_contract(self):
        # Issue #727: the landing gate's operations are the
        # command's, and the bundled skill stands reduced
        # to that contract — it names the command that runs
        # the gate and the one input the command cannot
        # derive (the requester profile the work runs
        # under), and carries no procedure of its own.
        # Issue #819: version 3 adds the caller's order in
        # a landing finish — the gate runs before the
        # finish's remedies and again after them, because a
        # clear run prints no fix text, so a finish whose
        # only run follows its remedies never surfaces the
        # declaration's text its report must carry.
        # Issue #1266: version 5 names the job the map now
        # carries for the gate — status.landing-check —
        # where the address line stood at the door alone.
        skill = next(
            s for s in load_skills() if s.name == "run-landing-check"
        )
        self.assertEqual(skill.version, 6)
        self.assertIn("status.landing-check", skill.text)
        self.assertIn("gameright status landing-check", skill.text)
        self.assertIn("requester", skill.text)
        self.assertIn("the gate runs twice", skill.text)
        self.assertIn("a clear run prints no fix text", skill.text)

    def test_review_the_diff_carries_the_review_seat(self):
        # Issue #750: the review seat's judgement stands as
        # a bundled skill — the done line read first as the
        # standard, strays named for judgement, one light
        # round, and the verdict in its grammar (APPROVE,
        # an edit, or a returned patch), from a seat that
        # is never the builder's.
        skill = next(s for s in load_skills() if s.name == "review-the-diff")
        self.assertEqual(skill.version, 3)
        self.assertIn("done line", skill.text)
        self.assertIn("APPROVE", skill.text)
        self.assertIn("never the builder", skill.text)

    def test_run_a_census_carries_the_census_discipline(self):
        # Issue #753: the census act stands as a bundled
        # skill — the class defined from its record, every
        # member read whole and stated against the
        # operation it governs, findings verified against
        # the live source before they file, absences proved
        # rather than inferred, one filing per finding.
        skill = next(s for s in load_skills() if s.name == "run-a-census")
        self.assertEqual(skill.version, 2)
        self.assertIn("live source", skill.text)
        self.assertIn("never a bucket-sort", skill.text)
        self.assertIn("one item per verified finding", skill.text)
    def test_design_measurement_batch_carries_the_batch_design(self):
        # Issue #752: the measurement batch's design stands
        # as a bundled skill — the fixture rehearsed before
        # any run counts, ground truth planted and graded
        # from disk, sub-items carrying their exact answers,
        # the control arm kept honest, the drain on the
        # fixed probe set, misses named on their rows, and
        # no re-run taken to improve a figure.
        skill = next(
            s for s in load_skills() if s.name == "design-measurement-batch"
        )
        self.assertEqual(skill.version, 2)
        self.assertIn("ground truth", skill.text)
        self.assertIn("grade from disk", skill.text)
        self.assertIn("not a control", skill.text)
        self.assertIn("fixed probe set", skill.text)

    def test_the_store_loads_with_its_variant_laws_holding(self):
        skills, variants = load_store()
        self.assertIn(("oversized-files", "web"), variants)
        self.assertEqual(
            variants[("oversized-files", "web")].name, "oversized-files"
        )
        for skill in skills:
            self.assertNotIn(".", skill.name)

    def test_a_skill_prints_whole_inside_the_contract_budget(self):
        # The line budget is the point: doc skills <name> must never
        # truncate a skill to the detail file. What prints is the
        # render: an ungoverned skill's stored text is its print,
        # and a governed skill (issues #1439, #1441) prints one
        # unconditional form per shaping of its settings — every
        # such form stands inside the budgets.
        import itertools

        from gameright.core import skillsettings

        for skill in load_skills():
            blocks = (
                skillsettings.setting_blocks(skill.text, skill.name)
                if "gameright-setting:" in skill.text
                else []
            )
            if not blocks:
                prints = [skill.text]
            else:
                names, domains = [], []
                for block in blocks:
                    if block.name in names:
                        continue
                    names.append(block.name)
                    if block.name in skillsettings.VALUED_SETTINGS:
                        domains.append(
                            skillsettings.VALUED_SETTINGS[
                                block.name].values)
                    else:
                        domains.append((False, True))
                prints = [
                    skillsettings.render_text(
                        skill.text, dict(zip(names, combo)))[0]
                    for combo in itertools.product(*domains)
                ]
            for printed in prints:
                self.assertLessEqual(
                    len(printed.splitlines()),
                    skills_mod.MAX_SKILL_LINES,
                )
                self.assertLessEqual(
                    len(printed.encode("utf-8")),
                    skills_mod.MAX_SKILL_BYTES,
                )
