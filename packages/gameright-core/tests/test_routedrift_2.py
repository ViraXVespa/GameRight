from routedriftkit import *  # noqa: F401,F403
from gameright.core.routedrift import check_route_drift
from gameright.core.starter import build_starter


class RouteDrift_part2:
    def test_profile_removed_leaves_its_frame_and_setup_doc(self):
        # The setup doc is found by its path family; the frame
        # at .grok/config.toml is found by the claim of origin
        # in its head, and named with its profile.
        import re

        self._lay_down(routes=["local"], agents=["grok-build"])
        routes_yaml = self.root / "documentation/design/routes.yaml"
        text = routes_yaml.read_text(encoding="utf-8")
        text = re.sub(
            r"  profiles:\n(?:    .*\n|      .*\n|        .*\n|          .*\n)+",
            "",
            text,
        )
        self.assertNotIn("grok-build", text)
        routes_yaml.write_text(text, encoding="utf-8")
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        # The frame and the setup doc — and the profile's
        # placed skills (issue #947), found by the claim of
        # origin in their provenance comments.
        from gameright.core.skills import load_skills

        self.assertEqual(found.fields["leftover"], 2 + len(load_skills()))
        named = "\n".join(found.lines)
        self.assertIn(".grok/config.toml carries the frame", named)
        self.assertIn("the grok-build profile", named)
        self.assertIn(
            "documentation/protocol/agent-grok-build-setup.md stands in the tree", named
        )
        self.assertIn(
            ".grok/skills/oversized-files/SKILL.md carries the "
            "skill placement",
            named,
        )

    def test_a_profiles_route_renders_without_a_routes_entry(self):
        # A profile riding a preset renders that preset's route
        # file even when boot.routes does not name it (the
        # starter's rule); the check reads the same effective
        # declaration, so the tree still reads current.
        self._lay_down(agents=["grok-bot"])
        routes_yaml = self.root / "documentation/design/routes.yaml"
        text = routes_yaml.read_text(encoding="utf-8")
        self.assertIn("    cloud:\n", text)
        routes_yaml.write_text(
            text.replace("  routes:\n    cloud:\n", ""), encoding="utf-8"
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["routes"], 1)

    def test_custom_route_tree_is_current(self):
        design = self.root / "design"
        design.mkdir()
        (design / "routes.yaml").write_text(
            "version: 1\n"
            "\n"
            "boot:\n"
            "  agents: AGENTS.md\n"
            "  paths:\n"
            "    default: protocol/work-cycle.md\n"
            "  routes:\n"
            "    review-tablet:\n"
            "      reach: none\n"
            "      code: emit\n"
            "      execution: none\n"
            "      persistence: session\n",
            encoding="utf-8",
        )
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "protocol/route-review-tablet.md", "\n".join(found.lines)
        )
