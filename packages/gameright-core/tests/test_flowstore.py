"""The flow language store (issue #552, S2): the shipped
steps' languages stand in the bundled skills store as skills
(the flat store form, flow-<step>), so the shipped pipeline's
declaration resolves against a bare tree; variant selection
works by both of the design's paths — the declaration's own
variant: and an experiment descriptor that selects variants
without editing the declaration — and language is wording
only: no text in a language file can move a step's contract
(kind, needs, produces), which lives in the declaration.

The store's format discipline is the guard: the step
languages parse through gameright.core.skills like every
bundled skill, inside the same budgets, and a breaching text
is refused by that same machinery. The agent steps' languages
carry the routes discipline (#557's addendum): a Routes line
naming local, cloud — the routes whose agents can work a
tree. The harness steps' languages are reference text for a
registered implementation and declare no Routes line (absent
= every route may read them).
"""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, flowcheck, skills as skills_mod
from gameright.core.contract import Reporter
from gameright.core.flowcheck import (
    language_ref,
    parse_declaration,
    parse_experiment,
    read_flow,
)
from gameright.core.registry import Context, Registry
from gameright.core.skills import SkillError, load_skills, parse_skill

NOW = datetime(2026, 12, 14, 9, 0, 0, tzinfo=timezone.utc)

SKILLS_DIR = (
    Path(__file__).resolve().parents[1]
    / "src" / "gameright" / "core" / "data" / "skills"
)

STEP_LANGUAGES = (
    "flow-gather-assembly",
    "flow-gather-agent",
    "flow-understand",
    "flow-implement",
    "flow-prove",
)
VARIANT_LANGUAGES = ("flow-gather-agent-terse", "flow-understand-terse")
AGENT_LANGUAGES = (
    "flow-gather-agent",
    "flow-gather-agent-terse",
    "flow-understand",
    "flow-understand-terse",
    "flow-implement",
)
HARNESS_LANGUAGES = ("flow-gather-assembly", "flow-prove")

