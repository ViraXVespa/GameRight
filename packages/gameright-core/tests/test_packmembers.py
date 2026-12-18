"""Typed pack member tests for gameright.core.memberstore
/ skillpacks / skillpackload / memberplace (issue #1003).

The denomination (docs/skills.md, *Typed members*) stands
behind every test: a type enters only with its
denomination written — a declared artefact, a declared
placement per profile, and registration accounting like a
skill member's. Here: the artefact stores' shapes and
refusals; the pack grammar's typed membership and the
anatomy split (membership, placement and whole-member
Disable type-general; Route, Disable by step and Replace
skills-only, refused in plain words); the load surface's
denominations; the placements; and the accounting.
"""
import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import memberplace
from gameright.core.agentroutes import RouteError
from gameright.core.contract import Reporter
from gameright.core.memberstore import (
    check_member_accounting,
    load_member_store,
    parse_artefact,
)
from gameright.core import skills as skills_mod
from gameright.core.registry import Context, load_registry
from gameright.core.routedecl import TypedPlacement, declared_routes
from gameright.core.skillpacks import (
    check_typed_members,
    config_words,
    load_packs,
    parse_pack,
)
from gameright.core.skills import SkillError

HOOK = """# Guarding the gate
Hook: gate-guard
Version: 1
Event: before-push
Summary: Run the gate before a push.

gameright prove file-cap
"""

AGENT = """# Reviewing the work
Agent: work-reviewer
Version: 2
Summary: Review the work as an agent that did not do it.

Read the work whole, then report what it does and what
it claims, and where the two differ.
"""

MCP_STDIO = """# The demo server
Mcp: demo-server
Version: 1
Transport: stdio
Command: demo-mcp
Args: serve, --stdio
Summary: The demo registry, served over stdio.
"""

MCP_HTTP = """# The hosted demo server
Mcp: hosted-demo
Version: 3
Transport: http
Url: https://example.invalid/mcp
Summary: The demo registry, hosted.
"""

PACK_HEAD = """# A demo pack
Pack: demo-pack
Version: 3
Summary: Demonstrate typed membership.
Members: demo
Hooks: gate-guard
Agents: work-reviewer
Mcp: demo-server
"""

SKILL = """# Doing the demo
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.

1. First step.
2. Second step.
"""


def _artefacts():
    return [
        parse_artefact(HOOK, "gate-guard", "hook"),
        parse_artefact(AGENT, "work-reviewer", "agent"),
        parse_artefact(MCP_STDIO, "demo-server", "mcp"),
    ]


