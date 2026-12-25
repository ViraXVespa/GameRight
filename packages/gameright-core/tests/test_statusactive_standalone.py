from statusactivekit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, found, mcp, statusactive, statuspacket, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from gameright.core.statuspacket import build_packet
from statusactivekit import CONFIG, FakeGh, NOW, check_tree, claim_body, comment, issue, make_tree, patched, pr, run_check


class StandaloneTests(unittest.TestCase):
    def test_match_passes_and_writes_nothing(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(prs={"acme/widgets": [pr(10)]})
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "match")
        # No packet, no state: the watermark file was never
        # even created, and no packet output stands.
        self.assertFalse((root / "design" / "status-watermarks.json").exists())
        self.assertFalse((root / "status-packet.json").exists())

    def test_named_not_live_fails(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "mismatch")
        self.assertEqual(found.fields["problems"], 1)
        self.assertTrue(
            any("widgets is named in the block" in ln for ln in found.lines)
        )

    def test_live_claim_carries_the_named_stream(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {**issue(7), "comments": [
                        comment(claim_body(), "2026-01-16T11:00:00Z")
                    ]}
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        stream = section["streams"][0]
        self.assertEqual(stream["live_claims"], 1)
        self.assertEqual(stream["claims"][0]["issue"], 7)

    def test_lapsed_claim_does_not_carry(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            comments={
                "acme/widgets": [
                    {**issue(7), "comments": [
                        comment(claim_body(date="2026-01-12"),
                                "2026-01-12T09:00:00Z")
                    ]}
                ]
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["streams"][0]["verdict"], "named-not-live")

    def test_live_not_named_fails(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            prs={"acme/widgets": [pr(10)], "acme/gadgets": [pr(20)]}
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        verdicts = {s["name"]: s["verdict"] for s in section["streams"]}
        self.assertEqual(verdicts["gadgets"], "live-not-named")

    def test_no_checkpoint_configured_refuses(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-checkpoint")
        self.assertIsNone(section)

    def test_missing_block_refuses_before_any_read(self):
        tmp, root = check_tree(checkpoint="# Checkpoint\n\nNo block here.\n")
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIsNone(section)

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "active-check")
        self.assertFalse(mcp.command_writes(command, {}))
        args = SimpleNamespace(root=str(root), requester="hub", repo=None)
        stream = io.StringIO()
        ctx = Context(command, args, Reporter(stream), registry)
        gh_patch, path_patch, pypi_patch = patched(FakeGh(prs={"acme/widgets": [pr(10)]}))
        with gh_patch, path_patch, pypi_patch:
            status, fields = statusactive.active_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "match")


class PacketSectionTests(unittest.TestCase):
    def test_plain_packet_carries_no_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(root, requester="hub", now=NOW)
        self.assertNotIn("active_work", packet)

    def test_packet_with_entries_carries_the_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(prs={"acme/widgets": [pr(10)]})
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(
                root, requester="hub", now=NOW,
                active_work=[("widgets", "Wiring the status report")],
            )
        section = packet["active_work"]
        self.assertEqual(section["state"], "match")
        self.assertEqual(section["named"], ["widgets"])
        verdicts = {s["name"]: s["verdict"] for s in section["streams"]}
        self.assertEqual(verdicts["widgets"], "ok")
        self.assertEqual(verdicts["gadgets"], "quiet")


if __name__ == "__main__":
    unittest.main()
