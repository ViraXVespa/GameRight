from statusclaimskit import *  # noqa: F401,F403
import unittest
from gameright.core.statusclaims import (
    compute_section,
    issue_ledger,
    parse_claim_record,
    run_claims_check,
)
from statusclaimskit import AGENT_A, AGENT_B, NOW, claim_body, comment, pr


class LedgerTests(unittest.TestCase):
    def ledger(self, comments, prs=(), number=5):
        return issue_ledger(number, comments, list(prs), NOW)

    def test_an_address_form_claim_holds(self):
        body = (
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status.claims — batch: solo\n"
            "Date: 2026-01-16\n"
        )
        entry = self.ledger(
            [comment(body, "2026-01-16T11:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "held")
        claim = entry["claims"][0]
        self.assertEqual(claim["state"], "standing")
        self.assertEqual(claim["door"], "status")
        self.assertEqual(claim["job"], "claims")
        self.assertEqual(claim["batch"], "solo")
        self.assertEqual(entry["malformed"], [])

    def test_one_live_claim_holds(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-16T11:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "held")
        claim = entry["claims"][0]
        self.assertEqual(claim["state"], "standing")
        self.assertEqual(claim["since"], "2026-01-16T11:00:00Z")
        self.assertEqual(claim["superseded"], 0)

    def test_two_live_claims_collide_and_the_first_stands(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-16T10:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "collision")
        states = {c["agent"]: c["state"] for c in entry["claims"]}
        self.assertEqual(states[AGENT_A], "standing")
        self.assertEqual(states[AGENT_B], "colliding")

    def test_a_claim_lapses_without_activity(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertEqual(entry["claims"][0]["state"], "lapsed")

    def test_the_2h_boundary_is_included(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-16T10:00:00Z")]
        )
        self.assertEqual(entry["verdict"], "held")
        entry = self.ledger(
            [comment(claim_body(), "2026-01-16T09:59:59Z")]
        )
        self.assertEqual(entry["verdict"], "lapsed")

    def test_a_progress_note_keeps_the_claim_live(self):
        entry = self.ledger(
            [
                comment(claim_body(), "2026-01-10T12:00:00Z"),
                comment("Progress: the build is under way.",
                        "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(
            entry["claims"][0]["last_activity"], "2026-01-16T11:00:00Z"
        )

    def test_a_referencing_pr_keeps_the_claim_live(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            prs=[
                pr(7, body="Lands the fix. Closes #5",
                   created="2026-01-11T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
            ],
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["prs"], [7])
        self.assertEqual(
            entry["claims"][0]["last_activity"], "2026-01-16T11:00:00Z"
        )

    def test_an_unrelated_pr_does_not_count(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            prs=[
                pr(7, body="Closes #6", created="2026-01-11T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
                pr(8, body="Closes #55", created="2026-01-11T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
            ],
        )
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertEqual(entry["claims"][0]["prs"], [])

    def test_a_pr_opened_before_the_claim_does_not_count(self):
        entry = self.ledger(
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            prs=[
                pr(7, body="Closes #5", created="2026-01-09T12:00:00Z",
                   updated="2026-01-16T11:00:00Z"),
            ],
        )
        self.assertEqual(entry["verdict"], "lapsed")
        self.assertEqual(entry["claims"][0]["prs"], [])

    def test_a_rival_claim_is_not_activity_for_the_standing_claim(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-14T00:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ]
        )
        # A's window closed on its own block alone (60 hours);
        # B's claim does not revive it, so B stands and there
        # is no collision to name.
        self.assertEqual(entry["verdict"], "held")
        states = {c["agent"]: c["state"] for c in entry["claims"]}
        self.assertEqual(states[AGENT_A], "lapsed")
        self.assertEqual(states[AGENT_B], "standing")

    def test_a_second_claim_after_the_first_lapsed_stands(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-10T12:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][-1]["agent"], AGENT_B)

    def test_supersession_by_the_same_agent(self):
        entry = self.ledger(
            [
                comment(claim_body(row="core — batch: solo"),
                        "2026-01-10T12:00:00Z"),
                comment(claim_body(row="gameright-core — batch: solo"),
                        "2026-01-16T11:00:00Z"),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(len(entry["claims"]), 1)
        claim = entry["claims"][0]
        self.assertEqual(claim["row"], "gameright-core")
        self.assertEqual(claim["since"], "2026-01-10T12:00:00Z")
        self.assertEqual(claim["claimed_at"], "2026-01-16T11:00:00Z")
        self.assertEqual(claim["superseded"], 1)
        self.assertEqual(claim["blocks"], 2)

    def test_a_correction_note_is_activity_not_amendment(self):
        # The #493 shape: a holder's prose note correcting the
        # claim's Row slug. It keeps the claim live as a
        # progress note; the parsed record stands as claimed,
        # because the ledger does not rewrite fields from prose.
        entry = self.ledger(
            [
                comment(claim_body(row="core — batch: solo"),
                        "2026-01-10T12:00:00Z"),
                comment(
                    "Record correction: this issue's claim names "
                    "its Row as `core`; the code-map system is "
                    "`gameright-core`, corrected by this "
                    "superseding note.",
                    "2026-01-16T11:00:00Z",
                ),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["row"], "core")

    def test_a_malformed_attempt_is_named_and_is_activity(self):
        entry = self.ledger(
            [
                comment(claim_body(AGENT_A), "2026-01-10T12:00:00Z"),
                comment(
                    f"/claim\nAgent: {AGENT_B}\nRow: core — batch: solo\n",
                    "2026-01-16T11:00:00Z",
                ),
            ]
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(len(entry["malformed"]), 1)
        self.assertIn("Date", entry["malformed"][0]["defect"])

    def test_a_malformed_only_issue(self):
        entry = self.ledger(
            [
                comment(
                    "/claim\nRow: core — batch: solo\nDate: 2026-01-16\n",
                    "2026-01-16T11:00:00Z",
                )
            ]
        )
        self.assertEqual(entry["verdict"], "malformed")
        self.assertEqual(entry["claims"], [])
        self.assertIn("Agent", entry["malformed"][0]["defect"])

    def test_no_claim_comments_returns_none(self):
        entry = self.ledger(
            [comment("Just a discussion.", "2026-01-16T11:00:00Z")]
        )
        self.assertIsNone(entry)
