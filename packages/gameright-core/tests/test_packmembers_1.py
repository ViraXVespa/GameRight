from packmemberskit import *  # noqa: F401,F403
import unittest
from gameright.core.memberstore import (
    check_member_accounting,
    load_member_store,
    parse_artefact,
)
from gameright.core.skillpacks import (
    check_typed_members,
    config_words,
    load_packs,
    parse_pack,
)
from gameright.core.skills import SkillError
from packmemberskit import HOOK, MCP_HTTP, MCP_STDIO, PACK_HEAD, _artefacts


class ArtefactParseTests(unittest.TestCase):
    def test_each_type_parses(self):
        hook, agent, mcp = _artefacts()
        self.assertEqual((hook.type, hook.event), ("hook", "before-push"))
        self.assertEqual(hook.command_lines, ("gameright prove file-cap",))
        self.assertEqual((agent.type, agent.version), ("agent", 2))
        self.assertIn("Read the work whole", agent.body)
        self.assertEqual((mcp.transport, mcp.command), ("stdio", "demo-mcp"))
        self.assertEqual(mcp.args, ("serve", "--stdio"))

    def test_an_http_server_parses(self):
        server = parse_artefact(MCP_HTTP, "hosted-demo", "mcp")
        self.assertEqual(server.url, "https://example.invalid/mcp")

    def test_the_header_must_name_the_file(self):
        with self.assertRaises(SkillError):
            parse_artefact(HOOK, "other-hook", "hook")

    def test_an_unstated_type_refuses_at_the_type_level(self):
        with self.assertRaises(SkillError) as caught:
            parse_artefact(HOOK, "gate-guard", "widget")
        self.assertIn("not a stated member type", str(caught.exception))

    def test_an_unstated_header_line_refuses(self):
        text = HOOK.replace("Event: before-push", "Matcher: Bash")
        with self.assertRaises(SkillError) as caught:
            parse_artefact(text, "gate-guard", "hook")
        self.assertIn("not one a hook artefact", str(caught.exception))

    def test_an_unstated_event_refuses(self):
        text = HOOK.replace("before-push", "after-push")
        with self.assertRaises(SkillError) as caught:
            parse_artefact(text, "gate-guard", "hook")
        self.assertIn("not a stated hook event", str(caught.exception))

    def test_a_hook_with_no_command_refuses(self):
        text = HOOK.replace("\ngameright prove file-cap\n", "\n")
        with self.assertRaises(SkillError) as caught:
            parse_artefact(text, "gate-guard", "hook")
        self.assertIn("carries no command", str(caught.exception))

    def test_a_stdio_server_with_no_command_refuses(self):
        text = MCP_STDIO.replace("Command: demo-mcp\n", "")
        with self.assertRaises(SkillError) as caught:
            parse_artefact(text, "demo-server", "mcp")
        self.assertIn("names no Command", str(caught.exception))

    def test_an_mcp_artefact_with_a_body_refuses(self):
        with self.assertRaises(SkillError) as caught:
            parse_artefact(MCP_STDIO + "\nA body line.\n", "demo-server", "mcp")
        self.assertIn("carries no body", str(caught.exception))

    def test_the_transports_lines_do_not_mix(self):
        text = MCP_HTTP.replace(
            "Url: https://example.invalid/mcp", "Command: demo-mcp"
        )
        with self.assertRaises(SkillError):
            parse_artefact(text, "hosted-demo", "mcp")


class TypedMembershipTests(unittest.TestCase):
    def test_typed_membership_parses_in_declaration_order(self):
        pack = parse_pack(PACK_HEAD, "demo-pack")
        self.assertEqual(pack.members, ("demo",))
        self.assertEqual(
            pack.typed_members,
            (
                ("hook", "gate-guard"),
                ("agent", "work-reviewer"),
                ("mcp", "demo-server"),
            ),
        )
        self.assertEqual(pack.member_type("gate-guard"), "hook")
        self.assertEqual(pack.member_type("demo"), "skill")
        self.assertIsNone(pack.member_type("stranger"))
        self.assertEqual(
            pack.all_member_names(),
            ("demo", "gate-guard", "work-reviewer", "demo-server"),
        )

    def test_a_name_under_two_types_refuses(self):
        text = PACK_HEAD.replace("Hooks: gate-guard", "Hooks: demo")
        with self.assertRaises(SkillError) as caught:
            parse_pack(text, "demo-pack")
        self.assertIn("one type", str(caught.exception))

    def test_a_typed_name_twice_refuses(self):
        text = PACK_HEAD.replace(
            "Hooks: gate-guard", "Hooks: gate-guard, gate-guard"
        )
        with self.assertRaises(SkillError):
            parse_pack(text, "demo-pack")

    def test_an_unbundled_typed_member_refuses_the_check(self):
        pack = parse_pack(
            PACK_HEAD.replace("gate-guard", "ghost-hook"), "demo-pack"
        )
        with self.assertRaises(SkillError) as caught:
            check_typed_members([pack], _artefacts())
        self.assertIn("not a bundled hook", str(caught.exception))

    def test_the_check_passes_for_bundled_members(self):
        pack = parse_pack(PACK_HEAD, "demo-pack")
        check_typed_members([pack], _artefacts())


