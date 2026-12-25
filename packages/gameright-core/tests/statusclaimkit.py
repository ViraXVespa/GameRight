from __future__ import annotations
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from gameright.core import found, statusclaim, statusclaimboard, statusclaimtext
from gameright.core.statusclaim import run_claim


NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


POST_AT = "2026-01-16T12:00:00Z"


REPO = "acme/widgets"


ME = "gr-desk (Marty, Muse for Vira) — account acme"


OTHER = "other-desk (Marty, Muse for Vira) — account acme"


ROW_BODY = "The work itself.\n\nRow (predicted): gameright-core\n"


DOOR = {"body": "Triage.\n\nRow: none — door:docs\n",
        "createdAt": "2026-01-15T09:00:00Z"}


def claim_comment(agent, at="2026-01-16T10:00:00Z",
                  date="2026-01-16"):
    return {"body": f"/claim\nAgent: {agent}\n"
                    f"Row: core — batch: theirs\nDate: {date}\n",
            "createdAt": at}


class FakeBoard:
    """An in-memory board behind the `gh` seam."""

    def __init__(self):
        self.issues = {}   # (repo, number) -> view record
        self.labels = {REPO: ["claimed", "bug"]}
        self.fail = set()

    def add_issue(self, number, body="", comments=(),
                  labels=(), state="OPEN"):
        self.issues[(REPO, number)] = {
            "body": body, "state": state,
            "comments": [dict(c) for c in comments],
            "labels": [{"name": n} for n in labels]}

    def __call__(self, *args):
        verb, action = args[0], args[1]
        repo = args[args.index("--repo") + 1]
        if verb == "pr":
            return json.dumps([])
        if verb == "label" and action == "list":
            return json.dumps([{"name": n}
                               for n in self.labels[repo]])
        if verb == "label" and action == "create":
            if "label-create" in self.fail:
                return None
            self.labels[repo].append(args[2])
            return ""
        record = self.issues[(repo, int(args[2]))]
        if action == "view":
            return None if "view" in self.fail else json.dumps(record)
        if action == "comment":
            if "comment" in self.fail:
                return None
            record["comments"].append(
                {"body": args[args.index("--body") + 1],
                 "createdAt": POST_AT})
            return "https://example.invalid/comment/1\n"
        if action == "edit":
            add = "--add-label" in args
            kind = "label-add" if add else "label-remove"
            flag = "--add-label" if add else "--remove-label"
            name = args[args.index(flag) + 1]
            if kind in self.fail or f"{kind}:{name}" in self.fail:
                return None
            names = [l["name"] for l in record["labels"]]
            if add and name not in names:
                record["labels"].append({"name": name})
            if not add and name in names:
                record["labels"] = [l for l in record["labels"]
                                    if l["name"] != name]
            return ""
        raise AssertionError(f"unhandled gh call: {args}")


def make_root(claims_mode=""):
    root = Path(tempfile.mkdtemp(prefix="gr681-"))
    (root / "design").mkdir(parents=True)
    (root / "design" / "status.yaml").write_text(
        f"repos:\n  - {REPO}\n{claims_mode}", encoding="utf-8")
    return root


class ClaimCase(unittest.TestCase):
    def setUp(self):
        self.board = FakeBoard()
        self.root = make_root()
        for patcher in (
            mock.patch.object(found, "_gh", self.board),
            mock.patch.object(statusclaim, "_gh_on_path",
                              lambda: True),
            mock.patch.object(
                statusclaimtext, "declared_doors",
                return_value=({"docs", "status"}, ""),
            ),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def act(self, issue, root=None, **kw):
        kw.setdefault("agent", ME)
        return run_claim(root or self.root, repo=REPO,
                         issue=issue, now=NOW, **kw)

    def comments(self, issue):
        return self.board.issues[(REPO, issue)]["comments"]

    def labels(self, issue):
        return [l["name"] for l in
                self.board.issues[(REPO, issue)]["labels"]]

    def entry(self, issue):
        _, entry, problem = statusclaimboard.issue_entry(
            REPO, issue, NOW)
        self.assertEqual(problem, "")
        return entry
