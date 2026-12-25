from statusbulletskit import *  # noqa: F401,F403
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statusbullets import build_brief, parse_completed_work, parse_receipts
from statusbulletskit import CHECKPOINT, CONFIG, RECEIPTS_OTHER, RECEIPTS_WIDGETS, make_tree, packet_section, packet_text


class GatherGapTests:
    def test_missing_packet_is_a_named_gap_not_a_refusal(self):
        tmp, root = make_tree({
            "design/status.yaml": CONFIG,
            "checkpoint.md": CHECKPOINT,
            "receipts-widgets.md": RECEIPTS_WIDGETS,
            "receipts-other.md": RECEIPTS_OTHER,
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any("no packet output" in g for g in brief["gaps"]))
        text = "\n".join(found.lines)
        self.assertIn("gaps:", text)
        # The other sources still stand as material.
        self.assertIn("Landed the sprocket rework", text)

    def test_other_requesters_packet_is_a_named_gap(self):
        tmp, root = make_tree({
            "design/status.yaml": CONFIG,
            "status-packet.json": packet_text(
                [packet_section("acme/widgets")], requester="someone-else"
            ),
            "checkpoint.md": CHECKPOINT,
            "receipts-widgets.md": RECEIPTS_WIDGETS,
            "receipts-other.md": RECEIPTS_OTHER,
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any("someone-else" in g for g in brief["gaps"]))

    def test_missing_receipts_and_blockless_checkpoint_are_gaps(self):
        tmp, root = make_tree({
            "design/status.yaml": CONFIG,
            "status-packet.json": packet_text([
                packet_section("acme/widgets"),
                packet_section("acme/gadgets"),
            ]),
            "checkpoint.md": "# Driver checkpoint\n\nOnly prose.\n",
            "receipts-widgets.md": RECEIPTS_WIDGETS,
            # receipts-other.md absent: a declared source unread.
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any(
            "receipts-other.md" in g and "not a file" in g
            for g in brief["gaps"]
        ))
        self.assertTrue(any(
            "no Completed Work block" in g for g in brief["gaps"]
        ))
        # The failed repo sections are not dressed as complete:
        # the brief names the gaps on its face.
        self.assertIn("gaps:", "\n".join(found.lines))

    def test_failed_packet_section_is_a_gap_for_that_repo(self):
        failed = {
            "repo": "acme/gadgets", "read": "failed",
            "problem": "could not read issues through gh",
        }
        tmp, root = make_tree({
            "design/status.yaml": CONFIG,
            "status-packet.json": packet_text([
                packet_section("acme/widgets"), failed,
            ]),
            "checkpoint.md": CHECKPOINT,
            "receipts-widgets.md": RECEIPTS_WIDGETS,
            "receipts-other.md": RECEIPTS_OTHER,
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any(
            "acme/gadgets" in g and "failed" in g for g in brief["gaps"]
        ))
        gadgets = next(e for e in brief["repos"] if e["repo"] == "acme/gadgets")
        self.assertFalse(any(
            "packet's" in item["source"] for item in gadgets["items"]
        ))

    def test_baseline_section_is_noted_not_dressed_as_complete(self):
        tmp, root = make_tree({
            "design/status.yaml": CONFIG,
            "status-packet.json": packet_text([
                packet_section("acme/widgets", since=None, baseline=True),
                packet_section("acme/gadgets"),
            ]),
            "checkpoint.md": CHECKPOINT,
            "receipts-widgets.md": RECEIPTS_WIDGETS,
            "receipts-other.md": RECEIPTS_OTHER,
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        widgets = next(e for e in brief["repos"] if e["repo"] == "acme/widgets")
        self.assertTrue(any("baseline" in n for n in widgets["notes"]))
        self.assertIn("baseline", "\n".join(found.lines))

    def test_archive_mode_reads_the_newest_packet(self):
        config = CONFIG.replace("mode: rolling", "mode: archive", 1)
        older = packet_text(
            [packet_section("acme/widgets"), packet_section("acme/gadgets")],
            generated="2026-01-15T12:00:00Z",
        )
        tmp, root = make_tree({
            "design/status.yaml": config,
            "status-packets/hub-20260115-120000.json": older,
            "status-packets/hub-20260116-120000.json": packet_text([
                packet_section("acme/widgets"),
                packet_section("acme/gadgets"),
            ]),
            "checkpoint.md": CHECKPOINT,
            "receipts-widgets.md": RECEIPTS_WIDGETS,
            "receipts-other.md": RECEIPTS_OTHER,
        })
        self.addCleanup(tmp.cleanup)
        found, brief = build_brief(root, requester="hub")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(brief["packet"]["path"].endswith("hub-20260116-120000.json"))
