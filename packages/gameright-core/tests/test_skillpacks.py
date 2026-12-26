"""Pack-configuration tests for gameright.core.skillpacks /
skillpackload (issue #713).

The declaration half — the pack grammar and its refusals —
stands here with the load half: validation against the
store, assembly's exactness (a modified member differs from
its resolved form only at the stated form line and the
named steps), the budget and refused-route guards over
assembled texts, the handler's stated forms and refusals,
and the bundled packs' membership as #663 fixed it.
"""
import io
import unittest
from pathlib import Path
from types import SimpleNamespace

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import skills as skills_mod
from gameright.core.contract import Reporter
from gameright.core.generate import _command_schema
from gameright.core.registry import Context, load_registry
from gameright.core.skillpackload import assemble
from gameright.core.skillpacks import (
    check_packs,
    load_packs,
    parse_pack,
)
from gameright.core.skills import SkillError, load_store, parse_skill

BASE = """# Doing the demo
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.
Routes: local, web

A preamble line.

1. First step.
2. Second step.
3. Third step, with a continuation
   that runs on.
"""

VARIANT = """# Doing the demo — the web form
Skill: demo
Version: 1
Applies when: a demo is needed
Summary: Demonstrate the shape, emitted.
Routes: web

1. First step, emitted.
2. Second step, emitted.
"""

PLAIN = """# Plain work
Skill: plain
Version: 1
Applies when: plain work is needed
Summary: No routes line, all three served.

1. Only step.
"""

PACK_HEAD = """# A demo pack
Pack: demo-pack
Version: 3
Summary: Demonstrate the configuration forms.
Members: demo, plain
"""

_MODE_FILLER = (
    "the entry stands in the unreleased pool beside the change "
    "it belongs to, named for the release it will join "
)


