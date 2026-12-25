"""The Active Work cross-check (issue #493): the §3 claim
grammar and its 2-hour lapse, the section's verdicts in both
directions, the standalone run's refusals and its untouched
watermarks, and the report path's structured section.

Every GitHub read is fixture output injected by patching the
gh seams, as in test_statusreport; windows are pinned by
passing an explicit run instant. No test touches the network.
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

from gameright.core import definitions, found, mcp, statusactive, statuspacket, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from gameright.core.statusactive import (
    compute_section,
    live_claim,
    parse_claim,
    run_active_check,
)
from gameright.core.statuspacket import build_packet

NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


def claim_body(agent="HQ (house desk)", date="2026-01-16", row="core"):
    return (
        f"/claim\nAgent: {agent}\n"
        f"Row: {row} — batch: solo\nDate: {date}\n"
    )


def comment(body, created, author="ViraXVespa"):
    return {
        "author": {"login": author},
        "body": body,
        "createdAt": created,
    }


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number, "title": f"PR {number}", "state": state,
        "createdAt": created, "mergedAt": merged,
    }


class FakeGh:
    """The seams' fixture: issues and PRs by repo for the
    packet's reads, and comment-carrying open issues for the
    claims read (known by its --json field list)."""

    def __init__(self, issues=None, prs=None, comments=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.comments = comments or {}

    def __call__(self, *args):
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if verb == "issue" and "comments" in fields:
            data = self.comments.get(repo, [])
        elif verb == "issue":
            data = self.issues.get(repo, [])
        else:
            data = self.prs.get(repo, [])
        return json.dumps(data)


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }

def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report

## Stall check
Nothing stalled.
"""

CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
  - acme/gadgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
    checkpoint: checkpoint.md
