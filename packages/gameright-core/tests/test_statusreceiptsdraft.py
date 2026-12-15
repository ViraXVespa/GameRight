"""Receipts draft (issue #677): the check-runs
denomination, the board reads, the draft's assembly,
the skeleton's by-construction passage of
receipts-check's parse, and the refusals.
GitHub reads are fixture output injected by patching
the family's gh seams.
"""
import io
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import (
    definitions, found, mcp, statusdraftread, statusreceiptsdraft,
)
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusdrafttext import denominate_checks, draft_lines
from gameright.core.statusreceipts import parse_batch, repo_verdict
from gameright.core.statusreceiptsdraft import build_draft

SINCE = datetime(2026, 12, 13, 20, 0, 0, tzinfo=timezone.utc)
UNTIL = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 13, 22, 30, 0, tzinfo=timezone.utc)
REPO = "acme/widgets"


def at(hour):
    return datetime(2026, 12, 13, hour, tzinfo=timezone.utc)


def run(name, started, status="completed", conclusion="success"):
    return {"name": name, "status": status, "conclusion": conclusion,
            "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ")}


class DenominateTests(unittest.TestCase):
    def test_the_newest_cluster_per_name_is_counted(self):
        counts = denominate_checks({"check_runs": [
            run("tests", at(20), conclusion="failure"), run("tests", at(21)),
            run("build", at(21), conclusion="skipped"),
            run("lint", at(21), status="in_progress", conclusion=None),
            run("docs", at(21), conclusion="failure"),
        ]})
        self.assertEqual((counts["runs"], counts["checks"]), (5, 4))
        buckets = (counts["success"], counts["skipped"],
                   counts["failed"], counts["outstanding"])
        self.assertEqual(buckets, (1, 1, 1, 1))
        self.assertEqual(counts["failing"], ["docs"])

    def test_duplicate_names_at_one_start_second_each_stand(self):
        counts = denominate_checks({"check_runs": [
            run("tests", at(21)), run("tests", at(21), conclusion="failure"),
        ]})
        self.assertEqual(counts["checks"], 2)
        self.assertEqual(counts["failed"], 1)

    def test_neutral_counts_with_skipped_and_non_payloads_refuse(self):
        counts = denominate_checks(
            {"check_runs": [run("x", at(21), conclusion="neutral")]})
        self.assertEqual(counts["skipped"], 1)
        self.assertIsNone(denominate_checks(None))
        self.assertIsNone(denominate_checks({"total_count": 3}))


def board_of(*entries, branches=()):
    return {"merges": {e["number"]: e for e in entries},
            "branches": set(branches)}


def merge(number, when):
    return {
        "number": number, "title": f"Work {number}", "merged_at": when,
        "merge_sha": f"sha{number}", "head_ref": f"work/{number}",
        "head_sha": f"head{number}",
    }


GOOD_CHECKS = (
    {"runs": 2, "checks": 2, "success": 2, "skipped": 0, "failed": 0,
     "outstanding": 0, "failing": []}, "",
)


class BuildDraftTests(unittest.TestCase):
    def test_a_full_draft_and_its_by_construction_passage(self):
        board = board_of(
            merge(7, at(21)), merge(8, at(20)), merge(9, at(23)),
            branches=("work/7",),
        )
        found_result, draft = build_draft(
            [REPO], SINCE, UNTIL, now=NOW,
            board_reader=lambda repo: (board, ""),
            linked_reader=lambda r, n: ([{"number": 5, "state": "closed"}], ""),
            checks_reader=lambda r, s: GOOD_CHECKS,
        )
        self.assertEqual(found_result.status, "PASS")
        self.assertEqual(found_result.fields["merges"], 2)
        blocks = draft["repos"][0]["blocks"]
        self.assertEqual([b["number"] for b in blocks], [8, 7])
        self.assertTrue(blocks[0]["branch_deleted"])
        self.assertFalse(blocks[1]["branch_deleted"])
        text = "\n".join(draft_lines(draft))
        batch = parse_batch(text)
        self.assertEqual(batch["unnamed_claims"], [])
        check = {"merges": {
            n: {"number": n, "title": e["title"], "merged_at": e["merged_at"]}
            for n, e in board["merges"].items()
        }}
        verdict = repo_verdict(
            REPO, check, "", batch, SINCE, UNTIL,
            lambda r, n: ("absent", None),
        )
        self.assertEqual(verdict["verdict"], "complete")
        self.assertIn("PR #7", text)
        self.assertIn("linked issue #5 (closed)", text)
        self.assertIn("2 checks from 2 runs", text)

    def test_an_unread_board_fails_and_drafts_nothing(self):
        found_result, draft = build_draft(
            [REPO], SINCE, UNTIL, now=NOW,
            board_reader=lambda repo: (None, "no gh"),
        )
        self.assertEqual(found_result.status, "FAIL")
        self.assertIsNone(draft)
        self.assertEqual(found_result.fields["error"], "board-unread")

    def test_a_failed_per_merge_read_is_a_named_gap(self):
        board = board_of(merge(7, at(21)))
        found_result, draft = build_draft(
            [REPO], SINCE, UNTIL, now=NOW,
            board_reader=lambda repo: (board, ""),
            linked_reader=lambda r, n: (None, "the read failed"),
            checks_reader=lambda r, s: (None, "no runs"),
        )
        self.assertEqual(found_result.status, "INFO")
        self.assertEqual(found_result.fields["gaps"], 2)
        text = "\n".join(draft_lines(draft))
        self.assertIn("linked issue: not read", text)
        self.assertIn("checks at the final head: not read", text)

    def test_no_board_named_refuses(self):
        result, _ = build_draft([], SINCE, UNTIL, now=NOW)
        self.assertEqual(result.fields["error"], "no-repos")


