from routedriftkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.cisetup import build_ci, detect_surfaces
from gameright.core.routedrift import check_route_drift
from gameright.core.starter import build_starter
from routedriftkit import DOC_AVAILABLE


class NoDeclarationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_empty_tree_is_a_plain_statement_not_a_pass(self):
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["declared"], False)
        self.assertIn("no design/routes.yaml", "\n".join(found.lines))
        self.assertIn("Nothing was judged", "\n".join(found.lines))

    @unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
    def test_plain_lay_down_declares_nothing(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["declared"], False)
        self.assertIn("carries no routes", "\n".join(found.lines))

    def test_route_file_standing_without_a_declaration_is_a_leftover(self):
        protocol = self.root / "protocol"
        protocol.mkdir()
        (protocol / "route-local.md").write_text(
            "# Route: Local\n", encoding="utf-8"
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "route-surface-leftover")
        self.assertEqual(found.fields["leftover"], 1)
        self.assertIn(
            "protocol/route-local.md stands in the tree",
            "\n".join(found.lines),
        )

    def test_refused_declaration_is_a_plain_words_fail(self):
        design = self.root / "design"
        design.mkdir()
        (design / "routes.yaml").write_text(
            "version: 1\n"
            "\n"
            "boot:\n"
            "  profiles:\n"
            "    lost:\n"
            "      route: nowhere\n",
            encoding="utf-8",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "routes-declaration")
        self.assertIn("nowhere", "\n".join(found.lines))


class RouteCiSurfaceTests(unittest.TestCase):
    """The route set joins `setup ci`'s generated-surface
    family: a tree declaring routes earns a `routes` surface
    whose job runs the drift check; a tree without a route
    declaration earns none."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _routes_yaml(self, boot_extra: str):
        design = self.root / "design"
        design.mkdir(parents=True, exist_ok=True)
        (design / "routes.yaml").write_text(
            "version: 1\n\nboot:\n  agents: AGENTS.md\n  paths:\n"
            "    default: documentation/protocol/work-cycle.md\n" + boot_extra,
            encoding="utf-8",
        )

    def test_declared_routes_earn_the_surface_and_the_job(self):
        self._routes_yaml("  routes:\n    local:\n")
        surfaces, problems = detect_surfaces(self.root)
        self.assertEqual(problems, [])
        self.assertIn("routes", surfaces)
        found = build_ci(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        workflow = (self.root / ".github/workflows/gameright.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("gameright setup starter --check --root .", workflow)
        self.assertIn("routes: route drift check", "\n".join(found.lines))

    def test_no_route_declaration_earns_no_surface(self):
        self._routes_yaml("")
        surfaces, problems = detect_surfaces(self.root)
        self.assertEqual(problems, [])
        self.assertNotIn("routes", surfaces)

    def test_refused_declaration_earns_no_surface_and_no_problem(self):
        # The refusal is the drift check's to give when it
        # runs; CI generation stands on the doors and caps
        # declarations, as it did before the route set joined.
        self._routes_yaml("  profiles:\n    lost:\n      route: nowhere\n")
        surfaces, problems = detect_surfaces(self.root)
        self.assertEqual(problems, [])
        self.assertNotIn("routes", surfaces)


if __name__ == "__main__":
    unittest.main()
