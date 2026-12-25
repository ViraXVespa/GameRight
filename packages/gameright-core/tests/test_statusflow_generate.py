from statusflowkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statusclaims import section_lines_composed
from statusflowkit import clean_gh, flow_tree, run_generate, run_populate


class GenerateTests(unittest.TestCase):
    def populated(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        found_, _staging = run_populate(root, clean_gh())
        self.assertEqual(found_.status, "PASS")
        return root

    def test_generate_composes_the_report_file(self):
        root = self.populated()
        notables = root / "notables.json"
        notables.write_text(
            json.dumps({"repos": {"acme/widgets": ["Shipped the thing"]}}),
            encoding="utf-8",
        )
        found_, text = run_generate(root, notables="notables.json")
        self.assertEqual(found_.status, "PASS")
        report_file = root / "status-flow" / "report-hub.md"
        self.assertTrue(report_file.is_file())
        self.assertEqual(report_file.read_text(encoding="utf-8"), text)
        self.assertIn("Time Since Last Report: 156:00:00", text)
        self.assertIn("PRs Merged - 1", text)
        self.assertIn("~Notable Work~", text)
        self.assertIn("- Shipped the thing", text)
        self.assertIn("Claims check: no claims stand", text)

    def test_generate_moves_no_watermark_and_regenerates(self):
        root = self.populated()
        state_path = root / "design" / "status-watermarks.json"
        before = state_path.read_bytes()
        found_, first = run_generate(root)
        self.assertEqual(found_.status, "PASS")
        found_, second = run_generate(root)
        self.assertEqual(found_.status, "PASS")
        self.assertEqual(first, second)
        self.assertEqual(state_path.read_bytes(), before)

    def test_generate_without_staging_refuses(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        found_, text = run_generate(root)
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["error"], "no-staging")
        self.assertIsNone(text)

    def test_generate_refuses_an_unknown_notables_repo(self):
        root = self.populated()
        notables = root / "notables.json"
        notables.write_text(
            json.dumps({"repos": {"acme/gadgets": ["Nope"]}}),
            encoding="utf-8",
        )
        found_, text = run_generate(root, notables="notables.json")
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["error"], "bad-notables")
        self.assertIsNone(text)
        self.assertFalse((root / "status-flow" / "report-hub.md").exists())


class ComposedClaimsTests(unittest.TestCase):
    def section(self):
        claim = {
            "agent": "Seat A", "row": "status", "batch": "", "door": "",
            "date": "2026-01-15", "since": "2026-01-15T00:00:00Z",
            "claimed_at": "2026-01-15T00:00:00Z",
            "last_activity": "2026-01-16T00:00:00Z",
            "released_at": "", "blocks": 1, "superseded": 0,
            "prs": [], "state": "standing",
        }
        rival = dict(claim, agent="Seat B", state="colliding")
        lapsed = dict(claim, agent="Seat C", state="lapsed")
        return {
            "state": "collision",
            "repos": [{
                "repo": "acme/widgets", "verdict": "read",
                "issues": [
                    {"issue": 7, "verdict": "collision",
                     "claims": [claim, rival], "malformed": []},
                    {"issue": 8, "verdict": "lapsed",
                     "claims": [lapsed],
                     "malformed": [{"at": "2026-01-01T00:00:00Z",
                                    "defect": "its Date: line is bad",
                                    "kind": "claim"}]},
                ],
            }],
            "counts": {"claims": 3, "collisions": 1, "lapsed": 1,
                       "released": 0, "malformed": 1},
            "provenance": "fixture",
        }

    def test_collisions_named_history_counted(self):
        lines = section_lines_composed(self.section())
        joined = "\n".join(lines)
        self.assertIn("widgets #7", joined)
        self.assertIn("Seat A", joined)
        self.assertIn("Seat B", joined)
        # The lapsed claim and the malformed attempt are
        # counted, never enumerated: no agent, no defect text.
        self.assertNotIn("Seat C", joined)
        self.assertNotIn("its Date: line is bad", joined)
        self.assertIn(
            "1 lapsed, 0 released, 1 malformed and "
            "0 unrecorded", joined)
        self.assertIn("claims-check", joined)


class RegistryTests(unittest.TestCase):
    def test_the_flow_commands_are_registered_and_classified(self):
        from gameright.core.registry import load_registry

        registry = load_registry()
        names = {
            (cmd.group, cmd.name) for cmd in registry.commands()
        }
        self.assertIn(("status", "populate"), names)
        self.assertIn(("status", "generate"), names)
        self.assertEqual(mcp.ACCESS["status generate"], "write")
        self.assertTrue(callable(mcp.ACCESS["status populate"]))


if __name__ == "__main__":
    unittest.main()
