from flowstorekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.flowcheck import (
    language_ref,
    parse_declaration,
    parse_experiment,
    read_flow,
)
from gameright.core.skills import SkillError, load_skills, parse_skill
from flowstorekit import AGENT_LANGUAGES, GATHER_AGENT, HARNESS_LANGUAGES, SHIPPED, SKILLS_DIR, STEP_LANGUAGES, VARIANT_LANGUAGES, read, write_tree


class BundledLanguageTests(unittest.TestCase):
    def test_the_store_carries_every_step_language(self):
        by_name = {skill.name: skill for skill in load_skills()}
        for name in STEP_LANGUAGES + VARIANT_LANGUAGES:
            self.assertIn(name, by_name, f"{name} must be a bundled skill")
            self.assertTrue(by_name[name].applies_when)
            self.assertTrue(by_name[name].summary)

    def test_agent_languages_declare_their_routes(self):
        # The routes discipline (#557): the line rides fifth,
        # after the four required header lines, where the
        # landed parser already tolerates it.
        for name in AGENT_LANGUAGES:
            lines = (SKILLS_DIR / f"{name}.md").read_text(
                encoding="utf-8"
            ).splitlines()
            self.assertEqual(lines[5], "Routes: local, cloud", name)

    def test_harness_languages_declare_no_routes(self):
        for name in HARNESS_LANGUAGES:
            text = (SKILLS_DIR / f"{name}.md").read_text(encoding="utf-8")
            self.assertNotIn("Routes:", text, name)


class ResolutionTests(unittest.TestCase):
    def check(self, declaration: str, experiment=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), declaration)
            return read(root, experiment)

    def test_the_shipped_pipeline_resolves_against_a_bare_tree(self):
        found, detail = self.check(SHIPPED)
        self.assertEqual(found.status, "PASS", found.lines)
        refs = [language_ref(step) for step in detail["steps"]]
        self.assertEqual(refs, [
            "flow-gather-assembly", "flow-understand",
            "flow-implement", "flow-prove",
        ])

    def test_a_declared_variant_resolves_the_suffixed_bundled_file(self):
        text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: terse\n",
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("flow-understand-terse" in line for line in found.lines),
            found.lines,
        )

    def test_the_gather_agent_variant_resolves(self):
        text = GATHER_AGENT.replace(
            "    language: flow-gather-agent\n",
            "    language: flow-gather-agent\n    variant: terse\n",
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("flow-gather-agent-terse" in line for line in found.lines),
            found.lines,
        )

    def test_the_shipped_variant_names_the_bundled_file(self):
        text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: shipped\n",
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_an_unknown_variant_refuses_naming_both_homes(self):
        text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: bogus\n",
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        joined = "\n".join(found.lines)
        self.assertIn("flow-understand-bogus", joined)
        self.assertIn("design/flow-understand-bogus.md", joined)
        self.assertIn("bundled skills store", joined)


class ExperimentParseTests(unittest.TestCase):
    def test_a_descriptor_parses(self):
        overrides, problems = parse_experiment(
            "variants:\n  understand: terse\n  gather: shipped\n"
        )
        self.assertEqual(problems, [])
        self.assertEqual(overrides, {"understand": "terse", "gather": "shipped"})

    def test_an_unknown_key_is_refused(self):
        _overrides, problems = parse_experiment(
            "variants:\n  understand: terse\nbogus: 1\n"
        )
        self.assertTrue(any("unknown key 'bogus'" in p for p in problems), problems)

    def test_no_variants_is_refused(self):
        _overrides, problems = parse_experiment("inputs: [task]\n")
        self.assertTrue(any("no variants" in p for p in problems), problems)

    def test_an_empty_variants_mapping_is_refused(self):
        _overrides, problems = parse_experiment("variants: {}\n")
        self.assertTrue(any("not a mapping" in p for p in problems), problems)

    def test_a_malformed_variant_name_is_refused(self):
        _overrides, problems = parse_experiment(
            "variants:\n  understand: Terse!\n"
        )
        self.assertTrue(any("plain variant name" in p for p in problems), problems)


class ExperimentReadTests(unittest.TestCase):
    def check(self, declaration: str, overrides):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), declaration)
            return read(root, ("experiment.yaml", overrides))

    def test_a_descriptor_selects_without_editing_the_declaration(self):
        found, detail = self.check(SHIPPED, {"understand": "terse"})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("flow-understand-terse" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(detail["experiment"], "the read names the selections")
        self.assertEqual(found.fields["variants"], 1)
        self.assertIn("experiment.yaml", found.fields["experiment"])

    def test_the_descriptor_wins_over_a_declared_variant(self):
        text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: shipped\n",
        )
        found, _detail = self.check(text, {"understand": "terse"})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("flow-understand-terse" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("named 'shipped'" in line for line in found.lines), found.lines
        )

    def test_an_unknown_step_is_refused(self):
        found, _detail = self.check(SHIPPED, {"review": "terse"})
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("'review'" in line and "does not declare" in line
                for line in found.lines),
            found.lines,
        )

    def test_a_step_without_language_is_refused(self):
        text = SHIPPED + (
            "  tidy:\n    kind: command\n    run: echo done\n"
        )
        found, _detail = self.check(text, {"tidy": "terse"})
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("carries no language" in line for line in found.lines),
            found.lines,
        )

    def test_a_descriptor_variant_that_resolves_nowhere_is_refused(self):
        found, _detail = self.check(SHIPPED, {"understand": "bogus"})
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("flow-understand-bogus" in line for line in found.lines),
            found.lines,
        )
