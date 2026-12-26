from starterkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.found import parse_routes, read_routes
from gameright.core.doclayout import tree_path
from gameright.core.starter import build_starter, classify_tree
from starterkit import DOC_AVAILABLE, snapshot
from test_starter_7 import RouteGeneration_part2  # noqa: F401


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class RouteGenerationTests(unittest.TestCase, RouteGeneration_part2):
    """Issue #557, slice S2: the starter takes the route
    declaration as plan inputs and renders the agent-facing
    files from it — the router table's Recognize column, one
    protocol file per route, per-profile incorporation and
    setup files, and the Refactorer constitution as the
    Cloud route's maintenance charter."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _declared(self):
        data, problem = read_routes(tree_path(self.root, "design/routes.yaml"))
        self.assertEqual(problem, "")
        from gameright.core.routedecl import declared_routes
        return declared_routes(data)

    def test_no_routes_renders_no_route_family_and_no_refactorer(self):
        # The no-route default: today's starter shape minus the
        # absorbed Refactorer fixture — the constitution, its
        # router row, its index row and its gate are all gone,
        # and nothing of the route family stands.
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["routes"], "none")
        self.assertFalse((self.root / "documentation/protocol/refactorer.md").exists())
        self.assertEqual(list((self.root / "protocol").glob("route-*.md")), [])
        self.assertEqual(list((self.root / "protocol").glob("agent-*-setup.md")), [])
        for rel in ("AGENTS.md", "documentation/protocol/README.md",
                    "documentation/design/routes.yaml", "SETUP_NOTES.md"):
            text = (self.root / rel).read_text(encoding="utf-8")
            self.assertNotIn("efactorer", text, rel)
        # The Recognize column stands even with no routes: the
        # table's shape is the demo's, restored whole.
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("| Who is acting | Recognize | Start from |", agents)

    def test_local_renders_its_protocol_and_the_recognize_column(self):
        found = build_starter(self.root, routes=["local"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checks"], "5/5")
        route_doc = (self.root / "documentation/protocol/route-local.md").read_text(encoding="utf-8")
        self.assertIn("The Local route", route_doc)
        self.assertIn("worktree the user opened", route_doc)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("| Who is acting | Recognize | Start from |", agents)
        self.assertIn("You can write the checkout where you run", agents)
        self.assertIn("`documentation/protocol/route-local.md`", agents)
        # Local alone carries no Refactorer fixture.
        self.assertFalse((self.root / "documentation/protocol/refactorer.md").exists())
        routes, profiles = self._declared()
        self.assertEqual([r.name for r in routes], ["local"])
        self.assertEqual(profiles, [])

    def test_cloud_renders_the_charter(self):
        found = build_starter(self.root, routes=["cloud"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "documentation/protocol/refactorer.md").is_file())
        route_doc = (self.root / "documentation/protocol/route-cloud.md").read_text(encoding="utf-8")
        self.assertIn("chartered maintenance role", route_doc)
        self.assertIn("documentation/protocol/refactorer.md", route_doc)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("The Refactorer (size and clutter work only)", agents)
        data, problem = read_routes(self.root / "documentation/design/routes.yaml")
        self.assertEqual(problem, "")
        self.assertIn("refactorer", data["gates"])
        # Cloud solo: no profile, so no setup docs.
        self.assertEqual(list((self.root / "protocol").glob("agent-*-setup.md")), [])

    def test_web_renders_the_emit_language(self):
        found = build_starter(self.root, routes=["web"])
        self.assertEqual(found.status, "PASS", found.lines)
        route_doc = (self.root / "documentation/protocol/route-web.md").read_text(encoding="utf-8")
        self.assertIn('"gates pass", not "proved"', route_doc)
        self.assertIn("cannot access or edit the", route_doc)
        self.assertFalse((self.root / "documentation/protocol/refactorer.md").exists())

    def test_grok_profile_renders_its_files_and_setup_doc(self):
        found = build_starter(self.root, routes=["local"], agents=["grok-build"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["profiles"], "grok-build")
        frame = (self.root / ".grok/config.toml").read_text(encoding="utf-8")
        self.assertIn("frame, not a finished config", frame)
        self.assertIn("What this file is: Grok's project config", frame)
        self.assertIn("owner section", frame)
        setup = (self.root / "documentation/protocol/agent-grok-build-setup.md").read_text(encoding="utf-8")
        self.assertIn("## What it may do without asking", setup)
        self.assertIn("## What it must ask for first", setup)
        self.assertIn("## The first message", setup)
        self.assertIn("`.grok/config.toml`", setup)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("The grok-build agent (Local)", agents)
        # The declaration the tree carries is the declaration
        # the generation rendered from: the profile's facts
        # round-trip through the reader.
        _routes, profiles = self._declared()
        self.assertEqual(len(profiles), 1)
        profile = profiles[0]
        self.assertEqual(profile.name, "grok-build")
        self.assertEqual(profile.route, "local")
        self.assertEqual(
            profile.files,
            ((".grok/config.toml",
              "Grok's project config: the MCP server declaration "
              "and the permission allowlist Grok loads when the "
              "folder is trusted"),),
        )
        self.assertIn("a design decision", profile.ask)
        self.assertTrue(profile.boot.startswith("The user's first message"))

    def test_a_profiles_route_is_declared_with_it(self):
        # --agent alone: the profile's route joins the declared
        # routes, and its route file renders too.
        found = build_starter(self.root, agents=["grok-bot"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["routes"], "cloud")
        self.assertTrue((self.root / "documentation/protocol/route-cloud.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/refactorer.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/agent-grok-bot-setup.md").is_file())

    def test_routed_rerun_is_idempotent(self):
        build_starter(self.root, routes=["local"], agents=["grok-build"])
        before = snapshot(self.root)
        found = build_starter(self.root, routes=["local"], agents=["grok-build"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)
        self.assertEqual(snapshot(self.root), before)
