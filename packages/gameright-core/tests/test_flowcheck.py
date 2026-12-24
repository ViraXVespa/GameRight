"""The flow declaration and its coherence read (issue #552, S1):
the grammar (every shape problem refused in plain words — an
unreadable subset line, an unknown top-level key, a duplicate
step, an unknown kind or artefact, a harness step with no impl
or an unregistered one, an agent step with no language, a
command step with no run, per-kind key misuse, a bad enabled or
variant), ownership (the shipped four are the harness's by
name, every other name is the project's, an explicit owner
wins, a bad owner refuses), language resolution (the tree's
design home, variant files, an unresolvable reference refused
naming both homes), and coherence (the shipped GUIP pipeline
passes; the design's named legal toggles pass with their
absences recorded — G off, U off, I off, P off, the I-only
control; the design's incoherent case refuses — a custom step
needing approach with understand off and no seeded approach;
a need with no producer, a need produced only later, a
duplicate producer), plus the handlers (no declaration is
unverified, never a pass; --config names the declaration
directly; the steps view renders) and the MCP posture
(classified read).

Fixture trees are temporary directories carrying a written
declaration and its language files; no test touches a live
declaration.
"""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, flowcheck, mcp
from gameright.core.contract import Reporter
from gameright.core.flowcheck import parse_declaration, read_flow
from gameright.core.registry import Context, Registry, load_registry

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)

SHIPPED = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow/gather-assembly
  understand:
    kind: agent
    language: flow/understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow/implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
"""

LANGUAGES = (
    "flow/gather-assembly",
    "flow/understand",
    "flow/implement",
    "flow/triage",
    "flow/understand-terse",
)


def write_tree(root: Path, declaration: str | None, languages=LANGUAGES) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    for ref in languages:
        path = design / f"{ref}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {ref}\n\nStep language.\n", encoding="utf-8")
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8")
    return root


def read(root: Path):
    return read_flow(root / "design" / "flow.yaml", root, NOW)


def problems_of(text: str) -> list[str]:
    _steps, problems, _seeds = parse_declaration(text)
    return problems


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


class CoherenceTests(unittest.TestCase):
    def check(self, declaration: str, languages=LANGUAGES):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), declaration, languages)
            return read(root)

    def test_shipped_pipeline_is_coherent(self):
        found, detail = self.check(SHIPPED)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["state"], "coherent")
        self.assertEqual(found.fields["steps"], 4)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertEqual(plan["understand"]["sources"]["packet"], "gather")
        self.assertEqual(plan["prove"]["sources"]["diff"], "implement")

    def test_gather_off_records_packet_as_none(self):
        found, detail = self.check(SHIPPED.replace(
            "    impl: assembly\n", "    impl: assembly\n    enabled: false\n"
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertTrue(plan["gather"]["skipped"])
        self.assertEqual(
            plan["understand"]["sources"]["packet"], "none (gather off)"
        )
        self.assertTrue(
            any("SKIPPED" in line and "gather" in line for line in found.lines),
            found.lines,
        )

    def test_understand_off_records_approach_as_none(self):
        found, detail = self.check(SHIPPED.replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    enabled: false\n",
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertEqual(
            plan["implement"]["sources"]["approach"], "none (understand off)"
        )

    def test_implement_off_is_a_baseline_capture(self):
        found, detail = self.check(SHIPPED.replace(
            "    language: flow/implement\n",
            "    language: flow/implement\n    enabled: false\n",
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertEqual(plan["prove"]["sources"]["diff"], "none (implement off)")

    def test_prove_off_passes_with_the_skip_named(self):
        found, _detail = self.check(SHIPPED.replace(
            "    impl: prove-cases\n",
            "    impl: prove-cases\n    enabled: false\n    why: baseline capture\n",
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)
        self.assertTrue(any("why: baseline capture" in line for line in found.lines))

    def test_control_arm_only_implement_enabled(self):
        text = SHIPPED.replace(
            "    impl: assembly\n", "    impl: assembly\n    enabled: false\n"
        ).replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    enabled: false\n",
        ).replace(
            "    impl: prove-cases\n", "    impl: prove-cases\n    enabled: false\n"
        )
        found, detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["enabled"], 1)

    def test_custom_step_needing_approach_with_understand_off_refuses(self):
        # The design's incoherent case (§1): a step outside the
        # shipped four holds no registered tolerance.
        text = SHIPPED.replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    enabled: false\n",
        ) + (
            "  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [approach]\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("'review'" in line and "'approach'" in line for line in found.lines),
            found.lines,
        )

    def test_seeded_approach_satisfies_the_custom_step(self):
        text = (
            "inputs: [approach]\n"
            "steps:\n"
            "  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [approach]\n    produces: [record]\n"
        )
        found, detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(detail["plan"][0]["sources"]["approach"], "seed")

    def test_need_with_no_producer_refuses(self):
        text = (
            "steps:\n  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [verdicts]\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("no step produces" in line for line in found.lines), found.lines)

    def test_need_produced_only_later_refuses(self):
        text = (
            "steps:\n"
            "  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [approach]\n    produces: [record]\n"
            "  understand:\n    kind: agent\n    language: flow/understand\n"
            "    needs: [task]\n    produces: [approach]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("only later" in line for line in found.lines), found.lines)

    def test_duplicate_producer_refuses(self):
        text = (
            "steps:\n"
            "  a:\n    kind: command\n    run: x\n    produces: [record]\n"
            "  b:\n    kind: command\n    run: y\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("two producers" in line for line in found.lines), found.lines)

    def test_project_step_routed_beside_the_harness_steps(self):
        text = SHIPPED + (
            "  pr-policy:\n    kind: command\n    owner: project\n"
            "    run: ./tools/pr-policy.sh\n"
            "    needs: [verdicts]\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["project"], 1)
        self.assertTrue(
            any("pr-policy" in line and "project step" in line for line in found.lines),
            found.lines,
        )


BUNDLED = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
{gather}  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
{understand}  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
    needs: [diff]
    produces: [verdicts]
"""


