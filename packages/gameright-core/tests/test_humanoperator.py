"""Human-operator voice (issue #950): the `operator: human`
profile fact in the route declaration, the operator doc the
starter generates from it in operator voice, and the
`doc skills --operator human` print rendering.

Pins: the closed operator vocabulary and its refusal; agent
as the default, so standing declarations and agent renders
are byte-identical; the human profile's generated surfaces
(operator doc, router row, declaration round-trip, drift);
and the skills print's defined treatment — framing and the
substitution table only, stored skill text untouched.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import routegen
from gameright.core.agentroutes import RouteError
from gameright.core.contract import Reporter
from gameright.core.found import parse_routes
from gameright.core.registry import Context, load_registry
from gameright.core.routedecl import declared_routes
from gameright.core.routedrift import check_route_drift
from gameright.core.skills import (
    OPERATOR_PREFACE,
    OPERATOR_SUBSTITUTIONS,
    load_store,
    operator_text,
    skills,
)
from gameright.core.starter import build_starter

HUMAN = """\
boot:
  routes:
    local:
  profiles:
    hand:
      route: local
      operator: human
      boot: run the named command yourself
      allow:
        - the same-system work the task names
      ask:
        - a design decision
    grok-build:
      route: local
"""

AGENT_ONLY = """\
boot:
  routes:
    local:
  profiles:
    grok-build:
      route: local