def _ctx(name=None, route=None, pack=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    args = SimpleNamespace(name=name, route=route, pack=pack)
    return Context(command, args, out, registry), out


def _profile(entry: dict):
    _routes, profiles = declared_routes({"boot": {"profiles": {"p": entry}}})
    return profiles[0]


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

    def test_an_undenominated_type_refuses_at_the_type_level(self):
        with self.assertRaises(SkillError) as caught:
            parse_artefact(HOOK, "gate-guard", "widget")
        self.assertIn("not a denominated member type", str(caught.exception))

    def test_an_undenominated_header_line_refuses(self):
        text = HOOK.replace("Event: before-push", "Matcher: Bash")
        with self.assertRaises(SkillError) as caught:
            parse_artefact(text, "gate-guard", "hook")
        self.assertIn("not one a hook artefact", str(caught.exception))

    def test_an_undenominated_event_refuses(self):
        text = HOOK.replace("before-push", "after-push")
        with self.assertRaises(SkillError) as caught:
            parse_artefact(text, "gate-guard", "hook")
        self.assertIn("not a denominated hook event", str(caught.exception))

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


class LoadSurfaceTests(unittest.TestCase):
    def test_the_pack_list_denominates_every_member_type(self):
        ctx, out = _ctx(pack="plugin")
        status, fields = skills_mod.skills(ctx)
        text = "\n".join(out.buffered)
        self.assertEqual(status, "PASS")
        self.assertIn("check-before-push (v1) — hook member — unmodified", text)
        self.assertIn("landing-reviewer (v1) — agent member — unmodified", text)
        self.assertIn("gameright (v1) — mcp member — unmodified", text)
        self.assertEqual(fields["typed_members"], 3)
        self.assertEqual(fields["members"], 1)

    def test_a_named_typed_member_prints_its_artefact_whole(self):
        ctx, out = _ctx(name="check-before-push", pack="plugin")
        status, fields = skills_mod.skills(ctx)
        text = "\n".join(out.buffered)
        self.assertEqual(status, "PASS")
        self.assertIn("Hook: check-before-push", text)
        self.assertIn("gameright prove file-cap", text)
        self.assertEqual(fields["member_type"], "hook")

    def test_a_whole_disabled_member_refuses_its_print(self):
        # A pack varied to disable its hook whole, stood in
        # the bundled packs' place: the list denominates the
        # member as disabled, and its print refuses.
        from unittest.mock import patch

        from gameright.core import skillpackload

        varied = parse_pack(
            "# The plugin pack, varied\n"
            "Pack: plugin\n"
            "Version: 1\n"
            "Summary: The plugin pack with its hook disabled whole.\n"
            "Members: install-and-adopt\n"
            "Hooks: check-before-push\n"
            "\n"
            "Member: check-before-push\n"
            "Disable: all\n",
            "plugin",
        )
        with patch.object(skillpackload, "load_packs", lambda: [varied]):
            ctx, out = _ctx(pack="plugin")
            status, fields = skills_mod.skills(ctx)
            self.assertEqual(status, "PASS")
            self.assertIn(
                "check-before-push (v1) — hook member — "
                "configuration: member disabled",
                "\n".join(out.buffered),
            )
            self.assertEqual(fields["configured"], 1)
            ctx, out = _ctx(name="check-before-push", pack="plugin")
            status, fields = skills_mod.skills(ctx)
            self.assertEqual(status, "FAIL")
            self.assertEqual(fields["error"], "member-disabled")
            self.assertIn(
                "disabled whole by the pack's configuration",
                "\n".join(out.buffered),
            )


class PlacementTests(unittest.TestCase):
    def test_typed_facts_parse_with_defaults(self):
        profile = _profile(
            {
                "route": "local",
                "hooks": {"dir": ".claude/hooks"},
                "agents": {"dir": ".claude/agents"},
                "mcp": {"dir": ".claude/mcp"},
            }
        )
        self.assertEqual(profile.hooks, TypedPlacement(".claude/hooks", "folder"))
        self.assertEqual(profile.agents, TypedPlacement(".claude/agents", "folder"))
        self.assertEqual(profile.mcp, TypedPlacement(".claude/mcp", "folder"))

    def test_no_typed_fact_means_no_placement_of_that_type(self):
        profile = _profile({"route": "local"})
        self.assertIsNone(profile.hooks)
        self.assertEqual(
            memberplace.typed_placements_for(profile, _artefacts()), {}
        )

    def test_typed_fact_refusals(self):
        for entry in (
            {"hooks": {"form": "folder"}},  # no dir
            {"hooks": {"dir": "../hooks"}},  # climbs out
            {"agents": {"dir": ".x/agents", "form": "scroll"}},  # form
            {"mcp": {"dir": ".x/mcp", "route": "local"}},  # not part of it
        ):
            with self.assertRaises(RouteError):
                _profile({"route": "local", **entry})

    def test_a_pack_of_one_of_each_type_places_per_type(self):
        profile = _profile(
            {
                "route": "local",
                "hooks": {"dir": ".h/hooks"},
                "agents": {"dir": ".h/agents"},
                "mcp": {"dir": ".h/mcp"},
            }
        )
        placed = memberplace.typed_placements_for(profile, _artefacts())
        self.assertEqual(
            sorted(placed),
            [
                ".h/agents/work-reviewer.md",
                ".h/hooks/gate-guard.json",
                ".h/mcp/demo-server.json",
            ],
        )
        hook = json.loads(placed[".h/hooks/gate-guard.json"])
        self.assertEqual(hook["event"], "before-push")
        self.assertEqual(hook["command"], "gameright prove file-cap")
        self.assertIn("for the `p` profile", hook["provenance"])
        server = json.loads(placed[".h/mcp/demo-server.json"])
        self.assertEqual(server["command"], "demo-mcp")
        self.assertEqual(server["args"], ["serve", "--stdio"])
        agent = placed[".h/agents/work-reviewer.md"]
        self.assertIn("name: work-reviewer", agent)
        self.assertIn("from the bundled agent `work-reviewer`", agent)
        self.assertIn("Read the work whole", agent)

    def test_the_http_record_carries_the_url(self):
        server = parse_artefact(MCP_HTTP, "hosted-demo", "mcp")
        text = memberplace.render_mcp_record(server, "p")
        record = json.loads(text)
        self.assertEqual(record["url"], "https://example.invalid/mcp")
        self.assertNotIn("command", record)

    def test_conflicting_renderings_at_one_path_refuse(self):
        # Two profiles placing at one path render differently
        # — each placement's provenance names its profile —
        # so the merge refuses, as the skills placement's does.
        from gameright.core.skillplace import PlacementError

        entry = {"route": "local", "agents": {"dir": ".shared/agents"}}
        _routes, profiles = declared_routes(
            {"boot": {"profiles": {"p": entry, "q": entry}}}
        )
        with self.assertRaises(PlacementError):
            memberplace.all_member_placements(profiles)
        # The same profile twice renders identically and
        # shares the file truthfully:
        merged = memberplace.all_member_placements([profiles[0], profiles[0]])
        self.assertEqual(len(merged), 1)


if __name__ == "__main__":
    unittest.main()
