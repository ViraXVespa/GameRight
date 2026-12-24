"""Bundled agent skills (issue #543): the format pins
(every packaged skill parses, its header name equals its
filename, its size stands inside the budgets that keep it
loadable whole), the handler (list, print-one-whole,
unknown name refused in plain words), the packaging proof
(the skill files stand inside the built gameright-core
wheel), and the optional-positional joint the command
stands on (an optional positional parses bare; every
pre-existing positional stays required, in the CLI and in
the generated MCP schema alike).

The route dimension (issue #557, slice S4) pins beside
them: the Routes header line parsed and validated against
the closed vocabulary, the variant-file law (a variant
names its base skill and only its own route; the base
names every route the skill serves, variants included),
deterministic form resolution, and the handler's --route
filter and form-resolving print.
"""
import io
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import skills as skills_mod
from gameright.core.cli import build_parser
from gameright.core.contract import Reporter
from gameright.core.generate import _command_schema
from gameright.core.registry import Arg, Context, Registry, load_registry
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

CORE_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = CORE_ROOT / "src" / "gameright" / "core" / "data" / "skills"

GOOD = """# A title
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.

Body line.
"""


def _ctx(name=None, route=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(name=name, route=route), out, registry)
    return ctx, out


ROUTED = """# A title
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.
Routes: local, web

Body line.
"""

VARIANT = """# A title — the web form
Skill: demo
Version: 1
Applies when: a demo is needed
Summary: Demonstrate the shape, emitted.
Routes: web

Body line, emitted whole.
"""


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
        self.assertEqual(skill.version, 3)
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
        self.assertEqual(skill.version, 4)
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
        self.assertEqual(skill.version, 3)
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
        self.assertEqual(skill.version, 5)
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
        self.assertEqual(skill.version, 2)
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
class HandlerTests(unittest.TestCase):
    def test_list_names_every_skill_with_its_trigger(self):
        ctx, out = _ctx()
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        for skill in load_skills():
            self.assertIn(skill.name, body)
            self.assertIn(skill.applies_when, body)
        self.assertEqual(fields["skills"], len(load_skills()))

    def test_print_returns_the_skill_text_whole(self):
        ctx, out = _ctx("oversized-files")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["version"], 3)
        skill = next(s for s in load_skills() if s.name == "oversized-files")
        self.assertEqual("\n".join(out.buffered), "\n".join(skill.text.splitlines()))

    def test_an_unknown_name_is_refused_in_plain_words(self):
        ctx, out = _ctx("nope")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-skill")
        self.assertIn("oversized-files", "\n".join(out.buffered))
class SettingsRenderTests(unittest.TestCase):
    """Issue #1439: a governed skill prints in the one
    unconditional form the tree's recorded settings shape —
    the specimen reads the value back in both positions
    through the product, and a tree whose block cannot be
    read is refused rather than served a guessed form."""

    def _ctx_at(self, root, name="flow-understand", pack=None):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name=name, route=None, pack=pack, root=str(root))
        return Context(command, args, out, registry), out

    def _tree(self, value):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        if value is not None:
            from gameright.core import scenarioprofile

            block = scenarioprofile.render_block(
                "shared", "2026-12-19",
                scenarioprofile.Posture(
                    "github", False,
                    understand_web_search=value))
            (root / "SETUP_NOTES.md").write_text(
                "# Setup notes\n\n" + block + "\n",
                encoding="utf-8")
        return root

    def test_the_setting_on_serves_the_search_step(self):
        ctx, out = self._ctx_at(self._tree(True))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("run a web search for prior art", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search on (recorded); "
            "flow_gather on (default)")

    def test_the_setting_off_serves_no_search_step(self):
        ctx, out = self._ctx_at(self._tree(False))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertNotIn("prior art", body)
        self.assertNotIn("gameright-setting", body)
        # The tree declares no flow combination, so the
        # gather toggle stands at its default (on) and
        # the served text carries no gather-off step at
        # all (issue #1442); the questionnaire step
        # renumbers into the search step's place.
        self.assertNotIn("close the seed", body)
        self.assertIn(
            "4. An answered task needs no repeated opening "
            "questionnaire", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (recorded); "
            "flow_gather on (default)")

    def test_an_unrecorded_setting_serves_the_default(self):
        ctx, out = self._ctx_at(self._tree(None))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertNotIn("prior art", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather on (default)")

    def test_an_unreadable_block_refuses_the_serve(self):
        root = self._tree(True)
        notes = root / "SETUP_NOTES.md"
        notes.write_text(
            notes.read_text(encoding="utf-8").replace(
                "understand_web_search: true",
                "understand_web_search: sometimes"),
            encoding="utf-8")
        ctx, out = self._ctx_at(root)
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "settings-unreadable")

    def test_a_pack_print_renders_under_the_tree(self):
        ctx, out = self._ctx_at(
            self._tree(True), pack="full-flow")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("run a web search for prior art", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search on (recorded); "
            "flow_gather on (default)")