"""


def check_tree(config=CONFIG, checkpoint=CHECKPOINT):
    files = {"design/status.yaml": config}
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    return make_tree(files)


def run_check(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return run_active_check(root, **kwargs)


class ClaimGrammarTests(unittest.TestCase):
    def test_canonical_claim_parses(self):
        parsed = parse_claim(claim_body())
        self.assertEqual(parsed["agent"], "HQ (house desk)")
        self.assertEqual(parsed["date"], "2026-01-16")

    def test_opening_line_must_be_the_claim(self):
        self.assertIsNone(parse_claim("Taking this one.\n/claim\nDate: 2026-01-16\n"))
        self.assertIsNone(parse_claim("Row: core\nDate: 2026-01-16\n"))
        self.assertIsNone(parse_claim(""))
        self.assertIsNone(parse_claim(None))

    def test_a_claim_needs_a_real_date(self):
        self.assertIsNone(parse_claim("/claim\nAgent: A\nRow: core\n"))
        self.assertIsNone(parse_claim("/claim\nDate: 2026-13-40\n"))
        self.assertIsNone(parse_claim("/claim\nDate: last Tuesday\n"))

    def test_agent_is_recorded_not_required(self):
        parsed = parse_claim("/claim\nRow: none — door:docs\nDate: 2026-01-16\n")
        self.assertEqual(parsed["agent"], "")
        self.assertEqual(parsed["date"], "2026-01-16")


class LapseTests(unittest.TestCase):
    def test_fresh_claim_is_live(self):
        comments = [comment(claim_body(), "2026-01-16T11:00:00Z")]
        claim = live_claim(comments, NOW)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["agent"], "HQ (house desk)")
        self.assertEqual(claim["claimed_at"], "2026-01-16T11:00:00Z")

    def test_the_boundary_is_inside_the_window(self):
        # Exactly 2 hours old: the claim has had its 2 hours,
        # not more — it stands. One second past: lapsed.
        at_edge = [comment(claim_body(date="2026-01-16"), "2026-01-16T10:00:00Z")]
        self.assertIsNotNone(live_claim(at_edge, NOW))
        past_edge = [comment(claim_body(date="2026-01-16"), "2026-01-16T09:59:59Z")]
        self.assertIsNone(live_claim(past_edge, NOW))

    def test_a_progress_note_refreshes_the_claim(self):
        comments = [
            comment(claim_body(date="2026-01-13"), "2026-01-13T09:00:00Z"),
            comment("Progress: the fix is half in.", "2026-01-16T10:30:00Z"),
        ]
        claim = live_claim(comments, NOW)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["last_activity"], "2026-01-16T10:30:00Z")

    def test_an_old_note_does_not_hold_the_claim(self):
        comments = [
            comment(claim_body(date="2026-01-13"), "2026-01-13T09:00:00Z"),
            comment("Progress: started.", "2026-01-13T20:00:00Z"),
        ]
        self.assertIsNone(live_claim(comments, NOW))

    def test_the_latest_claim_is_the_standing_one(self):
        comments = [
            comment(claim_body(agent="First", date="2026-01-05"), "2026-01-05T09:00:00Z"),
            comment(claim_body(agent="Second", date="2026-01-16"), "2026-01-16T11:00:00Z"),
        ]
        claim = live_claim(comments, NOW)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["agent"], "Second")

    def test_no_claim_no_life(self):
        comments = [comment("Just a remark.", "2026-01-16T11:00:00Z")]
        self.assertIsNone(live_claim(comments, NOW))
        self.assertIsNone(live_claim([], NOW))
        self.assertIsNone(live_claim(None, NOW))


def board(repo, open_prs=0, claims=(), problem=""):
    return {
        "repo": repo,
        "open_prs": open_prs,
        "live_claims": list(claims) if claims is not None else None,
        "problem": problem,
    }


LIVE_CLAIM = {
    "issue": 7, "agent": "HQ", "date": "2026-01-16",
    "claimed_at": "2026-01-16T09:00:00Z",
    "last_activity": "2026-01-16T09:00:00Z",
}


class SectionTests(unittest.TestCase):
    def test_match_by_open_pr(self):
        section = compute_section(
            ["widgets"], [board("acme/widgets", open_prs=2)], NOW
        )
        self.assertEqual(section["state"], "match")
        self.assertEqual(section["streams"][0]["verdict"], "ok")
        self.assertIn("gh", section["provenance"])
        self.assertIn("2 hours", section["provenance"])

    def test_match_by_live_claim(self):
        section = compute_section(
            ["widgets"], [board("acme/widgets", claims=[LIVE_CLAIM])], NOW
        )
        self.assertEqual(section["state"], "match")
        self.assertEqual(section["streams"][0]["live_claims"], 1)

    def test_named_not_live(self):
        section = compute_section(["widgets"], [board("acme/widgets")], NOW)
        self.assertEqual(section["state"], "mismatch")
        self.assertEqual(section["streams"][0]["verdict"], "named-not-live")
        lines = statusactive.section_lines(section)
        self.assertTrue(any("widgets is named in the block" in ln for ln in lines))

    def test_live_not_named(self):
        section = compute_section(
            [], [board("acme/widgets", open_prs=1)], NOW
        )
        self.assertEqual(section["state"], "mismatch")
        self.assertEqual(section["streams"][0]["verdict"], "live-not-named")
        lines = statusactive.section_lines(section)
        self.assertTrue(any("is not named in the block" in ln for ln in lines))

    def test_named_not_watched(self):
        section = compute_section(
            ["gadgets"], [board("acme/widgets")], NOW
        )
        self.assertEqual(section["state"], "mismatch")
        verdicts = {s["name"]: s["verdict"] for s in section["streams"]}
        self.assertEqual(verdicts["gadgets"], "named-not-watched")
        self.assertEqual(verdicts["widgets"], "quiet")

    def test_idle_is_a_named_state(self):
        section = compute_section([], [board("acme/widgets")], NOW)
        self.assertEqual(section["state"], "idle")
        lines = statusactive.section_lines(section)
        self.assertTrue(any("reads idle" in ln for ln in lines))

    def test_unread_board_is_unknown_never_zero(self):
        section = compute_section(
            ["widgets"],
            [board("acme/widgets", open_prs=None, claims=None,
                   problem="could not read")],
            NOW,
        )
        self.assertEqual(section["state"], "partial")
        self.assertEqual(section["streams"][0]["verdict"], "named-unverified")
        lines = statusactive.section_lines(section)
        self.assertTrue(any("could not be read" in ln for ln in lines))

    def test_unread_claims_with_no_prs_is_unknown(self):
        section = compute_section(
            ["widgets"],
            [board("acme/widgets", open_prs=0, claims=None,
                   problem="comments unread")],
            NOW,
        )
        self.assertEqual(section["streams"][0]["verdict"], "named-unverified")

    def test_unread_claims_with_an_open_pr_is_live(self):
        section = compute_section(
            ["widgets"],
            [board("acme/widgets", open_prs=1, claims=None,
                   problem="comments unread")],
            NOW,
        )
        self.assertEqual(section["streams"][0]["verdict"], "ok")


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