class AnatomySplitTests(unittest.TestCase):
    def test_route_addressed_to_a_hook_refuses_in_plain_words(self):
        text = PACK_HEAD + "\nMember: gate-guard\nRoute: local\n"
        with self.assertRaises(SkillError) as caught:
            parse_pack(text, "demo-pack")
        message = str(caught.exception)
        self.assertIn("is a hook member", message)
        self.assertIn("skills-only", message)

    def test_disable_by_step_addressed_to_an_agent_refuses(self):
        text = PACK_HEAD + "\nMember: work-reviewer\nDisable: 2\n"
        with self.assertRaises(SkillError) as caught:
            parse_pack(text, "demo-pack")
        self.assertIn("is an agent member", str(caught.exception))

    def test_replace_addressed_to_an_mcp_member_refuses(self):
        text = PACK_HEAD + "\nMember: demo-server\nReplace: 1\nNew text.\n"
        with self.assertRaises(SkillError) as caught:
            parse_pack(text, "demo-pack")
        self.assertIn("is a mcp member", str(caught.exception))

    def test_whole_member_disable_parses_for_every_type(self):
        for member in ("demo", "gate-guard", "work-reviewer", "demo-server"):
            pack = parse_pack(
                PACK_HEAD + f"\nMember: {member}\nDisable: all\n", "demo-pack"
            )
            config = pack.configs[member]
            self.assertTrue(config.whole_disabled)
            self.assertEqual(config_words(config), ["member disabled"])

    def test_whole_disable_stands_alone_in_its_block(self):
        text = (
            PACK_HEAD
            + "\nMember: demo\nDisable: all\nReplace: 1\nNew text.\n"
        )
        with self.assertRaises(SkillError) as caught:
            parse_pack(text, "demo-pack")
        self.assertIn("stands alone", str(caught.exception))

    def test_two_disable_lines_refuse_with_whole_disable_too(self):
        text = PACK_HEAD + "\nMember: demo\nDisable: all\nDisable: 1\n"
        with self.assertRaises(SkillError):
            parse_pack(text, "demo-pack")


class BundledPackTests(unittest.TestCase):
    def test_the_plugin_pack_carries_one_member_of_each_type(self):
        packs = {pack.name: pack for pack in load_packs()}
        plugin = packs["plugin"]
        self.assertEqual(plugin.member_type("install-and-adopt"), "skill")
        self.assertEqual(plugin.member_type("check-before-push"), "hook")
        self.assertEqual(plugin.member_type("landing-reviewer"), "agent")
        self.assertEqual(plugin.member_type("gameright"), "mcp")
        check_typed_members([plugin], load_member_store())

    def test_the_bundled_artefacts_stand_accounted(self):
        packs = load_packs()
        artefacts = load_member_store()
        doc = "\n".join(
            f"the {a.name} artefact" for a in artefacts
        )
        lines, failures = check_member_accounting(artefacts, packs, doc)
        self.assertEqual(failures, [])
        self.assertIn("typed artefacts enumerated: 3", lines)

    def test_an_unaccounted_artefact_fails_the_accounting(self):
        skills_only = parse_pack(
            "# A skills-only pack\n"
            "Pack: demo-pack\n"
            "Version: 1\n"
            "Summary: Names no typed members.\n"
            "Members: demo\n",
            "demo-pack",
        )
        lines, failures = check_member_accounting(
            _artefacts(), [skills_only], ""
        )
        self.assertEqual(len(failures), 3)
        self.assertIn("registered nowhere", failures[0])
