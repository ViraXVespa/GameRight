from packmemberskit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import memberplace
from gameright.core.agentroutes import RouteError
from gameright.core.memberstore import (
    check_member_accounting,
    load_member_store,
    parse_artefact,
)
from gameright.core import skills as skills_mod
from gameright.core.routedecl import TypedPlacement, declared_routes
from gameright.core.skillpacks import (
    check_typed_members,
    config_words,
    load_packs,
    parse_pack,
)
from packmemberskit import MCP_HTTP, _artefacts, _ctx, _profile


class LoadSurfaceTests(unittest.TestCase):
    def test_the_pack_list_states_every_member_type(self):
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
        # the bundled packs' place: the list states the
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
