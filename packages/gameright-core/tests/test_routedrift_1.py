from routedriftkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.routedrift import check_route_drift
from gameright.core.starter import build_starter
from routedriftkit import DOC_AVAILABLE, run_cli, snapshot
from test_routedrift_2 import RouteDrift_part2  # noqa: F401


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class RouteDriftTests(unittest.TestCase, RouteDrift_part2):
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
