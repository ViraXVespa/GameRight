"""The claim acts on an assignment-form board (issue
#1460): the assignment field carries THAT an issue is
held, the journal's claim events carry WHO, and no
comment or label act stands anywhere in the loop.

Every case runs against a fake board behind the `gh`
seam (`found._gh`) and a fake journal behind the
`statusclaimjournal.open_journal` seam, so no test
touches a live board or a live journal. The ledger
cases judge `statusclaims.issue_ledger_assignment`
directly; the sweep cases judge the assignment
reconciliation over the sweep's own fake client.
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
    statusclaimtext,
)
from gameright.core.statusclaim import run_claim

NOW = datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)
REPO = "acme/widgets"
ME = "seat-one"
OTHER = "seat-two"
ROW_BODY = "The work itself.\n\nRow (predicted): gameright-core\n"
DOOR_BODY = "Triage.\n\nRow: none — door:docs\n"


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeJournal:
    """The journal leg's seam, in memory: append_claim
    records a normalized claim event; claim_events
    answers the whole set with its span."""

    def __init__(self, events=()):
        self.events = [dict(e) for e in events]
        self.seq = max((e["seq"] for e in self.events), default=0)

    def append_claim(self, *, kind, repo, issue, agent, row,
                     batch, door, moment):
        self.seq += 1
        self.events.append({
            "repo": repo, "issue": issue, "agent": agent,
            "row": row, "batch": batch, "door": door,
            "kind": kind, "at": moment, "seq": self.seq,
        })
        return {"seq": self.seq}

    def claim_events(self, scan=None):
        span = {
            "from_seq": 1,
            "latest": self.seq,
            "scanned": len(self.events),
            "claim_events": len(self.events),
        }
        return [dict(e) for e in self.events], span


def taken(agent, at, row="gameright-core", batch="b1", door="",
          issue=7, seq=1):
    return {
        "repo": REPO, "issue": issue, "agent": agent, "row": row,
        "batch": batch, "door": door, "kind": "claim.taken",
        "at": at, "seq": seq,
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


def make_root(extra=""):
    root = Path(tempfile.mkdtemp(prefix="gr1460-"))
    (root / "design").mkdir(parents=True)
    (root / "design" / "status.yaml").write_text(
        f"repos:\n  - {REPO}\nclaims_form: assignment\n"
        "claims_journal:\n  url: http://journal.invalid\n"
        f"  actor: gameright\n{extra}",
        encoding="utf-8",
    )
    return root


class AssignmentActCase(unittest.TestCase):
    def setUp(self):
        self.board = FakeBoard()
        self.journal = FakeJournal()
        self.root = make_root()
        for patcher in (
            mock.patch.object(found, "_gh", self.board),
            mock.patch.object(statusclaim, "_gh_on_path", lambda: True),
            mock.patch.object(
                statusclaimjournal, "open_journal",
                lambda cfg: self.journal,
            ),
            mock.patch.object(
                statusclaimtext, "declared_doors",
                return_value=({"docs", "status"}, ""),
            ),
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


class ClaimActTests(AssignmentActCase):
    def test_a_claim_assigns_and_journals_and_posts_nothing(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="b1")
        self.assertEqual(run.status, "PASS", run.lines)
        self.assertEqual(self.assignees(7), ["acme"])
        self.assertEqual(self.board.posted, [])
        self.assertEqual(len(self.journal.events), 1)
        event = self.journal.events[0]
        self.assertEqual(event["kind"], "claim.taken")
        self.assertEqual(event["agent"], ME)
        self.assertEqual(event["row"], "gameright-core")
        self.assertEqual(event["batch"], "b1")

    def test_a_door_keyed_claim_journals_the_door(self):
        self.board.add_issue(8, body=DOOR_BODY)
        run = self.act(8)
        self.assertEqual(run.status, "PASS", run.lines)
        self.assertEqual(self.journal.events[0]["door"], "docs")
        self.assertEqual(self.journal.events[0]["row"], "")

    def test_a_task_group_door_journals_nothing(self):
        self.board.add_issue(
            8, body="Triage.\n\nRow: none — door:claims\n")
        with mock.patch.object(
            statusclaimtext, "declared_doors",
            return_value=({"status"}, ""),
        ):
            run = self.act(8)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.journal.events, [])
        self.assertEqual(self.assignees(8), [])
        self.assertEqual(self.board.posted, [])

    def test_a_claim_over_another_live_hold_refuses(self):
        self.board.add_issue(7, body=ROW_BODY, assignees=["acme"])
        self.journal = FakeJournal(
            [taken(OTHER, NOW - timedelta(hours=1))])
        run = self.act(7, batch="b1")
        self.assertEqual(run.status, "FAIL")
        self.assertEqual(run.fields["error"], "held-by-another")
        self.assertEqual(len(self.journal.events), 1)

    def test_ones_own_live_claim_completes_without_a_second_event(self):
        self.board.add_issue(7, body=ROW_BODY, assignees=["acme"])
        self.journal = FakeJournal(
            [taken(ME, NOW - timedelta(hours=1))])
        run = self.act(7, batch="b1")
        self.assertEqual(run.status, "PASS", run.lines)
        self.assertEqual(len(self.journal.events), 1)

    def test_a_record_in_a_comment_only_does_not_satisfy_the_gate(self):
        self.board.add_issue(
            9, body="No record stands here.",
            comments=[{
                "body": "Row: none — door:docs\n",
                "createdAt": stamp(NOW - timedelta(days=1)),
            }],
        )
        run = self.act(9)
        self.assertEqual(run.status, "FAIL")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.assignees(9), [])
        self.assertEqual(self.journal.events, [])

    def test_an_unconfigured_journal_declines_the_act_whole(self):
        root = make_root()
        (root / "design" / "status.yaml").write_text(
            f"repos:\n  - {REPO}\nclaims_form: assignment\n",
            encoding="utf-8",
        )
        self.board.add_issue(7, body=ROW_BODY)
        with mock.patch.object(
            statusclaimjournal, "open_journal", lambda cfg: None
        ):
            run = run_claim(root, repo=REPO, issue=7, agent=ME,
                            batch="b1", now=NOW)
        self.assertEqual(run.status, "FAIL")
        self.assertEqual(run.fields["error"], "no-journal")
        self.assertEqual(self.assignees(7), [])


class ReleaseActTests(AssignmentActCase):
    def setUp(self):
        super().setUp()
        self.board.add_issue(7, body=ROW_BODY, assignees=["acme"])
        self.journal = FakeJournal(
            [taken(ME, NOW - timedelta(hours=2))])

    def test_a_release_journals_and_clears_the_assignment(self):
        run = self.act(7, release=True)
        self.assertEqual(run.status, "PASS", run.lines)
        self.assertEqual(self.assignees(7), [])
        self.assertEqual(self.board.posted, [])
        kinds = [e["kind"] for e in self.journal.events]
        self.assertEqual(kinds, ["claim.taken", "claim.released"])

    def test_a_release_by_another_agent_refuses(self):
        run = self.act(7, agent=OTHER, release=True)
        self.assertEqual(run.status, "FAIL")
        self.assertEqual(run.fields["error"], "not-the-holder")
        self.assertEqual(self.assignees(7), ["acme"])

    def test_a_second_release_completes_without_a_second_event(self):
        first = self.act(7, release=True)
        self.assertEqual(first.status, "PASS", first.lines)
        second = self.act(7, release=True)
        self.assertEqual(second.status, "PASS", second.lines)
        kinds = [e["kind"] for e in self.journal.events]
        self.assertEqual(kinds, ["claim.taken", "claim.released"])


class LedgerTests(unittest.TestCase):
    def entry(self, assignees, events, comments=()):
        return statusclaims.issue_ledger_assignment(
            7, list(comments), assignees, events, [], NOW)

    def test_a_standing_hold_reads_standing(self):
        entry = self.entry(
            [{"login": "acme"}],
            [taken(ME, NOW - timedelta(hours=1))],
        )
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["state"], "standing")
        self.assertEqual(entry["claims"][0]["agent"], ME)

    def test_an_assignment_with_no_journal_hold_is_unrecorded(self):
        entry = self.entry([{"login": "acme"}], [])
        self.assertEqual(entry["claims"][0]["state"], "unrecorded")

    def test_an_assignment_with_fresh_activity_is_scan_bounded(self):
        entry = self.entry(
            [{"login": "acme"}], [],
            comments=[{
                "body": "work is moving",
                "createdAt": stamp(NOW - timedelta(hours=1)),
            }],
        )
        self.assertEqual(entry["claims"][0]["state"], "scan-bounded")

    def test_a_dead_hold_under_a_standing_assignment_is_a_fossil(self):
        entry = self.entry(
            [{"login": "acme"}],
            [taken(ME, NOW - timedelta(hours=72))],
        )
        self.assertEqual(entry["claims"][0]["state"], "lapsed")
        self.assertTrue(entry["assignment_fossil"])

    def test_two_live_holds_collide_and_the_earliest_stands(self):
        entry = self.entry(
            [{"login": "acme"}],
            [
                taken(ME, NOW - timedelta(hours=2), seq=1),
                taken(OTHER, NOW - timedelta(hours=1), seq=2),
            ],
        )
        self.assertEqual(entry["verdict"], "collision")
        states = {c["agent"]: c["state"] for c in entry["claims"]}
        self.assertEqual(states[ME], "standing")
        self.assertEqual(states[OTHER], "colliding")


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
            [taken(ME, NOW - timedelta(hours=72))])
        results = self.sweep(gh, journal)
        self.assertEqual(gh.unassigned, [(7, "acme")])
        self.assertEqual(
            gh.removed_labels, [(7, "claimed"), (7, "active")])
        self.assertEqual(gh.posted, [])
        self.assertIn("assignment-cleared", results[0][1])

    def test_a_live_hold_keeps_its_assignment_and_gains_a_missing_one(self):
        gh = SweepFakeGh([sweep_issue(7), sweep_issue(8, assignees=["acme"])])
        journal = FakeJournal([
            taken(ME, NOW - timedelta(hours=1), issue=7, seq=1),
            taken(OTHER, NOW - timedelta(hours=1), issue=8, seq=2),
        ])
        self.sweep(gh, journal)
        self.assertEqual(gh.assigned, [(7, "acme")])
        self.assertEqual(gh.unassigned, [])
        self.assertEqual(gh.posted, [])

    def test_a_scan_bounded_assignment_is_never_cleared(self):
        record = sweep_issue(7, assignees=["acme"])
        record["comments"] = [{
            "body": "work is moving",
            "createdAt": stamp(NOW - timedelta(hours=1)),
        }]
        gh = SweepFakeGh([record])
        results = self.sweep(gh, FakeJournal())
        self.assertEqual(gh.unassigned, [])
        self.assertIn("scan-bounded", results[0][1])


if __name__ == "__main__":
    unittest.main()
