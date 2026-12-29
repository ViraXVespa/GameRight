from starterkit import *  # noqa: F401,F403
import tempfile
from pathlib import Path
from gameright.core.starter import build_starter, classify_tree


class RouteGeneration_part2:
    def test_dropped_declaration_reports_left_standing(self):
        # Lay down cloud, then replace the declaration with a
        # plain tree's (the owner's hand edit): the re-render
        # leaves the charter and the route file standing, and
        # reports both by name — never silently orphaned.
        build_starter(self.root, routes=["cloud"])
        with tempfile.TemporaryDirectory() as tmp:
            plain = Path(tmp)
            build_starter(plain)
            plain_routes = (plain / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        (self.root / "documentation/design/routes.yaml").write_text(plain_routes, encoding="utf-8")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["left_standing"], 2)
        named = "\n".join(found.lines)
        self.assertIn("left standing: documentation/protocol/maintenance.md", named)
        self.assertIn("left standing: documentation/protocol/route-cloud.md", named)
        self.assertTrue((self.root / "documentation/protocol/maintenance.md").is_file())
        # The protocol index stays truthful about what stands:
        # both files are indexed, marked as left standing, so
        # the tree still passes its own checks (5/5 above).
        index = (self.root / "documentation/protocol/README.md").read_text(encoding="utf-8")
        self.assertIn("documentation/protocol/maintenance.md", index)
        self.assertIn("left standing", index)

    def test_custom_route_declared_in_the_tree_renders(self):
        # A custom route (and a profile riding it, with facts)
        # declared by hand in design/routes.yaml: the starter
        # takes the file over with --force and renders the
        # route's file from the nearest preset's language, the
        # substitutions stated on its face.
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
            "      persistence: session\n"
            "  profiles:\n"
            "    tablet-reviewer:\n"
            "      route: review-tablet\n"
            "      allow:\n"
            "        - a written review of the change it was handed\n",
            encoding="utf-8",
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "files-differ")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        route_doc = (self.root / "protocol/route-review-tablet.md").read_text(encoding="utf-8")
        self.assertIn("custom vector", route_doc)
        self.assertIn("nearest preset is Web", route_doc)
        self.assertIn("Execution is none", route_doc)
        setup = (self.root / "protocol/agent-tablet-reviewer-setup.md").read_text(encoding="utf-8")
        self.assertIn("a written review of the change it was handed", setup)
        routes, profiles = self._declared()
        self.assertEqual([r.name for r in routes], ["review-tablet"])
        self.assertEqual(profiles[0].route, "review-tablet")

    def test_profile_declaring_a_managed_path_is_refused(self):
        design = self.root / "design"
        design.mkdir()
        (design / "routes.yaml").write_text(
            "version: 1\n"
            "\n"
            "boot:\n"
            "  profiles:\n"
            "    squatter:\n"
            "      route: local\n"
            "      files:\n"
            "        SETUP_NOTES.md: the agent's own notes\n",
            encoding="utf-8",
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "route-file-collision")
        self.assertIn("SETUP_NOTES.md", "\n".join(found.lines))
        self.assertFalse((self.root / "protocol/agent-protocol.md").exists())