class ChangelogModeRenderTests(unittest.TestCase):
    """Issue #1441: the changelog-entry skill prints in
    the one unconditional form the tree's declared mode
    shapes — the naming rule, the derivation, and the
    landing behaviour of that mode only — read from the
    tree's own changelog/mode, so a mode change serves
    the new form with no edit to the skill's source."""

    def _ctx_at(self, root, pack=None):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name="write-changelog-entry", route=None,
            pack=pack, root=str(root))
        return Context(command, args, out, registry), out

    def _tree(self, declaration):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        if declaration is not None:
            folder = root / "changelog"
            folder.mkdir()
            (folder / "mode").write_text(
                declaration, encoding="utf-8")
        return root

    def test_a_pooled_tree_serves_the_pooled_form(self):
        ctx, out = self._ctx_at(self._tree("mode: pooled\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("Name the file for the pool", body)
        self.assertIn("One stray minor", body)
        self.assertNotIn("versionless working name", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"], "changelog_mode pooled (recorded)")

    def test_a_sequential_tree_serves_the_sequential_form(self):
        ctx, out = self._ctx_at(self._tree("mode: sequential\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("versionless working name", body)
        self.assertIn("the landing step runs on its branch", body)
        self.assertNotIn("Name the file for the pool", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode sequential (recorded)")

    def test_no_mode_file_serves_the_default_mode(self):
        ctx, out = self._ctx_at(self._tree(None))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("versionless working name", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode sequential (default)")

    def test_a_labelled_tree_serves_the_labelled_form(self):
        ctx, out = self._ctx_at(self._tree("mode: labelled\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("provisional", body)
        self.assertIn("chain walk", body)
        self.assertNotIn("Name the file for the pool", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode labelled (recorded)")

    def test_a_mode_change_serves_the_new_form(self):
        root = self._tree("mode: pooled\n")
        ctx, out = self._ctx_at(root)
        status, _fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "Name the file for the pool", "\n".join(out.buffered))
        (root / "changelog" / "mode").write_text(
            "mode: labelled\n", encoding="utf-8")
        ctx, out = self._ctx_at(root)
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("provisional", body)
        self.assertNotIn("Name the file for the pool", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode labelled (recorded)")

    def test_a_mode_that_cannot_be_read_refuses_the_serve(self):
        ctx, out = self._ctx_at(self._tree("mode: sideways\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "settings-unreadable")

    def test_a_pack_print_renders_under_the_tree(self):
        ctx, out = self._ctx_at(
            self._tree("mode: pooled\n"), pack="landing")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("Name the file for the pool", body)
        self.assertNotIn("versionless working name", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"], "changelog_mode pooled (recorded)")


FLOW_DECLARATION = """\
steps:
  gather:
    kind: harness
    impl: assembly
    enabled: {gather}
  understand:
    kind: agent
    language: flow-understand
    needs: [task]
    produces: [approach]
    enabled: {understand}
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    needs: [diff]
    produces: [verdicts]
"""


class FlowToggleRenderTests(unittest.TestCase):
    """Issue #1442: the flow step languages print in the
    one unconditional form the tree's flow declaration
    shapes — the understand language under the gather
    toggle, the implement language under the understand
    toggle — read from the tree's own design/flow.yaml,
    so a toggle change serves the new form with no edit
    to the skills' source."""

    def _ctx_at(self, root, name):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name=name, route=None, pack=None, root=str(root))
        return Context(command, args, out, registry), out

    def _tree(self, gather="true", understand="true"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        folder = root / "design"
        folder.mkdir()
        (folder / "flow.yaml").write_text(
            FLOW_DECLARATION.format(
                gather=gather, understand=understand),
            encoding="utf-8")
        return root

    def test_gather_off_serves_the_seed_closing_step(self):
        ctx, out = self._ctx_at(
            self._tree(gather="false"), "flow-understand")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("4. There is no packet: close the seed", body)
        self.assertNotIn("With gather off", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather off (recorded)")

    def test_gather_on_serves_no_seed_closing_step(self):
        ctx, out = self._ctx_at(self._tree(), "flow-understand")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertNotIn("close the seed", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather on (recorded)")

    def test_understand_off_serves_the_brief_form(self):
        ctx, out = self._ctx_at(
            self._tree(understand="false"), "flow-implement")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn(
            "the task and the packet are the whole brief", body)
        self.assertIn("the brief's declared scope", body)
        self.assertNotIn("the approach's declared scope", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"], "flow_understand off (recorded)")

    def test_a_toggle_change_serves_the_new_form(self):
        root = self._tree(gather="true")
        ctx, out = self._ctx_at(root, "flow-understand")
        status, _fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertNotIn(
            "close the seed", "\n".join(out.buffered))
        (root / "design" / "flow.yaml").write_text(
            FLOW_DECLARATION.format(gather="false", understand="true"),
            encoding="utf-8")
        ctx, out = self._ctx_at(root, "flow-understand")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "close the seed", "\n".join(out.buffered))
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather off (recorded)")


class FlowBindingRenderTests(unittest.TestCase):
    """Issue #1443: the prove step's language prints in
    the one unconditional form the tree's prove binding
    shapes — under prove-cases the selection text with
    no umbrella branch standing in it, under the
    interim prove-umbrella the composed verdict stated
    as the text's own form — read from the prove step's
    impl in the tree's own design/flow.yaml, so a
    binding change serves the new form with no edit to
    the skill's source."""

    def _ctx_at(self, root, name):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name=name, route=None, pack=None, root=str(root))
        return Context(command, args, out, registry), out

    def _declaration(self, impl):
        return FLOW_DECLARATION.format(
            gather="true", understand="true").replace(
            "impl: prove-cases", f"impl: {impl}")

    def _tree(self, impl="prove-cases"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        folder = root / "design"
        folder.mkdir()
        (folder / "flow.yaml").write_text(
            self._declaration(impl), encoding="utf-8")
        return root

    def test_cases_binding_serves_the_selection_form(self):
        ctx, out = self._ctx_at(self._tree(), "flow-prove")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("2. Selection is the command's", body)
        self.assertIn("baseline capture over every live case", body)
        self.assertIn("3. Read the verdicts artefact whole", body)
        self.assertNotIn("prove umbrella", body)
        self.assertNotIn("landing check", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "flow_prove_binding prove_cases (recorded)")

    def test_umbrella_binding_serves_the_composed_verdict_form(self):
        ctx, out = self._ctx_at(
            self._tree("prove-umbrella"), "flow-prove")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn(
            "2. The command runs the prove umbrella "
            "over the working tree", body)
        self.assertIn(
            "composes its verdict with the landing check", body)
        self.assertIn("3. Read the verdicts artefact whole", body)
        self.assertNotIn("Selection is the command's", body)
        self.assertNotIn("baseline capture", body)
        self.assertNotIn(
            "Under the interim prove-umbrella binding", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "flow_prove_binding prove_umbrella (recorded)")

    def test_a_binding_change_serves_the_new_form(self):
        root = self._tree()
        ctx, out = self._ctx_at(root, "flow-prove")
        status, _fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "Selection is the command's", "\n".join(out.buffered))
        (root / "design" / "flow.yaml").write_text(
            self._declaration("prove-umbrella"), encoding="utf-8")
        ctx, out = self._ctx_at(root, "flow-prove")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("runs the prove umbrella", body)
        self.assertNotIn("Selection is the command's", body)
        self.assertEqual(
            fields["settings"],
            "flow_prove_binding prove_umbrella (recorded)")


class OptionalPositionalTests(unittest.TestCase):
    def test_the_skills_positional_parses_bare_and_named(self):
        parser = build_parser(load_registry())
        args = parser.parse_args(["doc", "skills"])
        self.assertIsNone(args.name)
        args = parser.parse_args(["doc", "skills", "oversized-files"])
        self.assertEqual(args.name, "oversized-files")

    def test_a_required_positional_still_refuses_omission(self):
        parser = build_parser(load_registry())
        with self.assertRaises(SystemExit) as caught:
            parser.parse_args(["doc", "changelog"])
        self.assertEqual(caught.exception.code, 2)

    def test_the_mcp_schema_marks_only_the_optional_positional_optional(self):
        registry = load_registry()
        skills_schema = _command_schema(registry.get("doc", "skills"))
        self.assertNotIn("name", skills_schema.get("required", []))
        changelog_schema = _command_schema(registry.get("doc", "changelog"))
        self.assertIn("action", changelog_schema.get("required", []))

    def test_optional_is_refused_off_a_single_positional(self):
        with self.assertRaises(ValueError):
            Arg("x", kind="option", optional=True)
        with self.assertRaises(ValueError):
            Arg("x", kind="positional", many=True, optional=True)
class PackagingTests(unittest.TestCase):
    def test_the_skills_stand_inside_the_built_core_wheel(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "wheel",
                    str(CORE_ROOT),
                    "--no-deps",
                    "-w",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            wheels = list(out_dir.glob("gameright_core-*.whl"))
            self.assertEqual(len(wheels), 1)
            with zipfile.ZipFile(wheels[0]) as zf:
                names = zf.namelist()
            for skill in load_skills():
                entry = f"gameright/core/data/skills/{skill.name}.md"
                self.assertIn(entry, names)
            for name, route in load_variants():
                entry = f"gameright/core/data/skills/{name}.{route}.md"
                self.assertIn(entry, names)


if __name__ == "__main__":
    unittest.main()
