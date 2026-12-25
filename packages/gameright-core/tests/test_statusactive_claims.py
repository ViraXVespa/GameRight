from statusactivekit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, found, mcp, statusactive, statuspacket, statustool
from gameright.core.statusactive import (
    compute_section,
    live_claim,
    parse_claim,
    run_active_check,
)
from statusactivekit import LIVE_CLAIM, NOW, board, claim_body, comment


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
