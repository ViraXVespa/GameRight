from statusclaimskit import *  # noqa: F401,F403
import unittest
from gameright.core.statusclaims import (
    compute_section,
    issue_ledger,
    parse_claim_record,
    run_claims_check,
)
from statusclaimskit import AGENT_A, claim_body


class GrammarTests(unittest.TestCase):
    def test_a_full_claim_parses(self):
        parsed = parse_claim_record(claim_body())
        self.assertEqual(parsed["agent"], AGENT_A)
        self.assertEqual(parsed["row"], "core")
        self.assertEqual(parsed["batch"], "solo")
        self.assertEqual(parsed["door"], "")
        self.assertEqual(parsed["date"], "2026-01-16")

    def test_the_door_form_parses(self):
        parsed = parse_claim_record(
            claim_body(row="none — door:docs")
        )
        self.assertEqual(parsed["row"], "none")
        self.assertEqual(parsed["door"], "docs")
        self.assertEqual(parsed["batch"], "")

    def test_an_address_form_claim_parses(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status — batch: solo\n"
            "Date: 2026-01-16\n"
        )
        self.assertNotIn("malformed", parsed)
        self.assertEqual(parsed["door"], "status")
        self.assertEqual(parsed["job"], "")
        self.assertEqual(parsed["batch"], "solo")
        self.assertEqual(parsed["row"], "none")

    def test_an_address_door_job_parses_the_door(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status.claims — batch: solo\n"
            "Date: 2026-01-16\n"
        )
        self.assertEqual(parsed["door"], "status")
        self.assertEqual(parsed["job"], "claims")
        self.assertEqual(parsed["batch"], "solo")

    def test_an_address_exception_is_not_a_door(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: programme\nDate: 2026-01-16\n"
        )
        self.assertEqual(parsed["exception"], "programme")
        self.assertEqual(parsed["door"], "")
        self.assertEqual(parsed["row"], "none")

    def test_address_and_row_must_name_the_same_claim(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status — batch: solo\n"
            "Row: none — door:status\n"
            "Date: 2026-01-16\n"
        )
        self.assertIn("same claim", parsed["malformed"])

    def test_agreeing_address_and_row_parse(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\n"
            "Address: status\n"
            "Row: none — door:status\n"
            "Date: 2026-01-16\n"
        )
        self.assertEqual(parsed["door"], "status")
        self.assertEqual(parsed["batch"], "")

    def test_a_supplied_door_set_rejects_a_task_group_name(self):
        parsed = parse_claim_record(
            claim_body(row="none — door:claims"),
            doors={"status"},
        )
        self.assertIn("design/routes.yaml", parsed["malformed"])
        self.assertIn("task-group", parsed["malformed"])

    def test_a_supplied_door_set_accepts_a_named_door(self):
        parsed = parse_claim_record(
            claim_body(row="none — door:status"),
            doors={"status"},
        )
        self.assertEqual(parsed["door"], "status")

    def test_the_reader_keeps_a_historical_door_token(self):
        # No door set: a past claim stays a claim. The
        # claim act is what refuses a new one.
        parsed = parse_claim_record(
            claim_body(row="none — door:claims")
        )
        self.assertEqual(parsed["door"], "claims")
        self.assertNotIn("malformed", parsed)

    def test_a_row_without_a_batch_parses(self):
        parsed = parse_claim_record(claim_body(row="gameright-core"))
        self.assertEqual(parsed["row"], "gameright-core")
        self.assertEqual(parsed["batch"], "")

    def test_a_missing_agent_is_malformed(self):
        parsed = parse_claim_record(
            "/claim\nRow: core — batch: solo\nDate: 2026-01-16\n"
        )
        self.assertIn("Agent", parsed["malformed"])

    def test_an_empty_agent_is_malformed(self):
        parsed = parse_claim_record(
            "/claim\nAgent: \nRow: core — batch: solo\nDate: 2026-01-16\n"
        )
        self.assertIn("Agent", parsed["malformed"])

    def test_a_missing_row_is_malformed(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\nDate: 2026-01-16\n"
        )
        self.assertIn("Row", parsed["malformed"])

    def test_a_missing_date_is_malformed(self):
        parsed = parse_claim_record(
            f"/claim\nAgent: {AGENT_A}\nRow: core — batch: solo\n"
        )
        self.assertIn("Date", parsed["malformed"])

    def test_an_unreal_date_is_malformed(self):
        parsed = parse_claim_record(claim_body(date="2026-02-30"))
        self.assertIn("Date", parsed["malformed"])

    def test_a_misshapen_date_is_malformed(self):
        parsed = parse_claim_record(claim_body(date="Jan 16 2026"))
        self.assertIn("Date", parsed["malformed"])

    def test_a_door_form_naming_no_door_is_malformed(self):
        parsed = parse_claim_record(claim_body(row="none — door:"))
        self.assertIn("door", parsed["malformed"])

    def test_a_plain_comment_is_not_a_claim(self):
        self.assertIsNone(parse_claim_record("Working on this now."))

    def test_a_claim_must_open_the_comment(self):
        body = "Quoting the format:\n" + claim_body()
        self.assertIsNone(parse_claim_record(body))
