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