# The shipped pipeline, declared against the bundled store:
# no tree-side language files stand anywhere in these tests'
# fixture trees unless a test writes one on purpose.
SHIPPED = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
"""

GATHER_AGENT = SHIPPED.replace(
    "  gather:\n    kind: harness\n    impl: assembly\n"
    "    language: flow-gather-assembly\n",
    "  gather:\n    kind: agent\n    language: flow-gather-agent\n"
    "    needs: [task]\n    produces: [packet]\n",
)


def write_tree(root: Path, declaration: str | None) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8")
    return root


def read(root: Path, experiment=None):
    return read_flow(root / "design" / "flow.yaml", root, NOW, experiment)


# The version each bundled step language stands at. A
# language's version is its text's only stated form in the
# flow corpus (the rows' arm_hash covers the descriptor —
# name and version — never the text), so a material text
# change bumps it here, deliberately: flow-gather-assembly
# stands at 2 since #723 reduced its v1 prose to the
# assembly implementation's contract statement, and
# flow-prove stands at 2 since #724 reduced it likewise.
# flow-understand and its terse variant stand at 3 since
# #1439 gave them the settings-governed web-search passage.
EXPECTED_VERSIONS = {
    "flow-gather-assembly": 3,
    "flow-gather-agent": 2,
    "flow-gather-agent-terse": 2,
    "flow-understand": 3,
    "flow-understand-terse": 3,
    "flow-implement": 2,
    "flow-prove": 3,
}


class BundledLanguageTests(unittest.TestCase):
    def test_the_store_carries_every_step_language(self):
        by_name = {skill.name: skill for skill in load_skills()}
        for name in STEP_LANGUAGES + VARIANT_LANGUAGES:
            self.assertIn(name, by_name, f"{name} must be a bundled skill")
            self.assertEqual(by_name[name].version, EXPECTED_VERSIONS[name])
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


class ExperimentHandlerTests(unittest.TestCase):
    def run_handler(self, handler, root: Path, experiment: str = ""):
        registry = Registry()
        definitions.register(registry)
        name = "steps" if handler is flowcheck.flow_steps else "check"
        out = Reporter(io.StringIO())
        args = SimpleNamespace(root=str(root), config="", experiment=experiment)
        ctx = Context(registry.get("flow", name), args, out, registry)
        status, fields = handler(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_reads_a_descriptor_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            descriptor = Path(tmp) / "arm.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8"
            )
            status, fields, out = self.run_handler(
                flowcheck.flow_check, root, experiment=str(descriptor)
            )
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["variants"], 1)
        self.assertIn("flow-understand-terse", out)

    def test_the_steps_view_names_the_selections(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            descriptor = Path(tmp) / "arm.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8"
            )
            status, _fields, out = self.run_handler(
                flowcheck.flow_steps, root, experiment=str(descriptor)
            )
        self.assertEqual(status, "INFO", out)
        self.assertIn("experiment:", out)
        self.assertIn("flow-understand-terse", out)

    def test_a_malformed_descriptor_refuses_before_the_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            descriptor = Path(tmp) / "arm.yaml"
            descriptor.write_text("bogus: 1\n", encoding="utf-8")
            status, fields, out = self.run_handler(
                flowcheck.flow_check, root, experiment=str(descriptor)
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "defective-experiment")
        self.assertIn("unknown key 'bogus'", out)

    def test_an_unreadable_descriptor_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            status, fields, _out = self.run_handler(
                flowcheck.flow_check, root,
                experiment=str(Path(tmp) / "missing.yaml"),
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "defective-experiment")


class WordingOnlyTests(unittest.TestCase):
    def contract_of(self, text: str):
        steps, problems, _seeds = parse_declaration(text)
        self.assertEqual(problems, [])
        return [
            (
                step["name"], step["kind"], step["impl"], step["owner"],
                step["needs"], step["produces"], step["enabled"],
            )
            for step in steps
        ]

    def test_a_variant_changes_wording_only(self):
        variant_text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: terse\n",
        )
        self.assertEqual(self.contract_of(SHIPPED), self.contract_of(variant_text))
        shipped_steps, _p, _s = parse_declaration(SHIPPED)
        variant_steps, _p, _s = parse_declaration(variant_text)
        self.assertNotEqual(
            language_ref(shipped_steps[1]), language_ref(variant_steps[1])
        )

    def test_the_plan_is_identical_but_for_the_language_ref(self):
        variant_text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: terse\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            _f, shipped = read(root)
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), variant_text)
            _f, varied = read(root)
        for left, right in zip(shipped["plan"], varied["plan"]):
            self.assertEqual(left["sources"], right["sources"])
            self.assertEqual(
                left["step"]["needs"], right["step"]["needs"]
            )
            self.assertEqual(
                left["step"]["produces"], right["step"]["produces"]
            )

    def test_contract_text_in_a_language_file_moves_nothing(self):
        # A tree-side language file whose body is full of
        # contract-shaped text: the declaration's contract
        # stands exactly as declared — the read never takes
        # needs/produces from a language file.
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            planted = root / "design" / "flow-understand.md"
            planted.write_text(
                "# Understand\n\nneeds: [verdicts]\nproduces: [packet]\n"
                "kind: command\n",
                encoding="utf-8",
            )
            found, detail = read(root)
        self.assertEqual(found.status, "PASS", found.lines)
        understand = next(
            step for step in detail["steps"] if step["name"] == "understand"
        )
        self.assertEqual(understand["kind"], "agent")
        self.assertEqual(understand["needs"], ("packet", "task"))
        self.assertEqual(understand["produces"], ("approach",))


class FormatDisciplineTests(unittest.TestCase):
    def test_a_breaching_step_language_is_refused_by_the_store(self):
        text = (SKILLS_DIR / "flow-understand.md").read_text(encoding="utf-8")
        with self.assertRaises(SkillError):
            parse_skill(text.replace("Summary:", "Sum:"), "flow-understand")
        with self.assertRaises(SkillError):
            parse_skill(text + ("\n" * 40), "flow-understand")
        with self.assertRaises(SkillError):
            parse_skill(text, "flow-other")

    def test_the_step_languages_print_whole_through_doc_skills(self):
        from gameright.core.registry import load_registry

        full = load_registry()
        command = full.get("doc", "skills")
        out = Reporter(io.StringIO())
        ctx = Context(
            command, SimpleNamespace(name="flow-understand"), out, full
        )
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["version"], 3)
        self.assertIn("Summary:", "\n".join(out.buffered))


if __name__ == "__main__":
    unittest.main()
