"""The claim act over a fixture board (issue #681).

Every case runs against FakeBoard — an in-memory `gh`
behind the seam `found._gh` — so no test claim ever
touches a live board. The acceptance the cases carry:
the ledger reads the tool's posted block as a
well-formed live claim, correctly keyed, with no
hand-posted grammar anywhere in the loop.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from gameright.core import found, statusclaim, statusclaimboard, statusclaimtext
from gameright.core.statusclaim import run_claim
from gameright.core.statusclaims import parse_claim_record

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


class ClaimAct(ClaimCase):
    def test_the_happy_path_posts_keys_and_labels(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.status, "PASS")
        record = parse_claim_record(self.comments(7)[-1]["body"])
        self.assertEqual(record["row"], "gameright-core")
        self.assertEqual(record["batch"], "claim command")
        self.assertIn("claimed", self.labels(7))
        self.assertIn("active", self.labels(7))
        entry = self.entry(7)
        self.assertEqual(entry["verdict"], "held")
        self.assertEqual(entry["claims"][0]["agent"], ME)

    def test_a_door_record_claims_the_door_without_a_batch(self):
        self.board.add_issue(8, body="Work.", comments=[DOOR])
        run = self.act(8)
        self.assertEqual(run.status, "PASS")
        record = parse_claim_record(self.comments(8)[-1]["body"])
        self.assertEqual(record["door"], "docs")

    def test_a_door_record_refuses_a_batch(self):
        self.board.add_issue(8, body="Work.", comments=[DOOR])
        run = self.act(8, batch="nope")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(len(self.comments(8)), 1)

    def test_a_task_group_name_is_not_a_door(self):
        self.board.add_issue(
            13, body="Work.\n\nRow: none — door:claims\n")
        with mock.patch.object(
            statusclaimtext, "declared_doors",
            return_value=({"status"}, ""),
        ):
            run = self.act(13)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertTrue(any(
            "design/routes.yaml" in line for line in run.lines))
        self.assertTrue(any("task:*" in line for line in run.lines))
        self.assertEqual(self.comments(13), [])

    def test_an_unread_routes_file_refuses_a_door(self):
        self.board.add_issue(
            14, body="Work.\n\nRow: none — door:status\n")
        with mock.patch.object(
            statusclaimtext, "declared_doors",
            return_value=(
                None, "the GitHub read of design/routes.yaml failed",
            ),
        ):
            run = self.act(14)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertTrue(any("not read" in line for line in run.lines))
        self.assertEqual(self.comments(14), [])

    def test_no_record_refuses_and_posts_nothing(self):
        self.board.add_issue(9, body="Undifferentiated work.")
        run = self.act(9, batch="x")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.comments(9), [])

    def test_a_programme_record_refuses(self):
        self.board.add_issue(10,
                             body="Work.\n\nRow: none — programme\n")
        run = self.act(10, batch="x")
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.comments(10), [])

    def test_a_row_record_without_a_batch_refuses(self):
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7)
        self.assertEqual(run.fields["error"], "no-row")
        self.assertEqual(self.comments(7), [])

    def test_another_agents_live_claim_refuses(self):
        self.board.add_issue(11, body=ROW_BODY,
                             comments=[claim_comment(OTHER)])
        run = self.act(11, batch="mine")
        self.assertEqual(run.fields["error"], "held-by-another")
        self.assertEqual(len(self.comments(11)), 1)

    def test_ones_own_standing_claim_completes_idempotently(self):
        self.board.add_issue(12, body=ROW_BODY,
                             comments=[claim_comment(ME)])
        run = self.act(12, batch="theirs")
        self.assertEqual(run.status, "PASS")
        self.assertEqual(len(self.comments(12)), 1)
        self.assertIn("claimed", self.labels(12))
        self.assertIn("active", self.labels(12))

    def test_the_labels_are_created_when_the_board_lacks_them(self):
        self.board.labels[REPO] = ["bug"]
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.status, "PASS")
        self.assertIn("claimed", self.board.labels[REPO])
        self.assertIn("active", self.board.labels[REPO])
        self.assertTrue(any("created it" in line
                            for line in run.lines))

    def test_a_failed_label_application_is_a_named_half_act(self):
        self.board.fail.add("label-add")
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.fields["error"], "half-act-label")
        self.assertEqual(len(self.comments(7)), 1)

    def test_a_failed_active_application_is_a_named_half_act(self):
        # The pair's own half-act (issue #1184): the claim
        # and its claimed label land, the active companion
        # does not — the act names it rather than passing.
        self.board.fail.add("label-add:active")
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, batch="claim command")
        self.assertEqual(run.fields["error"], "half-act-label")
        self.assertEqual(len(self.comments(7)), 1)
        self.assertIn("claimed", self.labels(7))
        self.assertNotIn("active", self.labels(7))

    def test_a_closed_issue_refuses(self):
        self.board.add_issue(13, body=ROW_BODY, state="CLOSED")
        run = self.act(13, batch="x")
        self.assertEqual(run.fields["error"], "closed-issue")
        self.assertEqual(self.comments(13), [])

    def test_missing_inputs_refuse_in_plain_words(self):
        base = dict(root=self.root, now=NOW)
        self.assertEqual(run_claim(repo="", issue=7, agent=ME,
                                   **base).fields["error"],
                         "no-repo")
        self.assertEqual(run_claim(repo=REPO, issue=0, agent=ME,
                                   **base).fields["error"],
                         "no-issue")
        self.assertEqual(run_claim(repo=REPO, issue=7, agent="",
                                   **base).fields["error"],
                         "no-agent")

    def test_an_off_board_refuses_naming_the_mode(self):
        root = make_root("claims_mode:\n  default: read\n"
                         f"  {REPO}: off\n")
        self.board.add_issue(7, body=ROW_BODY)
        run = self.act(7, root=root, batch="x")
        self.assertEqual(run.fields["error"], "claims-off")
        self.assertEqual(self.comments(7), [])



if __name__ == "__main__":
    unittest.main()