def _governed(pooled_size: int) -> str:
    pooled = "2. Name the entry. " + _MODE_FILLER * (pooled_size // len(_MODE_FILLER) + 1)
    pooled = pooled[:pooled_size]
    passage = (
        "<!-- gameright-setting:changelog_mode:{mode}:start -->\n"
        "{line}\n"
        "<!-- gameright-setting:changelog_mode:{mode}:end -->\n"
    )
    return (
        "# Doing the demo, governed\n"
        "Skill: demo\n"
        "Version: 2\n"
        "Applies when: a demo is needed\n"
        "Summary: Demonstrate the governed shape.\n"
        "\n"
        "1. The spine step every render shares.\n"
        + passage.format(mode="pooled", line=pooled)
        + passage.format(mode="sequential", line="2. Name the entry. " + _MODE_FILLER * 20)
        + passage.format(mode="labelled", line="2. Name the entry. " + _MODE_FILLER * 20)
        + "3. The closing step every render shares.\n"
    )


# Stored whole, the three passages together stand over the
# byte budget; every render stands inside it.
GOVERNED = _governed(1400)
# The pooled render alone stands over the byte budget.
GOVERNED_OVER = _governed(4500)


def _store():
    skills = [parse_skill(BASE, "demo"), parse_skill(PLAIN, "plain")]
    variant = parse_skill(VARIANT, "demo.web")
    return skills, {("demo", "web"): variant}


def _ctx(name=None, route=None, pack=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    args = SimpleNamespace(name=name, route=route, pack=pack)
    return Context(command, args, out, registry), out


class PackParseTests(unittest.TestCase):
    def test_a_pack_with_no_blocks_loads_its_members_unmodified(self):
        pack = parse_pack(PACK_HEAD, "demo-pack")
        self.assertEqual(pack.members, ("demo", "plain"))
        self.assertEqual(pack.configs, {})

    def test_the_three_directives_parse(self):
        pack = parse_pack(
            PACK_HEAD + "\nMember: demo\nRoute: web\nDisable: 3\n"
            "Replace: 2\nThe new second step.\n",
            "demo-pack",
        )
        config = pack.configs["demo"]
        self.assertEqual(config.route, "web")
        self.assertEqual(config.disabled, (3,))
        self.assertEqual(config.replaced, ((2, "The new second step."),))

    def test_the_header_must_name_the_file(self):
        with self.assertRaises(SkillError):
            parse_pack(PACK_HEAD, "other-pack")

    def test_a_missing_header_line_is_refused(self):
        with self.assertRaises(SkillError) as caught:
            parse_pack(PACK_HEAD.replace("Summary: Demonstrate the configuration forms.\n", ""), "demo-pack")
        self.assertIn("missing Summary", str(caught.exception))

    def test_a_block_for_a_non_member_is_refused(self):
        with self.assertRaises(SkillError) as caught:
            parse_pack(PACK_HEAD + "\nMember: stranger\nRoute: web\n", "demo-pack")
        self.assertIn("does not list as a member", str(caught.exception))

    def test_a_second_block_for_one_member_is_refused(self):
        text = PACK_HEAD + "\nMember: demo\nRoute: web\n\nMember: demo\nDisable: 1\n"
        with self.assertRaises(SkillError):
            parse_pack(text, "demo-pack")

    def test_an_empty_block_is_refused(self):
        with self.assertRaises(SkillError) as caught:
            parse_pack(PACK_HEAD + "\nMember: demo\n", "demo-pack")
        self.assertIn("names no directive", str(caught.exception))

    def test_an_unknown_directive_is_refused_naming_the_supported_forms(self):
        # The threshold form v1 refuses: a skill declares no named
        # parameters, so the directive is not in the grammar at all.
        with self.assertRaises(SkillError) as caught:
            parse_pack(PACK_HEAD + "\nMember: demo\nThreshold: 3\n", "demo-pack")
        self.assertIn("outside any Replace text", str(caught.exception))

    def test_stray_text_outside_a_replace_is_refused(self):
        with self.assertRaises(SkillError):
            parse_pack(PACK_HEAD + "\nSome prose that configures nothing.\n", "demo-pack")

    def test_a_directive_before_any_block_is_refused(self):
        with self.assertRaises(SkillError):
            parse_pack(PACK_HEAD + "\nRoute: web\n", "demo-pack")

    def test_two_route_lines_are_refused(self):
        with self.assertRaises(SkillError):
            parse_pack(PACK_HEAD + "\nMember: demo\nRoute: web\nRoute: local\n", "demo-pack")

    def test_an_unknown_route_is_refused(self):
        with self.assertRaises(SkillError) as caught:
            parse_pack(PACK_HEAD + "\nMember: demo\nRoute: hologram\n", "demo-pack")
        self.assertIn("is not a route", str(caught.exception))

    def test_a_step_both_disabled_and_replaced_is_refused(self):
        text = PACK_HEAD + "\nMember: demo\nDisable: 2\nReplace: 2\nNew text.\n"
        with self.assertRaises(SkillError) as caught:
            parse_pack(text, "demo-pack")
        self.assertIn("both disabled", str(caught.exception))

    def test_an_empty_replacement_is_refused(self):
        with self.assertRaises(SkillError):
            parse_pack(PACK_HEAD + "\nMember: demo\nReplace: 2\n", "demo-pack")

    def test_a_step_replaced_twice_is_refused(self):
        text = PACK_HEAD + "\nMember: demo\nReplace: 2\nOne.\nReplace: 2\nTwo.\n"
        with self.assertRaises(SkillError):
            parse_pack(text, "demo-pack")

    def test_step_zero_is_refused(self):
        with self.assertRaises(SkillError):
            parse_pack(PACK_HEAD + "\nMember: demo\nDisable: 0\n", "demo-pack")


class PackCheckTests(unittest.TestCase):
    def test_an_unbundled_member_is_refused(self):
        pack = parse_pack(PACK_HEAD.replace("demo, plain", "demo, ghost"), "demo-pack")
        skills, variants = _store()
        with self.assertRaises(SkillError) as caught:
            check_packs([pack], skills, variants)
        self.assertIn("not a bundled skill", str(caught.exception))

    def test_a_route_the_member_does_not_serve_is_refused(self):
        # demo serves local and web; the configuration selects cloud.
        pack = parse_pack(PACK_HEAD + "\nMember: demo\nRoute: cloud\n", "demo-pack")
        skills, variants = _store()
        with self.assertRaises(SkillError) as caught:
            check_packs([pack], skills, variants)
        self.assertIn("does not serve", str(caught.exception))

    def test_a_step_the_member_does_not_have_is_refused(self):
        pack = parse_pack(PACK_HEAD + "\nMember: plain\nDisable: 2\n", "demo-pack")
        skills, variants = _store()
        with self.assertRaises(SkillError) as caught:
            check_packs([pack], skills, variants)
        self.assertIn("does not have", str(caught.exception))

    def test_steps_are_counted_on_the_resolved_form(self):
        # demo's web variant carries 2 steps; its base carries 3.
        pack = parse_pack(PACK_HEAD + "\nMember: demo\nRoute: web\nDisable: 3\n", "demo-pack")
        skills, variants = _store()
        with self.assertRaises(SkillError):
            check_packs([pack], skills, variants)
        pack = parse_pack(PACK_HEAD + "\nMember: demo\nDisable: 3\n", "demo-pack")
        check_packs([pack], skills, variants)


class AssemblyTests(unittest.TestCase):
    def test_an_unmodified_member_is_byte_identical(self):
        pack = parse_pack(PACK_HEAD, "demo-pack")
        skills, variants = _store()
        assembled = assemble(pack, "demo", skills, variants)
        self.assertEqual(assembled.text, BASE)
        self.assertFalse(assembled.configured)

    def test_route_selection_serves_the_variant_with_a_configuration(self):
        pack = parse_pack(PACK_HEAD + "\nMember: demo\nRoute: web\n", "demo-pack")
        skills, variants = _store()
        assembled = assemble(pack, "demo", skills, variants)
        self.assertEqual(assembled.form.form_route, "web")
        lines = assembled.text.splitlines()
        variant_lines = VARIANT.splitlines()
        self.assertEqual(lines[:6], variant_lines[:6])
        self.assertEqual(
            lines[6], "Configuration: pack demo-pack v3 — route web"
        )
        self.assertEqual(lines[7:], variant_lines[6:])

    def test_disable_and_replace_change_exactly_the_named_steps(self):
        text = PACK_HEAD + "\nMember: demo\nDisable: 1\nReplace: 2\nThe new second step.\n"
        pack = parse_pack(text, "demo-pack")
        skills, variants = _store()
        assembled = assemble(pack, "demo", skills, variants)
        lines = assembled.text.splitlines()
        self.assertIn(
            "Configuration: pack demo-pack v3 — step 1 disabled; step 2 replaced",
            lines,
        )
        self.assertIn("1. This step is disabled by the demo-pack pack's configuration.", lines)
        self.assertIn("2. The new second step.", lines)
        self.assertIn("3. Third step, with a continuation", lines)
        self.assertIn("A preamble line.", lines)
        self.assertNotIn("1. First step.", lines)

    def test_an_oversized_assembly_is_refused(self):
        big = "x" * 5000
        text = PACK_HEAD + f"\nMember: demo\nReplace: 2\n{big}\n"
        pack = parse_pack(text, "demo-pack")
        skills, variants = _store()
        with self.assertRaises(SkillError) as caught:
            assemble(pack, "demo", skills, variants)
        self.assertIn("over the skill budgets", str(caught.exception))

    def test_a_valued_governed_member_configured_without_values_is_refused(self):
        # A valued setting's passages are whole steps: the
        # configuration's step numbers address the rendered
        # text, so configuring the member without the values
        # to render by refuses in plain words.
        pack = parse_pack(
            PACK_HEAD + "\nMember: demo\nReplace: 1\nThe spine step, configured.\n",
            "demo-pack",
        )
        skills = [parse_skill(GOVERNED, "demo"), parse_skill(PLAIN, "plain")]
        with self.assertRaises(SkillError) as caught:
            assemble(pack, "demo", skills, {})
        self.assertIn("no settings values were given", str(caught.exception))

    def test_a_valued_governed_member_configures_on_its_render_under_values(self):
        pack = parse_pack(
            PACK_HEAD + "\nMember: demo\nReplace: 1\nThe spine step, configured.\n",
            "demo-pack",
        )
        skills = [parse_skill(GOVERNED, "demo"), parse_skill(PLAIN, "plain")]
        assembled = assemble(
            pack, "demo", skills, {}, {"changelog_mode": "pooled"}
        )
        self.assertTrue(assembled.configured)
        self.assertNotIn("gameright-setting", assembled.text)
        self.assertIn("The spine step, configured.", assembled.text)
        self.assertIn("Name the entry.", assembled.text)

    def test_a_valued_governed_member_unmodified_without_values_is_byte_identical(self):
        pack = parse_pack(PACK_HEAD, "demo-pack")
        skills = [parse_skill(GOVERNED, "demo"), parse_skill(PLAIN, "plain")]
        assembled = assemble(pack, "demo", skills, {})
        self.assertEqual(assembled.text, GOVERNED)
        self.assertFalse(assembled.configured)

    def test_a_governed_member_with_an_over_budget_render_is_refused_under_values(self):
        pack = parse_pack(
            PACK_HEAD + "\nMember: demo\nReplace: 1\nThe spine step, configured.\n",
            "demo-pack",
        )
        skills = [
            parse_skill(GOVERNED_OVER, "demo"), parse_skill(PLAIN, "plain")
        ]
        with self.assertRaises(SkillError) as caught:
            assemble(pack, "demo", skills, {}, {"changelog_mode": "pooled"})
        self.assertIn("over the skill budgets", str(caught.exception))

    def test_a_replacement_naming_the_refused_route_as_a_read_is_refused(self):
        text = (
            PACK_HEAD + "\nMember: demo\nReplace: 2\n"
            "Read the combined status with get_status for the verdict.\n"
        )
        pack = parse_pack(text, "demo-pack")
        skills, variants = _store()
        with self.assertRaises(SkillError) as caught:
            assemble(pack, "demo", skills, variants)
        self.assertIn("without refusing it", str(caught.exception))

    def test_a_replacement_refusing_the_route_stands(self):
        text = (
            PACK_HEAD + "\nMember: demo\nReplace: 2\n"
            "get_status is a refused route here, never evidence.\n"
        )
        pack = parse_pack(text, "demo-pack")
        skills, variants = _store()
        assembled = assemble(pack, "demo", skills, variants)
        self.assertIn("get_status is a refused route", assembled.text)


class PackHandlerTests(unittest.TestCase):
    def test_the_mcp_schema_carries_pack_as_an_optional_argument(self):
        registry = load_registry()
        schema = _command_schema(registry.get("doc", "skills"))
        self.assertIn("pack", schema.get("properties", {}))
        self.assertNotIn("pack", schema.get("required", []))

    def test_pack_and_route_together_refuse(self):
        ctx, out = _ctx(pack="landing", route="web")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "pack-with-route")

    def test_an_unknown_pack_refuses_naming_the_bundled_packs(self):
        ctx, out = _ctx(pack="nope")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-pack")
        self.assertIn("landing", "\n".join(out.buffered))

    def test_the_pack_list_states_every_member(self):
        ctx, out = _ctx(pack="landing")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["members"], 4)
        self.assertEqual(fields["configured"], 0)
        text = "\n".join(out.buffered)
        self.assertIn("verify-and-merge (v6) — form: base form — unmodified", text)

    def test_an_unmodified_member_prints_its_base_text(self):
        ctx, out = _ctx(name="verify-and-merge", pack="landing")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["pack"], "landing")
        self.assertFalse(fields["configured"])
        skills, _ = load_store()
        base = next(s for s in skills if s.name == "verify-and-merge")
        self.assertEqual("\n".join(out.buffered) + "\n", base.text)

    def test_a_non_member_refuses_naming_the_members(self):
        ctx, out = _ctx(name="oversized-files", pack="landing")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "not-a-member")
        self.assertIn("verify-and-merge", "\n".join(out.buffered))


