"""The claims ledger's release grammar (issue #681).

The release half of the §3 protocol: a ``/release`` comment
carrying ``Agent:`` / ``Date:`` ends the named agent's hold
at its instant. These tests pin the reading — the release
state and verdict, the hold split at a release, the inert
cases, and the malformed naming — over pure fixtures; the
act that posts the blocks is test_statusclaim's.
"""
from __future__ import annotations

import unittest
from datetime import datetime, timezone

from gameright.core.statusclaims import (
    compute_section,
    issue_ledger,
    parse_release_record,
    section_lines,
)

NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)
A = "Desk A (Marty, Muse for Vira) — account acme"
B = "Desk B (Marty, Muse for Vira) — account acme"


def claim(agent=A, at="2026-01-16T10:00:00Z", date="2026-01-16"):
    return {"body": f"/claim\nAgent: {agent}\n"
                    f"Row: core — batch: solo\nDate: {date}\n",
            "createdAt": at}


def release(agent=A, at="2026-01-16T11:00:00Z", date="2026-01-16"):
    return {"body": f"/release\nAgent: {agent}\nDate: {date}\n",
            "createdAt": at}


def note(at):
    return {"body": "Progress: the work moves.", "createdAt": at}


def ledger(comments, prs=()):
    return issue_ledger(7, list(comments), list(prs), NOW)


def board(entry):
    return {"repo": "acme/widgets", "state": "read",
            "issues": [entry], "error": ""}


class ParseReleaseRecord(unittest.TestCase):
    def test_a_well_formed_release_parses(self):
        record = parse_release_record(release()["body"])
        self.assertEqual(record["agent"], A)
        self.assertEqual(record["date"], "2026-01-16")

    def test_a_claim_comment_is_not_a_release(self):
        self.assertIsNone(parse_release_record(claim()["body"]))

    def test_a_plain_comment_is_not_a_release(self):
        self.assertIsNone(parse_release_record("Just a note."))

    def test_a_missing_agent_line_is_a_named_defect(self):
        record = parse_release_record("/release\nDate: 2026-01-16\n")
        self.assertIn("Agent", record["malformed"])

    def test_an_unreal_date_is_a_named_defect(self):
        record = parse_release_record(
            f"/release\nAgent: {A}\nDate: 2026-02-30\n")
        self.assertIn("not a real date", record["malformed"])


class ReleaseReading(unittest.TestCase):
    def test_a_release_ends_the_hold(self):
        entry = ledger([claim(), release()])
        only = entry["claims"][0]
        self.assertEqual(only["state"], "released")
        self.assertEqual(only["released_at"], "2026-01-16T11:00:00Z")
        self.assertEqual(entry["verdict"], "released")

    def test_another_agents_release_is_inert(self):
        entry = ledger([claim(), release(agent=B)])
        self.assertEqual(entry["claims"][0]["state"], "standing")
        self.assertEqual(entry["verdict"], "held")

    def test_a_release_before_the_claim_is_inert(self):
        entry = ledger([release(at="2026-01-16T09:00:00Z"), claim()])
        self.assertEqual(entry["claims"][0]["state"], "standing")

    def test_a_claim_after_a_release_is_a_new_hold(self):
        entry = ledger([
            claim(at="2026-01-16T06:00:00Z"),
            release(at="2026-01-16T07:00:00Z"),
            claim(at="2026-01-16T11:00:00Z"),
        ])
        only = entry["claims"][0]
        self.assertEqual(only["state"], "standing")
        self.assertEqual(only["since"], "2026-01-16T11:00:00Z")
        self.assertEqual(only["blocks"], 1)
        self.assertEqual(entry["verdict"], "held")

    def test_activity_after_a_release_does_not_revive_it(self):
        entry = ledger([claim(at="2026-01-16T09:00:00Z"),
                        release(at="2026-01-16T10:00:00Z"),
                        note("2026-01-16T11:30:00Z")])
        self.assertEqual(entry["claims"][0]["state"], "released")

    def test_a_lone_release_stands_as_nothing(self):
        # Inert, mechanically: an issue carrying no claim
        # blocks has no ledger entry at all — the release
        # releases nothing and is named nowhere.
        self.assertIsNone(ledger([release()]))

    def test_a_malformed_release_is_named_with_its_kind(self):
        bad = {"body": "/release\nDate: 2026-01-16\n",
               "createdAt": "2026-01-16T11:00:00Z"}
        entry = ledger([claim(), bad])
        self.assertEqual(len(entry["malformed"]), 1)
        self.assertEqual(entry["malformed"][0]["kind"], "release")
        self.assertIn("Agent", entry["malformed"][0]["defect"])
        self.assertEqual(entry["verdict"], "held")


class ReleaseSection(unittest.TestCase):
    def test_the_section_counts_and_names_a_release(self):
        entry = ledger([claim(), release()])
        section = compute_section([board(entry)], NOW)
        self.assertEqual(section["counts"]["released"], 1)
        self.assertEqual(section["state"], "flagged")
        lines = section_lines(section)
        self.assertTrue(any("released" in line for line in lines))
        self.assertTrue(any("/release" in line or "release" in line
                            for line in lines))

    def test_the_malformed_line_names_the_release_opener(self):
        bad = {"body": "/release\nDate: 2026-01-16\n",
               "createdAt": "2026-01-16T11:00:00Z"}
        entry = ledger([bad])
        section = compute_section([board(entry)], NOW)
        lines = section_lines(section)
        self.assertTrue(any("opens with /release" in line
                            for line in lines))


if __name__ == "__main__":
    unittest.main()
