"""``gameright status bullets-gather`` (issue #665): the
bullets' raw material, assembled from the window's sources.

The gather reads files only — the last packet run's output,
the declared receipts batches, the checkpoint — so most
fixtures are plain trees with a hand-written packet. The
one test that runs a packet (to prove the gather left the
watermarks where they stood) injects its GitHub reads by
patching the modules' gh seams, the status family's
established test pattern.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core import statusbullets
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusbullets import build_brief, parse_completed_work, parse_receipts
from gameright.core.statuspacket import build_packet

T0 = "2026-01-10T00:00:00Z"  # the seeded watermark
T1 = "2026-01-16T12:00:00Z"  # the packet run's instant
NOW2 = datetime(2026, 1, 20, 12, 0, 0, tzinfo=timezone.utc)

ROADMAP = """\
mode: milestones
milestones:
  M1: First leg

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: planned
"""

CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
    checkpoint: checkpoint.md
    receipts:
      - receipts-widgets.md
      - receipts-other.md
checkouts:
  acme/widgets: checkout
"""

CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report

## Completed Work (machine-lifted — gameright status bullets-gather)
- widgets - Landed the sprocket rework
- sprockets - Shipped the sprocket catalogue

## Stall check
Nothing stalled.
"""

RECEIPTS_WIDGETS = """\
The widgets desk shipped the sprocket rework — PR #31 merged
and issue #7 closed, both verified on the board.

A second widgets note: the gadget bridge held.
"""

RECEIPTS_OTHER = """\
The gadgets desk landed the polishing pass (PR #12 merged).

A note naming no watched repo at all.
"""


def packet_section(repo, since=T0, until=T1, baseline=False):
    return {
        "repo": repo,
        "read": "ok",
        "window": {"since": since, "until": until, "baseline": baseline},
        "issues": {
            "new": [{"number": 9, "title": "Issue 9"}],
            "closed": [{"number": 7, "title": "Issue 7"}],
            "new_count": 1,
            "closed_count": 1,
            "remaining_open": 3,
        },
        "prs": {
            "merged": [{"number": 31, "title": "PR 31"}],
            "open": [],
            "merged_count": 1,
            "open_count": 0,
        },
    }


def packet_text(sections, requester="hub", generated=T1):
    return json.dumps({
        "kind": statuspacket.PACKET_KIND,
        "version": statuspacket.PACKET_VERSION,
        "requester": requester,
        "mode": "rolling",
        "generated_at": generated,
        "clocks": {},
        "repos": sections,
    })


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def full_tree():
    return make_tree({
        "design/status.yaml": CONFIG,
        "design/status-watermarks.json": json.dumps(
            {"version": 2, "watermarks": {"hub": {
                "acme/widgets": T0, "acme/gadgets": T0}}}
        ),
        "status-packet.json": packet_text([
            packet_section("acme/widgets"),
            packet_section("acme/gadgets"),
        ]),
        "checkpoint.md": CHECKPOINT,
        "receipts-widgets.md": RECEIPTS_WIDGETS,
        "receipts-other.md": RECEIPTS_OTHER,
        "checkout/design/roadmap.yaml": ROADMAP,
    })


class ParseTests(unittest.TestCase):
    def test_completed_work_lifts_only_its_block(self):
        entries, problem = parse_completed_work(CHECKPOINT)
        self.assertEqual(problem, "")
        self.assertEqual(entries, [
            ("widgets", "Landed the sprocket rework"),
            ("sprockets", "Shipped the sprocket catalogue"),
        ])

    def test_completed_work_absent_block_is_a_problem(self):
        entries, problem = parse_completed_work("# Checkpoint\n\nProse.\n")
        self.assertEqual(entries, [])
        self.assertIn("no Completed Work block", problem)

    def test_completed_work_malformed_line_is_a_problem(self):
        text = (
            "## Completed Work (machine-lifted — x)\n"
            "not an entry\n"
        )
        entries, problem = parse_completed_work(text)
        self.assertEqual(entries, [])
        self.assertIn("not an entry", problem)

    def test_completed_work_empty_block_is_a_problem(self):
        text = "## Completed Work (machine-lifted — x)\n\n## Next\n"
        entries, problem = parse_completed_work(text)
        self.assertEqual(entries, [])
        self.assertIn("names no entries", problem)

    def test_receipts_paragraphs(self):
        items = parse_receipts(RECEIPTS_WIDGETS)
        self.assertEqual(len(items), 2)
        self.assertTrue(items[0].startswith("The widgets desk shipped"))
        # A heading-only block is furniture, not a receipt.
        items = parse_receipts("# Desk receipts\n\nA real receipt.\n")
        self.assertEqual(items, ["A real receipt."])
        # Multi-line paragraphs collapse to one line.
        items = parse_receipts("line one\nline two\n")
        self.assertEqual(items, ["line one line two"])


class GatherTests(unittest.TestCase):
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


class ConfigTests(unittest.TestCase):
    def test_receipts_layer_like_claims(self):
        tmp, root = make_tree({
            "design/status.yaml": """\
receipts:
  - top-batch.md
requesters:
  hub:
    repos:
      - acme/widgets
    receipts:
      - hub-batch.md
  plain:
    repos:
      - acme/widgets
""",
        })
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        hub = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(hub.receipts, ["hub-batch.md"])
        plain = statuspacket.resolve_watch(config, "plain", None, "")
        self.assertEqual(plain.receipts, ["top-batch.md"])

    def test_receipts_bad_shape_is_a_plain_words_problem(self):
        tmp, root = make_tree({
            "design/status.yaml": "receipts: just-a-string\n",
        })
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(any("receipts" in p for p in problems))


class HandlerAndMcpTests(unittest.TestCase):
    def test_handler_dispatch(self):
        tmp, root = full_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "bullets-gather")
        args = SimpleNamespace(root=str(root), requester="hub", repo=[])
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusbullets.bullets_gather(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["items"], 12)
        self.assertTrue(any("draft brief" in line for line in out.buffered))

    def test_mcp_classification_is_read(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "bullets-gather")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
