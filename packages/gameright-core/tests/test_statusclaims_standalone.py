from statusclaimskit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, found, mcp, statusclaims, statuspacket, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from statusclaimskit import AGENT_A, AGENT_B, FakeGh, check_tree, claim_body, comment, patched, run_check


class StandaloneTests(unittest.TestCase):
    def test_a_collision_fails_and_names_both_claimants(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(AGENT_A),
                                    "2026-01-16T10:00:00Z"),
                            comment(claim_body(AGENT_B),
                                    "2026-01-16T11:00:00Z"),
                        ],
                    }
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "collision")
        self.assertEqual(found.fields["collisions"], 1)
        text = "\n".join(found.lines)
        self.assertIn(AGENT_A, text)
        self.assertIn(AGENT_B, text)

    def test_a_lapse_alone_passes_flagged(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(), "2026-01-10T12:00:00Z")
                        ],
                    }
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(found.fields["lapsed"], 1)

    def test_a_clean_ledger_passes_and_writes_nothing(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        state = root / "design" / "status-watermarks.json"
        state.write_text('{"version": 2, "watermarks": {}}\n',
                         encoding="utf-8")
        before = state.read_bytes()
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {
                        "number": 5,
                        "comments": [
                            comment(claim_body(), "2026-01-16T11:00:00Z")
                        ],
                    }
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse((root / "status-packet.json").exists())

    def test_no_claims_anywhere_passes_clean(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(found.fields["claims"], 0)

    def test_an_unread_board_fails_as_partial(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(comments={"acme/gadgets": None})
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "partial")
        self.assertEqual(section["repos"][1]["verdict"], "unverified")

    def test_no_repos_refuses(self):
        tmp, root = check_tree(config="mode: rolling\n")
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")
        self.assertIsNone(section)

    def test_a_bad_config_refuses(self):
        tmp, root = check_tree(
            config="bogus: 1\nrepos:\n  - acme/widgets\n"
        )
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(section)

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "claims-check")
        self.assertFalse(mcp.command_writes(command, {}))
        args = SimpleNamespace(root=str(root), requester="hub", repo=None)
        stream = io.StringIO()
        ctx = Context(command, args, Reporter(stream), registry)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            status, fields = statusclaims.claims_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clean")