class FakeGh:
    def __init__(self, prs=None, api=None, views=None):
        self.prs, self.api, self.views = prs or {}, api or {}, views or {}

    def __call__(self, *args):
        if args[0] == "api":
            return json.dumps(self.api[args[1]]) if args[1] in self.api else None
        repo = args[args.index("--repo") + 1]
        if args[1] == "view":
            data = self.views.get((repo, int(args[2])))
            return json.dumps(data) if data is not None else None
        data = self.prs.get(repo, [])
        return json.dumps(data) if data is not None else None


def pr_record(number, when, branch="work/7", head="head7"):
    return {"number": number, "title": f"Work {number}",
            "mergedAt": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "mergeCommit": {"oid": f"sha{number}"},
            "headRefName": branch, "headRefOid": head}

class ReadTests(unittest.TestCase):
    def patched(self, gh):
        return (
            mock.patch.object(found, "_gh", gh),
            mock.patch.object(statusdraftread, "_gh_on_path", lambda: True),
        )

    def test_the_reads(self):
        gh = FakeGh(
            prs={REPO: [pr_record(7, at(21))]},
            views={(REPO, 7): {"closingIssuesReferences": [{"number": 5}]}},
            api={
                f"repos/{REPO}/branches?per_page=100": [{"name": "main"}],
                f"repos/{REPO}/issues/5": {"state": "closed"},
                f"repos/{REPO}/commits/head7/check-runs?per_page=100": {
                    "check_runs": [run("tests", at(21))]},
            },
        )
        gh_patch, path_patch = self.patched(gh)
        with gh_patch, path_patch:
            board, problem = statusdraftread.read_board(REPO)
            linked, lp = statusdraftread.read_linked(REPO, 7)
            counts, cp = statusdraftread.read_checks(REPO, "head7")
            empty, ep = statusdraftread.read_checks(REPO, "head9")
        self.assertEqual(problem, "")
        self.assertEqual(board["merges"][7]["merge_sha"], "sha7")
        self.assertEqual(board["branches"], {"main"})
        self.assertEqual(linked, [{"number": 5, "state": "closed"}])
        self.assertEqual((lp, cp), ("", ""))
        self.assertEqual(counts["success"], 1)
        self.assertIsNone(empty)
        self.assertIn("could not be read", ep)


class HandlerTests(unittest.TestCase):
    def run_handler(self, **overrides):
        args = SimpleNamespace(
            repo=[REPO], window="2026-12-13T20:00:00Z", until="")
        for key, value in overrides.items():
            setattr(args, key, value)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(
            registry.get("status", "receipts-draft"), args, out, registry)
        status, fields = statusreceiptsdraft.receipts_draft(ctx)
        return status, fields, out.buffered

    def test_a_missing_window_refuses_in_plain_words(self):
        status, fields, lines = self.run_handler(window="")
        self.assertEqual((status, fields["error"]), ("FAIL", "no-window"))
        self.assertTrue(any("--window" in line for line in lines))

    def test_a_missing_board_refuses_in_plain_words(self):
        status, fields, _ = self.run_handler(repo=[])
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repos"))

    def test_a_backwards_window_refuses(self):
        status, fields, _ = self.run_handler(until="2026-12-13T19:00:00Z")
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-window"))


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "receipts-draft")
        self.assertEqual(command.handler, "gameright.core.statusreceiptsdraft:receipts_draft")
        self.assertEqual(mcp.ACCESS["status receipts-draft"], "read")


if __name__ == "__main__":
    unittest.main()
