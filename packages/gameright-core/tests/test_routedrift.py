"""``gameright setup starter --check`` tests: the route drift
check (issue #557, slice S3).

The check re-derives what the starter would render for a
tree's declared routes and profiles and compares it against
what stands on disk, naming each generated route surface
current, drifted, missing or leftover. The fixtures are real
starter lay-downs (so the renders under comparison are the
starter's own), edited by hand per test; the lay-down tests
skip without the doc toolset, the same house pattern as
test_starter's.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli
from gameright.core.cisetup import build_ci, detect_surfaces
from gameright.core.routedrift import check_route_drift
from gameright.core.registry import load_registry
from gameright.core.starter import build_starter

COMMAND_IDS = {c.id for c in load_registry().commands()}
DOC_AVAILABLE = {"doc roadmap", "doc task"} <= COMMAND_IDS


def run_cli(argv: list[str]) -> tuple[int, list[str]]:
    stream = io.StringIO()
    with tempfile.TemporaryDirectory() as logs:
        code = cli.main(argv, stream=stream, log_root=Path(logs))
    return code, stream.getvalue().splitlines()


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class RouteDriftTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _lay_down(self, **kwargs):
        found = build_starter(self.root, **kwargs)
        self.assertEqual(found.status, "PASS", found.lines)
        return found

    def _edit(self, rel: str, old: str, new: str):
        path = self.root / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, rel)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_clean_laid_down_tree_is_current(self):
        self._lay_down(routes=["local", "cloud"], agents=["grok-build"])
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["routes"], 2)
        self.assertEqual(found.fields["profiles"], 1)
        self.assertEqual(found.fields["drifted"], 0)
        self.assertEqual(found.fields["missing"], 0)
        self.assertEqual(found.fields["leftover"], 0)
        # Six surfaces: the AGENTS.md section, two route files,
        # the setup doc, the frame, the charter — plus the
        # grok-build profile's placed skills (issue #947):
        # every bundled skill serves its local route, so one
        # placement per bundled skill stands current too.
        from gameright.core.skills import load_skills

        self.assertEqual(found.fields["current"], 6 + len(load_skills()))
        named = "\n".join(found.lines)
        self.assertIn("documentation/protocol/route-local.md", named)
        self.assertIn("documentation/protocol/refactorer.md", named)
        self.assertIn(".grok/config.toml", named)

    def test_check_via_the_cli_writes_nothing(self):
        self._lay_down(routes=["local"], agents=["grok-build"])
        before = snapshot(self.root)
        code, lines = run_cli(
            ["setup", "starter", "--check", "--root", str(self.root)]
        )
        self.assertEqual(code, 0, lines)
        result = [line for line in lines if line.startswith("RESULT")][-1]
        self.assertTrue(result.startswith("RESULT PASS"), result)
        self.assertIn("drifted=0", result)
        self.assertEqual(snapshot(self.root), before)

    def test_hand_edit_inside_the_marked_section_is_drift(self):
        # The AGENTS.md starter section is the marked section:
        # an edit to a router row inside its markers is drift,
        # named against the section.
        self._lay_down(routes=["local"])
        self._edit(
            "AGENTS.md",
            "You can write the checkout where you run",
            "You can write wherever you like",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "route-surface-stale")
        self.assertEqual(found.fields["drifted"], 1)
        named = "\n".join(found.lines)
        self.assertIn("AGENTS.md", named)
        self.assertIn("stands but the declaration renders no such row", named)

    def test_hand_edit_outside_the_marked_section_is_not_route_drift(self):
        # The owner's own prose outside the starter markers is
        # not a generated route surface; the check does not
        # judge it.
        self._lay_down(routes=["local"])
        agents = self.root / "AGENTS.md"
        agents.write_text(
            agents.read_text(encoding="utf-8")
            + "\nThe owner's own closing note.\n",
            encoding="utf-8",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_edited_route_file_is_drift(self):
        self._lay_down(routes=["local"])
        self._edit(
            "documentation/protocol/route-local.md",
            "Never work on the main branch",
            "Work on the main branch whenever",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["drifted"], 1)
        self.assertIn(
            "documentation/protocol/route-local.md differs", "\n".join(found.lines)
        )

    def test_filled_owner_section_stays_current(self):
        # The frame's owner section is the project's to fill:
        # a body written there is not drift.
        self._lay_down(routes=["local"], agents=["grok-build"])
        frame = self.root / ".grok/config.toml"
        text = frame.read_text(encoding="utf-8")
        head, _marker, _tail = text.partition(
            "# --- owner section: the agent-specific body ---"
        )
        frame.write_text(
            head
            + "# --- owner section: the agent-specific body ---\n"
            + '# [mcp_servers.gameright]\n# command = "gameright"\n',
            encoding="utf-8",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_crlf_saved_frame_head_stays_current(self):
        # The frame is a human-edited surface: a save in CRLF
        # form (a Windows editor's default) changes no facts,
        # so the head reads current in either line-ending form
        # (issue #946's W1 witness).
        self._lay_down(routes=["local"], agents=["grok-build"])
        frame = self.root / ".grok/config.toml"
        standing = frame.read_bytes()
        frame.write_bytes(standing.replace(b"\n", b"\r\n"))
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_edited_facts_head_is_drift(self):
        self._lay_down(routes=["local"], agents=["grok-build"])
        self._edit(
            ".grok/config.toml",
            "What this file is: Grok's project config",
            "What this file is: something else entirely",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["drifted"], 1)
        self.assertIn("facts head differs", "\n".join(found.lines))

    def test_frame_without_its_marker_is_drift(self):
        self._lay_down(routes=["local"], agents=["grok-build"])
        frame = self.root / ".grok/config.toml"
        frame.write_text(
            "# The owner's own config now; the frame is gone.\n",
            encoding="utf-8",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["drifted"], 1)
        self.assertIn("no owner-section marker", "\n".join(found.lines))

    def test_deleted_rendered_file_is_missing(self):
        self._lay_down(routes=["local", "cloud"], agents=["grok-build"])
        (self.root / "documentation/protocol/route-local.md").unlink()
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "route-surface-missing")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn(
            "No file at documentation/protocol/route-local.md", "\n".join(found.lines)
        )

    def test_route_removed_from_the_declaration_leaves_leftovers(self):
        self._lay_down(routes=["local", "cloud"])
        self._edit(
            "documentation/design/routes.yaml",
            "  routes:\n    local:\n    cloud:\n",
            "  routes:\n    local:\n",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["leftover"], 2)
        named = "\n".join(found.lines)
        self.assertIn("documentation/protocol/route-cloud.md stands in the tree", named)
        self.assertIn("documentation/protocol/refactorer.md stands in the tree", named)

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