class BundledPackTests(unittest.TestCase):
    def test_the_bundled_packs_carry_the_membership_663_fixed(self):
        # The membership #663 fixed, reconciled at #726's
        # landing: read-roadmap-staleness left the bundled set
        # there (mechanized as `doc roadmap diagnose`), and a
        # pack names only skills the store carries.
        # Reconciled again at #728's landing:
        # triage-prove-failures left the bundled set there
        # (mechanized as `prove triage`), so the prove pack
        # names the four skills that remain.
        # Reconciled again at #1405's landing:
        # run-a-size-sweep joined the bundled set there
        # (the size sweep as a skill), so the prove pack
        # names five.
        packs = {pack.name: pack for pack in load_packs()}
        self.assertEqual(
            packs["landing"].members,
            (
                "write-changelog-entry",
                "re-save-baseline",
                "run-landing-check",
                "verify-and-merge",
            ),
        )
        self.assertEqual(
            packs["prove"].members,
            (
                "add-prove-case",
                "stand-up-prove-coverage",
                "sweep-docs-budget",
                "resolve-dupes",
                "run-a-size-sweep",
            ),
        )
        self.assertEqual(
            packs["full-flow"].members,
            (
                "flow-gather-agent",
                "flow-gather-assembly",
                "flow-understand",
                "flow-implement",
                "flow-prove",
            )
            + packs["landing"].members,
        )

    def test_the_bundled_packs_validate_against_the_store(self):
        skills, variants = load_store()
        check_packs(load_packs(), skills, variants)

    def test_every_bundled_member_loads_under_its_packs(self):
        skills, variants = load_store()
        for pack in load_packs():
            for member in pack.members:
                assembled = assemble(pack, member, skills, variants)
                base = next(s for s in skills if s.name == member)
                self.assertEqual(assembled.text, base.text)


if __name__ == "__main__":
    unittest.main()