class PlanTextFormTests(unittest.TestCase):
    """Issue #1442: the assembled plan names the texts the
    declaration's toggle combination serves — for a step
    whose bundled language the flow toggles govern, the
    plan line carries the form the combination serves,
    read from the declaration itself."""

    def check(self, gather="", understand=""):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        design = root / "design"
        design.mkdir(parents=True)
        (design / "flow.yaml").write_text(
            BUNDLED.format(gather=gather, understand=understand),
            encoding="utf-8")
        return read_flow(design / "flow.yaml", root, NOW)

    def line_for(self, found, step):
        return next(
            line for line in found.lines
            if line.strip().startswith(f"{step} —"))

    def test_gather_off_names_the_gather_off_form(self):
        found, _detail = self.check(gather="    enabled: false\n")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its gather-off form",
            self.line_for(found, "understand"))
        self.assertIn(
            "text served: its understand-on form",
            self.line_for(found, "implement"))

    def test_gather_on_names_the_gather_on_form(self):
        found, _detail = self.check()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its gather-on form",
            self.line_for(found, "understand"))

    def test_understand_off_names_the_understand_off_form(self):
        found, _detail = self.check(understand="    enabled: false\n")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its understand-off form",
            self.line_for(found, "implement"))

    def test_a_tree_carried_language_names_no_form(self):
        # The SHIPPED fixture's languages stand in the
        # tree's own design home: the tree's own text,
        # served as written — no combination form stands
        # to name.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = write_tree(Path(tmp.name), SHIPPED)
        found, _detail = read(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse(
            any("text served" in line for line in found.lines),
            found.lines)

    def check_impl(self, impl):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        design = root / "design"
        design.mkdir(parents=True)
        (design / "flow.yaml").write_text(
            BUNDLED.format(gather="", understand="").replace(
                "impl: prove-cases", f"impl: {impl}"),
            encoding="utf-8")
        return read_flow(design / "flow.yaml", root, NOW)

    def test_cases_binding_names_the_prove_cases_form(self):
        # Issue #1443: the plan names the prove
        # language's form from the declaration's prove
        # binding, as it names the toggles' forms.
        found, _detail = self.check_impl("prove-cases")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its prove-cases form",
            self.line_for(found, "prove"))

    def test_umbrella_binding_names_the_prove_umbrella_form(self):
        found, _detail = self.check_impl("prove-umbrella")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its prove-umbrella form",
            self.line_for(found, "prove"))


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


class HandlerTests(unittest.TestCase):
    def run_handler(self, handler, root: Path, config: str = ""):
        registry = Registry()
        definitions.register(registry)
        name = "steps" if handler is flowcheck.flow_steps else "check"
        out = Reporter(io.StringIO())
        args = SimpleNamespace(root=str(root), config=config)
        ctx = Context(registry.get("flow", name), args, out, registry)
        status, fields = handler(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_no_declaration_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, _out = self.run_handler(flowcheck.flow_check, Path(tmp))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")
        self.assertEqual(fields["error"], "no-declaration")

    def test_handler_reads_the_tree_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            status, fields, _out = self.run_handler(flowcheck.flow_check, root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "coherent")

    def test_config_names_the_declaration_directly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), None)
            elsewhere = Path(tmp) / "elsewhere.yaml"
            elsewhere.write_text(SHIPPED, encoding="utf-8")
            status, fields, _out = self.run_handler(
                flowcheck.flow_check, root, config=str(elsewhere)
            )
        self.assertEqual(status, "PASS", fields)

    def test_steps_view_renders_the_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            status, fields, out = self.run_handler(flowcheck.flow_steps, root)
        self.assertEqual(status, "INFO")
        self.assertIn("flow steps — 4 declared", out)
        self.assertIn("gather", out)

    def test_steps_view_without_a_declaration_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, _out = self.run_handler(flowcheck.flow_steps, Path(tmp))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")

    def test_unreadable_declaration_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            design = root / "design"
            design.mkdir()
            (design / "flow.yaml").write_bytes(b"\xff\xfe not utf-8")
            found, _detail = read(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")


class SurfaceTests(unittest.TestCase):

    def test_flow_commands_are_read_classified(self):
        # The S1 posture was reads all the way down; S3's
        # gather executes a step and writes the run record,
        # so it classifies as write — the reads keep theirs.
        # S4's runners execute steps and write the record the
        # same way, so they classify as write beside it.
        # S5's prove runner executes the prove step — it
        # runs the tree's cases, writes their verdicts to
        # the ledger and the step's entry to the record —
        # a write the same way. The review runner executes
        # the review act and writes the record beside it.
        registry = load_registry()
        for command in registry.commands("flow"):
            if command.id in (
                "flow gather",
                "flow implement",
                "flow prove",
                "flow review",
                "flow understand",
            ):
                self.assertTrue(
                    mcp.command_writes(command, {}),
                    f"{command.id} must classify as write",
                )
            else:
                self.assertFalse(
                    mcp.command_writes(command, {}),
                    f"{command.id} must classify as read",
                )


if __name__ == "__main__":
    unittest.main()
