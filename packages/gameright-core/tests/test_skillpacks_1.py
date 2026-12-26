from skillpackskit import *  # noqa: F401,F403
import unittest
from gameright.core.skillpacks import (
    check_packs,
    load_packs,
    parse_pack,
)
from gameright.core.skills import SkillError, load_store, parse_skill
from skillpackskit import PACK_HEAD, _store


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
