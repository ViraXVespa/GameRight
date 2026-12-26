from flowcheckkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.flowcheck import parse_declaration, read_flow
from flowcheckkit import LANGUAGES, SHIPPED, problems_of, read, write_tree


class ParseShapeTests(unittest.TestCase):
    def test_shipped_pipeline_parses_with_impl_defaults(self):
        steps, problems, seeds = parse_declaration(SHIPPED)
        self.assertEqual(problems, [])
        self.assertEqual(seeds, ("task", "record"))
        by_name = {step["name"]: step for step in steps}
        # gather declares no produces: the assembly default fills it.
        self.assertEqual(by_name["gather"]["produces"], ("packet",))
        # prove declares neither half: the prove-cases default fills both.
        self.assertEqual(by_name["prove"]["needs"], ("diff",))
        self.assertEqual(by_name["prove"]["produces"], ("verdicts",))
        self.assertTrue(all(step["owner"] == "harness" for step in steps))

    def test_unreadable_subset_line_is_named(self):
        problems = problems_of("steps:\n  gather: [unclosed\n")
        self.assertTrue(any("not readable" in p for p in problems), problems)

    def test_unknown_top_level_key(self):
        problems = problems_of("steps:\n  a:\n    kind: command\n    run: x\nbogus: 1\n")
        self.assertTrue(any("unknown key 'bogus'" in p for p in problems), problems)

    def test_no_steps_mapping(self):
        problems = problems_of("inputs: [task]\n")
        self.assertTrue(any("declares no steps" in p for p in problems), problems)

    def test_empty_steps_mapping(self):
        problems = problems_of("steps: {}\n")
        self.assertTrue(any("empty" in p for p in problems), problems)

    def test_duplicate_step_name(self):
        text = (
            "steps:\n"
            "  gather:\n    kind: harness\n    impl: assembly\n"
            "  gather:\n    kind: harness\n    impl: assembly\n"
        )
        problems = problems_of(text)
        self.assertTrue(any("more than once" in p for p in problems), problems)

    def test_step_not_a_mapping(self):
        problems = problems_of("steps:\n  gather: assembly\n")
        self.assertTrue(any("not a mapping" in p for p in problems), problems)

    def test_unknown_step_key(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    bogus: 1\n"
        )
        self.assertTrue(any("'bogus'" in p and "not a flow setting" in p for p in problems), problems)

    def test_missing_kind(self):
        problems = problems_of("steps:\n  a:\n    run: x\n")
        self.assertTrue(any("names no kind" in p for p in problems), problems)

    def test_unknown_kind(self):
        problems = problems_of("steps:\n  a:\n    kind: wizard\n")
        self.assertTrue(any("not a step kind" in p for p in problems), problems)

    def test_harness_without_impl(self):
        problems = problems_of("steps:\n  a:\n    kind: harness\n")
        self.assertTrue(any("names no impl" in p for p in problems), problems)

    def test_harness_with_unregistered_impl(self):
        problems = problems_of("steps:\n  a:\n    kind: harness\n    impl: magic\n")
        self.assertTrue(any("not a registered implementation" in p for p in problems), problems)

    def test_agent_without_language(self):
        problems = problems_of("steps:\n  a:\n    kind: agent\n")
        self.assertTrue(any("names no language" in p for p in problems), problems)

    def test_command_without_run(self):
        problems = problems_of("steps:\n  a:\n    kind: command\n")
        self.assertTrue(any("no run: line" in p for p in problems), problems)

    def test_impl_on_agent_step(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: agent\n    language: flow/a\n    impl: assembly\n"
        )
        self.assertTrue(any("carries no impl" in p for p in problems), problems)

    def test_run_on_agent_step(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: agent\n    language: flow/a\n    run: x\n"
        )
        self.assertTrue(any("run: belongs to command steps" in p for p in problems), problems)

    def test_language_on_command_step(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    language: flow/a\n"
        )
        self.assertTrue(any("language belongs to" in p for p in problems), problems)

    def test_bad_enabled(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    enabled: maybe\n"
        )
        self.assertTrue(any("write true or false" in p for p in problems), problems)

    def test_variant_without_language(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: harness\n    impl: assembly\n    variant: terse\n"
        )
        self.assertTrue(any("but no language" in p for p in problems), problems)

    def test_bad_variant_shape(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: agent\n    language: flow/a\n    variant: Terse!\n"
        )
        self.assertTrue(any("plain variant name" in p for p in problems), problems)

    def test_unknown_artefact(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    needs: [wisdom]\n"
        )
        self.assertTrue(any("'wisdom'" in p for p in problems), problems)

    def test_artefact_named_twice(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    needs: [task, task]\n"
        )
        self.assertTrue(any("twice" in p for p in problems), problems)

    def test_needs_not_a_list(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    needs: task\n"
        )
        self.assertTrue(any("write a list" in p for p in problems), problems)

    def test_bad_inputs(self):
        problems = problems_of(
            "inputs: [wisdom]\nsteps:\n  a:\n    kind: command\n    run: x\n"
        )
        self.assertTrue(any("inputs names artefact 'wisdom'" in p for p in problems), problems)


class OwnershipTests(unittest.TestCase):
    def test_project_step_by_name(self):
        steps, problems, _seeds = parse_declaration(
            "steps:\n  triage:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [task]\n    produces: [record]\n"
        )
        self.assertEqual(problems, [])
        self.assertEqual(steps[0]["owner"], "project")

    def test_explicit_owner_wins_over_the_name(self):
        steps, problems, _seeds = parse_declaration(
            "steps:\n  prove:\n    kind: command\n    owner: project\n"
            "    run: ./tools/pr-policy.sh\n    needs: [diff]\n"
        )
        self.assertEqual(problems, [])
        self.assertEqual(steps[0]["owner"], "project")

    def test_bad_owner(self):
        problems = problems_of(
            "steps:\n  a:\n    kind: command\n    run: x\n    owner: vendor\n"
        )
        self.assertTrue(any("not an owner" in p for p in problems), problems)


class LanguageResolutionTests(unittest.TestCase):
    def check(self, declaration: str, languages=LANGUAGES):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), declaration, languages)
            return read(root)

    def test_unresolvable_language_refuses_naming_both_homes(self):
        found, _detail = self.check(SHIPPED, languages=())
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("resolves in neither home" in line for line in found.lines),
            found.lines,
        )

    def test_variant_resolves_the_suffixed_file(self):
        text = SHIPPED.replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    variant: terse\n",
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("flow/understand-terse" in line for line in found.lines), found.lines
        )

    def test_shipped_variant_resolves_the_unsuffixed_file(self):
        text = SHIPPED.replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    variant: shipped\n",
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
