"""The assignment-form board after GR #1729: the claim
gate's hand acts are retired, and the ledger and the
sweep read the journal's claim derivation.

The act cases run `run_claim` end to end against a fake
board behind the `gh` seam (`found._gh`): on an
assignment-form board both the claim and the release
decline with the retirement refusal and write nothing —
no assignment, no comment, no journal append — and the
journal leg is never even opened, the token leg having
retired with the append it authenticated. The ledger
cases judge `statusclaims.issue_ledger_assignment`
directly over standing claims in the journal client's
normalized shape; the sweep cases judge the assignment
reconciliation over the sweep's own fake client. (The
ledger's collision verdict stands in the vocabulary for
the comment form; the derivation holds at most one
claim per issue, so no case here hands the assignment
reader two — that input is unproducible by construction
and is proven at the journal layer instead, in the
signal package's claiming suite.)
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from gameright.core import (
    found,
    statusclaim,
    statusclaimjournal,
    statusclaims,
    statusclaimssweep,
)
from gameright.core.statusclaim import run_claim

NOW = datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)
REPO = "acme/widgets"
ME = "seat-one"
OTHER = "seat-two"
ROW_BODY = "The work itself.\n\nRow (predicted): gameright-core\n"


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeJournal:
    """The journal leg's read seam, in memory:
    standing_claims answers the derivation's rows with
    its span. There is no append on the seam — the
    retired gate's append is gone from the client, and
    a fake that offered one would let a test pass
    against machinery that no longer stands."""

    def __init__(self, claims=()):
        self.claims = [dict(c) for c in claims]
        self.through = max((c["seq"] for c in self.claims), default=0)

    def standing_claims(self):
        span = {
            "derived_through": self.through,
            "standing_claims": len(self.claims),
        }
        return [dict(c) for c in self.claims], span


def standing(agent, at, door="", issue=7, seq=1):
    """One standing claim in the shape
    `statusclaimjournal` normalizes."""
    return {
        "repo": REPO, "issue": issue, "agent": agent,
        "door": door, "at": at, "seq": seq,
    }


class FakeBoard:
    """An in-memory board behind the `gh` seam, carrying
    the assignment field the form stands on."""

    def __init__(self):
        self.issues = {}
        self.posted: list[tuple[int, str]] = []
        self.edits: list[tuple[int, str, str]] = []

    def add_issue(self, number, body="", comments=(), labels=(),
                  state="OPEN", assignees=()):
        self.issues[(REPO, number)] = {
            "body": body, "state": state,
            "comments": [dict(c) for c in comments],
            "labels": [{"name": n} for n in labels],
            "assignees": [{"login": a} for a in assignees],
        }

    def __call__(self, *args):
        if args[0] == "api":
            return json.dumps({"login": "acme"})
        if args[0] == "pr":
            return json.dumps([])
        record = self.issues[(REPO, int(args[2]))]
        action = args[1]
        if action == "view":
            return json.dumps(record)
        if action == "comment":
            body = args[args.index("--body") + 1]
            self.posted.append((int(args[2]), body))
            record["comments"].append(
                {"body": body, "createdAt": stamp(NOW)})
            return "https://example.invalid/comment/1\n"
        if action == "edit":
            if "--add-assignee" in args:
                login = args[args.index("--add-assignee") + 1]
                self.edits.append((int(args[2]), "add", login))
                if {"login": login} not in record["assignees"]:
                    record["assignees"].append({"login": login})
            if "--remove-assignee" in args:
                login = args[args.index("--remove-assignee") + 1]
                self.edits.append((int(args[2]), "remove", login))
                record["assignees"] = [
                    a for a in record["assignees"]
                    if a["login"] != login
                ]
            if "--add-label" in args or "--remove-label" in args:
                raise AssertionError(
                    "no label act stands on an assignment board")
            return ""
        raise AssertionError(f"unhandled gh call: {args}")


def make_root():
    root = Path(tempfile.mkdtemp(prefix="gr1729-"))
    (root / "design").mkdir(parents=True)
    (root / "design" / "status.yaml").write_text(
        f"repos:\n  - {REPO}\nclaims_form: assignment\n"
        "claims_journal:\n  url: http://journal.invalid\n"
        "  actor: gameright\n",
        encoding="utf-8",
    )
    return root


class RetiredActCase(unittest.TestCase):
    def setUp(self):
        self.board = FakeBoard()
        self.root = make_root()
        self.open_journal = mock.Mock(
            side_effect=AssertionError(
                "the retired act never opens the journal leg"))
        for patcher in (
            mock.patch.object(found, "_gh", self.board),
            mock.patch.object(statusclaim, "_gh_on_path", lambda: True),
            mock.patch.object(
                statusclaimjournal, "open_journal", self.open_journal),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def act(self, issue, **kw):
        kw.setdefault("agent", ME)
        return run_claim(self.root, repo=REPO, issue=issue,
                         now=NOW, **kw)

    def assignees(self, issue):
        record = self.board.issues[(REPO, issue)]
        return [a["login"] for a in record["assignees"]]

    def assert_retired(self, run, issue, assignees=()):
        self.assertEqual(run.status, "FAIL", run.lines)
        self.assertEqual(run.fields["error"], "claim-gate-retired")
        self.assertTrue(
            any("programmatic" in line for line in run.lines),
            run.lines,
        )
        # Nothing was written anywhere: no assignment
        # moved, no comment posted, and the journal leg
        # was never opened — no token is consulted by a
        # retired act.
        self.assertEqual(self.assignees(issue), list(assignees))
        self.assertEqual(self.board.posted, [])
        self.assertEqual(self.board.edits, [])
        self.open_journal.assert_not_called()


class RetiredActTests(RetiredActCase):
    def test_a_claim_declines_and_writes_nothing(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="b1")
        self.assert_retired(run, 7)

    def test_a_release_declines_and_writes_nothing(self):
        self.board.add_issue(7, body=ROW_BODY, assignees=["acme"])
        run = self.act(7, release=True)
        self.assert_retired(run, 7, assignees=["acme"])

    def test_no_row_record_changes_nothing(self):
        # The gate is retired, not relocated: an issue
        # whose body carries no Row record gets the same
        # refusal — the door leg retired with the acts.
        self.board.add_issue(9, body="No record stands here.")
        run = self.act(9)
        self.assert_retired(run, 9)


class LedgerTests(unittest.TestCase):
    def entry(self, assignees, claims, comments=()):
        return statusclaims.issue_ledger_assignment(
            7, list(comments), assignees, claims, [], NOW)

    def test_a_standing_hold_reads_standing(self):
        entry = self.entry(
            [{"login": "acme"}],
            [standing(ME, NOW - timedelta(hours=1))],
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["state"], "standing")
        self.assertEqual(entry["claims"][0]["agent"], ME)

    def test_a_hold_stands_on_the_derivation_alone(self):
        # The assignment field corroborates; it does not
        # constitute. A derived hold with no assignment
        # stands — the sweep's missing board half is its
        # own reconciliation, not the hold's defect.
        entry = self.entry(
            [], [standing(ME, NOW - timedelta(hours=1))])
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["state"], "standing")
        self.assertNotIn("assignment_fossil", entry)

    def test_an_assignment_with_no_derived_hold_is_unrecorded(self):
        entry = self.entry([{"login": "acme"}], [])
        self.assertEqual(entry["claims"][0]["state"], "unrecorded")

    def test_fresh_activity_without_a_hold_is_unrecorded(self):
        # The windowed read's scan-bounded state retired
        # with the window (GR #1729): fresh board
        # activity cannot place a holder beyond the
        # derivation, because the derivation has no
        # beyond — the assignment reads unrecorded.
        entry = self.entry(
            [{"login": "acme"}], [],
            comments=[{
                "body": "work is moving",
                "createdAt": stamp(NOW - timedelta(hours=1)),
            }],
        )
        self.assertEqual(entry["claims"][0]["state"], "unrecorded")

    def test_a_dead_hold_under_a_standing_assignment_is_a_fossil(self):
        entry = self.entry(
            [{"login": "acme"}],
            [standing(ME, NOW - timedelta(hours=72))],
        )
        self.assertEqual(entry["claims"][0]["state"], "lapsed")
        self.assertTrue(entry["assignment_fossil"])

    def test_no_assignment_and_no_hold_is_no_entry(self):
        self.assertIsNone(self.entry([], []))


class SweepFakeGh:
    """The sweep's client seam, in memory, carrying the
    assignment acts the assignment form performs."""

    def __init__(self, issues, repo=REPO):
        self.repo = repo
        self.issues = {r["number"]: r for r in issues}
        self.posted: list[tuple[int, str]] = []
        self.removed_labels: list[tuple[int, str]] = []
        self.assigned: list[tuple[int, str]] = []
        self.unassigned: list[tuple[int, str]] = []

    def open_issues(self):
        return [r for r in self.issues.values()
                if r["state"] == "open"]

    def labelled_issues(self, label):
        return [r for r in self.issues.values()
                if label in r["labels"]]

    def assigned_issues(self):
        return [r for r in self.issues.values() if r["assignees"]]

    def issue(self, n):
        return self.issues.get(n)

    def open_prs(self):
        return []

    def comment(self, n, body):
        self.posted.append((n, body))

    def add_label(self, n, label):
        raise AssertionError("the assignment sweep adds no labels")

    def remove_label(self, n, label):
        self.removed_labels.append((n, label))
        self.issues[n]["labels"].remove(label)

    def board_labels(self):
        return ["claimed", "active"]

    def create_label(self, label):
        raise AssertionError("the assignment sweep creates no labels")

    def account_login(self):
        return "acme"

    def assign(self, n, login):
        self.assigned.append((n, login))
        self.issues[n]["assignees"].append({"login": login})

    def unassign(self, n, login):
        self.unassigned.append((n, login))
        self.issues[n]["assignees"] = [
            a for a in self.issues[n]["assignees"]
            if a["login"] != login
        ]


def sweep_issue(number, labels=(), assignees=(), state="open"):
    return {
        "number": number, "state": state, "labels": list(labels),
        "comments": [], "assignees": [{"login": a} for a in assignees],
    }


class AssignmentSweepTests(unittest.TestCase):
    def sweep(self, gh, journal):
        return statusclaimssweep.ClaimsSweep(
            gh, dict(statusclaimssweep.DEFAULTS), NOW,
            form="assignment", journal=journal, repo=REPO,
        ).sweep()

    def test_a_fossil_assignment_and_the_retired_pair_come_off(self):
        gh = SweepFakeGh([
            sweep_issue(7, labels=["claimed", "active"],
                        assignees=["acme"]),
        ])
        journal = FakeJournal(
            [standing(ME, NOW - timedelta(hours=72))])
        results = self.sweep(gh, journal)
        self.assertEqual(gh.unassigned, [(7, "acme")])
        self.assertEqual(
            gh.removed_labels, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])
        self.assertIn("assignment-cleared", results[0][1])

    def test_a_live_hold_keeps_its_assignment_and_gains_a_missing_one(self):
        gh = SweepFakeGh([sweep_issue(7), sweep_issue(8, assignees=["acme"])])
        journal = FakeJournal([
            standing(ME, NOW - timedelta(hours=1), issue=7, seq=1),
            standing(OTHER, NOW - timedelta(hours=1), issue=8, seq=2),
        ])
        self.sweep(gh, journal)
        self.assertEqual(gh.assigned, [(7, "acme")])
        self.assertEqual(gh.unassigned, [])
        self.assertEqual(gh.posted, [])

    def test_an_unrecorded_assignment_is_cleared_even_with_fresh_activity(self):
        # The scan-bounded stay retired with the window:
        # fresh board activity no longer shields an
        # assignment the journal never effected — the
        # derivation is whole, and the sweep clears the
        # unrecorded assignment it names.
        record = sweep_issue(7, assignees=["acme"])
        record["comments"] = [{
            "body": "work is moving",
            "createdAt": stamp(NOW - timedelta(hours=1)),
        }]
        gh = SweepFakeGh([record])
        results = self.sweep(gh, FakeJournal())
        self.assertEqual(gh.unassigned, [(7, "acme")])
        self.assertIn("assignment-cleared", results[0][1])


if __name__ == "__main__":
    unittest.main()