"""


def _declared(text):
    return declared_routes(parse_routes(text))


class DeclarationTests(unittest.TestCase):
    def test_operator_parses_and_agent_is_the_default(self):
        _routes, profiles = _declared(HUMAN)
        by_name = {p.name: p for p in profiles}
        self.assertEqual(by_name["hand"].operator, "human")
        self.assertTrue(by_name["hand"].human)
        self.assertEqual(by_name["grok-build"].operator, "agent")
        self.assertFalse(by_name["grok-build"].human)

    def test_explicit_agent_operator_parses(self):
        _routes, profiles = _declared(
            HUMAN.replace("operator: human", "operator: agent")
        )
        self.assertEqual(profiles[0].operator, "agent")

    def test_a_bad_operator_value_is_refused_in_plain_words(self):
        with self.assertRaises(RouteError) as caught:
            _declared(HUMAN.replace("operator: human", "operator: robot"))
        message = str(caught.exception)
        self.assertIn("'robot'", message)
        self.assertIn("agent", message)
        self.assertIn("human", message)

    def test_the_shipped_human_example_profile_parses(self):
        profile = routegen.example_profile("human-operator")
        self.assertIsNotNone(profile)
        self.assertTrue(profile.human)
        self.assertEqual(profile.route, "local")
        self.assertIn("human-operator", routegen.example_names())

    def test_boot_decl_lines_write_human_only(self):
        _routes, profiles = _declared(HUMAN)
        lines = routegen.boot_decl_lines(_routes, profiles)
        text = "\n".join(lines)
        # The human profile's line stands; the agent profile
        # gains no operator line, so its declaration block is
        # what the writer has always emitted.
        hand_block = text.split("    hand:")[1].split("    grok-build:")[0]
        self.assertIn("      operator: human", hand_block)
        grok_block = text.split("    grok-build:")[1]
        self.assertNotIn("operator:", grok_block)


class GenerationTests(unittest.TestCase):
    def setUp(self):
        _routes, profiles = _declared(HUMAN)
        self.by_name = {p.name: p for p in profiles}

    def test_operator_doc_is_second_person_and_carries_the_facts(self):
        title, read_when, body = routegen.operator_doc(self.by_name["hand"])
        self.assertEqual(title, "Operating as hand")
        self.assertIn("by hand", read_when)
        self.assertIn("You are the operator", body)
        self.assertIn("## Your start", body)
        self.assertIn("run the named command yourself", body)
        self.assertIn("## What you may do without asking", body)
        self.assertIn("## What is not yours to decide alone", body)
        # The agent-only machinery is stated as not applying,
        # not silently carried.
        self.assertIn("## What does not apply to you", body)
        self.assertIn("no claims on work", body)
        # Nothing in the doc addresses an agent about itself.
        self.assertNotIn("the agent reads", body)
        self.assertNotIn("its human setup doc", body)

    def test_operator_doc_for_a_custom_vector_substitutes(self):
        _routes, profiles = _declared(
            "boot:\n  profiles:\n    solo-hand:\n"
            "      reach: local\n      code: write\n"
            "      execution: full\n      persistence: session\n"
            "      operator: human\n"
        )
        title, _read_when, body = routegen.operator_doc(profiles[0])
        self.assertEqual(title, "Operating as solo-hand")
        self.assertIn("custom vector", body)
        self.assertIn("## The substitutions", body)
        self.assertIn("Persistence is session", body)

    def test_profile_row_names_the_human(self):
        row = routegen.profile_row(
            self.by_name["hand"], {"protocol/route-local.md"}
        )
        self.assertIn("You, the human operator (hand, Local)", row)
        self.assertIn("`protocol/operator-hand.md`", row)
        agent_row = routegen.profile_row(
            self.by_name["grok-build"], {"protocol/route-local.md"}
        )
        self.assertIn("The grok-build agent (Local)", agent_row)
        self.assertIn("`protocol/agent-grok-build-setup.md`", agent_row)

    def test_route_doc_names_a_human_rider(self):
        _routes, _profiles = _declared(HUMAN)
        route = _routes[0]
        riders = [p for p in _profiles if p.route == route.name]
        _title, _read_when, body = routegen.route_doc(route, riders)
        self.assertIn("human operator profile(s) `hand`", body)
        self.assertIn("protocol/operator-<name>.md", body)

    def test_human_frame_speaks_of_the_operator(self):
        profile = self.by_name["hand"]
        text = routegen.incorporation_text(
            profile, ".grok/config.toml", "A config"
        )
        self.assertIn("operator-specific body", text)
        # The claim of origin stands byte-identical — the
        # drift check's frame recognition reads it.
        self.assertIn(
            "Laid down by `gameright setup starter` from the "
            "hand profile",
            text,
        )
        agent_text = routegen.incorporation_text(
            self.by_name["grok-build"], ".grok/config.toml", "A config"
        )
        self.assertIn("agent-specific body", agent_text)


def _skills_ctx(name=None, route=None, pack=None, operator=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    args = SimpleNamespace(
        name=name, route=route, pack=pack, operator=operator
    )
    return Context(command, args, out, registry), out


class SkillsPrintTests(unittest.TestCase):
    def _run(self, **kwargs):
        ctx, out = _skills_ctx(**kwargs)
        status, fields = skills(ctx)
        return status, fields, list(out.buffered)

    def test_agent_print_is_the_stored_text_untouched(self):
        status, fields, lines = self._run(name="flow-prove")
        self.assertEqual(status, "PASS")
        self.assertNotIn("operator", fields)
        joined = "\n".join(lines)
        self.assertIn("The agent's part is", joined)
        self.assertNotIn(OPERATOR_PREFACE, joined)

    def test_human_print_carries_preface_and_substitution(self):
        status, fields, lines = self._run(
            name="flow-prove", operator="human"
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["operator"], "human")
        self.assertEqual(lines[0], OPERATOR_PREFACE)
        joined = "\n".join(lines)
        self.assertIn("Your part is to invoke it", joined)
        self.assertNotIn("The agent's part is", joined)

    def test_human_list_framing_speaks_to_the_operator(self):
        status, fields, lines = self._run(operator="human")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["operator"], "human")
        self.assertIn("procedures you run yourself", lines[0])
        status, fields, lines = self._run()
        self.assertEqual(status, "PASS")
        self.assertNotIn("operator", fields)
        self.assertIn("Bundled agent skills", lines[0])

    def test_a_bad_operator_is_refused_in_plain_words(self):
        status, fields, lines = self._run(operator="robot")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-operator")
        self.assertIn("'robot' is not an operator", "\n".join(lines))

    def test_operator_text_applies_only_the_table(self):
        found, _variants = load_store()
        for skill in found:
            rendered = operator_text(skill.text)
            for agent_form, human_form in OPERATOR_SUBSTITUTIONS:
                self.assertNotIn(agent_form, rendered)
            # Nothing else moves: removing the substitutions
            # is the whole difference.
            restored = rendered
            for agent_form, human_form in OPERATOR_SUBSTITUTIONS:
                restored = restored.replace(human_form, agent_form)
            self.assertEqual(restored, skill.text)

    def test_pack_print_follows_the_same_voice(self):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name="re-save-baseline", route=None,
            pack="landing", operator="human",
        )
        ctx = Context(command, args, out, registry)
        status, fields = skills(ctx)
        if status != "PASS":
            self.skipTest(f"no landing pack in this install: {fields}")
        self.assertEqual(fields["operator"], "human")
        lines = list(out.buffered)
        self.assertEqual(lines[0], OPERATOR_PREFACE)
        self.assertIn("Your part is", "\n".join(lines))


COMMAND_IDS = {c.id for c in load_registry().commands()}
DOC_AVAILABLE = {"doc roadmap", "doc task"} <= COMMAND_IDS


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class StarterLayDownTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _lay_down(self, **kwargs):
        found = build_starter(self.root, **kwargs)
        self.assertEqual(found.status, "PASS", found.lines)
        return found

    def test_human_example_lays_down_an_operator_doc(self):
        self._lay_down(agents=["human-operator"])
        operator_doc = self.root / "documentation/protocol/operator-human-operator.md"
        self.assertTrue(operator_doc.is_file())
        self.assertFalse(
            (self.root / "documentation/protocol/agent-human-operator-setup.md").is_file()
        )
        text = operator_doc.read_text(encoding="utf-8")
        self.assertIn("You are the operator", text)
        declaration = (self.root / "documentation/design/routes.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("operator: human", declaration)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("You, the human operator (human-operator, Local)",
                      agents)
        index = (self.root / "documentation/protocol/README.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("documentation/protocol/operator-human-operator.md", index)

    def test_laid_down_human_tree_is_drift_current(self):
        self._lay_down(agents=["human-operator"])
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["drifted"], 0)
        self.assertEqual(found.fields["missing"], 0)

    def test_hand_edit_of_the_operator_doc_is_drift(self):
        self._lay_down(agents=["human-operator"])
        path = self.root / "documentation/protocol/operator-human-operator.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(
            text.replace("You are the operator", "You are the boss"),
            encoding="utf-8",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "route-surface-stale")
        self.assertIn(
            "documentation/protocol/operator-human-operator.md differs",
            "\n".join(found.lines),
        )

    def test_operator_file_without_a_declaration_is_a_leftover(self):
        protocol = self.root / "protocol"
        protocol.mkdir(parents=True)
        (protocol / "operator-hand.md").write_text(
            "# Operating as hand\n", encoding="utf-8"
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "route-surface-leftover")
        self.assertIn(
            "protocol/operator-hand.md stands in the tree",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()
