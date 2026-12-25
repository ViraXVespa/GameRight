from statusbulletskit import *  # noqa: F401,F403
import json
import unittest
from test_statusbullets_gaps import GatherGapTests
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statusbullets import build_brief, parse_completed_work, parse_receipts
from gameright.core.statuspacket import build_packet
from statusbulletskit import NOW2, T0, full_tree, make_tree, packet_section, packet_text


class GatherTests(unittest.TestCase, GatherGapTests):
    def test_full_fixture_carries_every_item_with_its_source(self):
        tmp, root = full_tree()
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(brief["gaps"], [])
        text = "\n".join(found.lines)
        # The packet's lists, grouped per repo, source named.
        self.assertIn("PR #31 merged — PR 31", text)
        self.assertIn("(source: the packet's merged list for acme/widgets)", text)
        self.assertIn("issue #7 closed — Issue 7", text)
        self.assertIn("(source: the packet's closed list for acme/gadgets)", text)
        self.assertIn("issue #9 opened — Issue 9", text)
        # The receipts, attributed by the repo they name.
        widgets = next(e for e in brief["repos"] if e["repo"] == "acme/widgets")
        gadgets = next(e for e in brief["repos"] if e["repo"] == "acme/gadgets")
        self.assertTrue(any(
            "widgets desk shipped" in item["text"] for item in widgets["items"]
        ))
        self.assertTrue(any(
            "gadgets desk landed" in item["text"] for item in gadgets["items"]
        ))
        self.assertTrue(all(
            item["source"].startswith("receipts batch")
            for item in widgets["items"] if "desk" in item["text"]
        ))
        # The checkpoint's block: the watched entry under its
        # repo, the unwatched one in the untied material.
        self.assertTrue(any(
            item["text"] == "Landed the sprocket rework"
            for item in widgets["items"]
        ))
        self.assertTrue(any(
            "sprockets" in item["text"] for item in brief["other"]
        ))
        # The untied receipt stands in the untied material too.
        self.assertTrue(any(
            "naming no watched repo" in item["text"] for item in brief["other"]
        ))
        # An item in no source appears nowhere.
        self.assertNotIn("invented work", text)
        self.assertEqual(found.fields["gaps"], 0)

    def test_gather_is_read_only_and_repeatable(self):
        tmp, root = full_tree()
        self.addCleanup(tmp.cleanup)
        state_path = root / "design" / "status-watermarks.json"
        packet_path = root / "status-packet.json"
        state_before = state_path.read_bytes()
        packet_before = packet_path.read_bytes()
        found1, _ = build_brief(root, requester="hub")
        found2, _ = build_brief(root, requester="hub")
        self.assertEqual(found1.lines, found2.lines)
        self.assertEqual(state_path.read_bytes(), state_before)
        self.assertEqual(packet_path.read_bytes(), packet_before)
        # A packet run after the gathers still opens its
        # window at the seeded watermark: the gather moved
        # nothing.
        gh = mock.Mock(return_value=json.dumps([]))
        with mock.patch.object(found, "_gh", gh), mock.patch.object(
            statuspacket.ghseam, "_gh_on_path", lambda: True
        ), mock.patch.object(
            statustool, "_pypi_read",
            lambda dist: {"latest": statustool.__version__,
                          "versions": [statustool.__version__]},
        ):
            _found, packet = build_packet(root, requester="hub", now=NOW2)
        section = packet["repos"][0]
        self.assertEqual(section["window"]["since"], T0)


    def test_empty_pool_refuses(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "FAIL")
        self.assertIsNone(brief)
        self.assertEqual(found.fields["error"], "no-repos")

    def test_no_declared_sources_still_gathers_the_packet(self):
        config = """\
mode: rolling
repos:
  - acme/widgets
"""
        tmp, root = make_tree({
            "design/status.yaml": config,
            "status-packet.json": packet_text(
                [packet_section("acme/widgets")], requester="default"
            ),
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="default")
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("receipts batches: none declared", text)
        self.assertIn("checkpoint: none configured", text)
