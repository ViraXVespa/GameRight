from skillpackskit import *  # noqa: F401,F403
import unittest
from gameright.core import skills as skills_mod
from gameright.core.generate import _command_schema
from gameright.core.registry import Context, load_registry
from gameright.core.skillpackload import assemble
from gameright.core.skillpacks import (
    check_packs,
    load_packs,
    parse_pack,
)
from gameright.core.skills import SkillError, load_store, parse_skill
from skillpackskit import BASE, GOVERNED, GOVERNED_OVER, PACK_HEAD, PLAIN, VARIANT, _ctx, _store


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
        self.assertIn("verify-and-merge (v5) — form: base form — unmodified", text)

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
