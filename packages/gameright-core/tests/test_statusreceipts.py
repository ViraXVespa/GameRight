"""Receipts completeness (issue #513): the batch parse
(the checkable form, the bare numbers, the unnamed claim
lines), the per-repo verdicts (covered, missing,
ambiguous, unconfirmed with its reasons, confirmed
outside the window, the window's inclusive edges), the
standalone run's refusals and its unverified board, and
the handler's plain-words refusals.

Every GitHub read is fixture output injected by patching
the gh seams, as in test_statusgauges; the pure verdict
tests inject the probe. Windows are pinned by passing
explicit instants. No test touches the network or the
live hub state.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statusreceipts
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusreceipts import (
    compute_section,
    parse_batch,
    repo_verdict,
    run_receipts_check,
    section_lines,
)

SINCE = datetime(2026, 12, 13, 20, 0, 0, tzinfo=timezone.utc)
UNTIL = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 13, 22, 30, 0, tzinfo=timezone.utc)
REPO = "acme/widgets"


def at(hour, minute=0, second=0):
    return datetime(2026, 12, 13, hour, minute, second, tzinfo=timezone.utc)


def merge(number, when, title=None):
    return {
        "number": number,
        "title": title if title is not None else f"Work {number}",
        "merged_at": when,
    }


def board_of(*entries):
    return {"merges": {entry["number"]: entry for entry in entries}}


def probe_from(kinds):
    def probe(repo, number):
        kind = kinds.get(number, "absent")
        if kind == "merged":
            return "merged", merge(number, at(21, 15))
        return kind, None

    return probe


class ParseBatchTests(unittest.TestCase):
    def test_a_single_pr_naming(self):
        batch = parse_batch("- **Step 5 LANDED (PR #512, merge `5f9b611`):** x")
        self.assertEqual(batch["named"], {512: 1})
        self.assertEqual(batch["bare"], set())
        self.assertEqual(batch["unnamed_claims"], [])

    def test_a_slash_list_under_one_prs_heading(self):
        batch = parse_batch("PRs #499/#507/#509/#512 all landed.")
        self.assertEqual(batch["named"], {499: 1, 507: 1, 509: 1, 512: 1})
        self.assertEqual(batch["bare"], set())

    def test_prose_after_a_comma_is_not_a_pr_naming(self):
        batch = parse_batch("(PR #512, merge `5f9b611`; #511 closed)")
        self.assertEqual(batch["named"], {512: 1})
        self.assertEqual(batch["bare"], {511})

    def test_bare_numbers_and_unnamed_claim_lines(self):
        batch = parse_batch(
            "- the gauges work landed under #511 this hour\n"
            "- the other fix merged quietly\n"
            "- a plain note about #42, no merge claimed\n"
        )
        self.assertEqual(batch["named"], {})
        self.assertEqual(batch["bare"], {511, 42})
        self.assertEqual(len(batch["unnamed_claims"]), 1)
        self.assertIn("merged quietly", batch["unnamed_claims"][0])


class RepoVerdictTests(unittest.TestCase):
    def verdict(self, board, text, kinds=None):
        return repo_verdict(
            REPO, board, "", parse_batch(text), SINCE, UNTIL,
            probe_from(kinds or {}),
        )

    def test_a_complete_batch(self):
        board = board_of(merge(7, at(21)), merge(8, at(20, 30)))
        result = self.verdict(board, "PR #7 merged; PR #8 merged.")
        self.assertEqual(result["verdict"], "complete")
        self.assertEqual(
            [entry["number"] for entry in result["covered"]], [7, 8]
        )
        self.assertEqual(result["missing"], [])

    def test_a_missing_merge_is_named(self):
        board = board_of(merge(7, at(21)), merge(9, at(21, 30)))
        result = self.verdict(board, "PR #7 merged.")
        self.assertEqual(result["verdict"], "incomplete")
        self.assertEqual(
            [entry["number"] for entry in result["missing"]], [9]
        )

    def test_a_bare_naming_is_ambiguous_neither_covered_nor_missing(self):
        board = board_of(merge(7, at(21)))
        result = self.verdict(board, "the work under #7 landed this hour")
        self.assertEqual(result["verdict"], "incomplete")
        self.assertEqual(
            [entry["number"] for entry in result["ambiguous"]], [7]
        )
        self.assertEqual(result["covered"], [])
        self.assertEqual(result["missing"], [])

    def test_unconfirmed_reasons_are_distinct(self):
        board = board_of()
        result = self.verdict(
            board,
            "PR #11 merged; PR #12 merged; PR #13 merged; PR #14 merged.",
            kinds={11: "open-pr", 12: "unmerged-pr", 13: "issue"},
        )
        self.assertEqual(result["verdict"], "incomplete")
        reasons = {
            claim["number"]: claim["reason"]
            for claim in result["unconfirmed"]
        }
        self.assertEqual(sorted(reasons), [11, 12, 13, 14])
        self.assertIn("still open", reasons[11])
        self.assertIn("closed without merging", reasons[12])
        self.assertIn("is an issue", reasons[13])
        self.assertIn("no pull request and no issue", reasons[14])

    def test_a_probe_confirmed_merge_counts(self):
        board = board_of()
        result = self.verdict(board, "PR #15 merged.", kinds={15: "merged"})
        self.assertEqual(result["verdict"], "complete")
        self.assertEqual(
            [entry["number"] for entry in result["covered"]], [15]
        )

    def test_a_merge_outside_the_window_named_is_confirmed_not_a_defect(self):
        board = board_of(merge(5, at(19)), merge(7, at(21)))
        result = self.verdict(board, "PR #5 merged; PR #7 merged.")
        self.assertEqual(result["verdict"], "complete")
        self.assertEqual(
            [entry["number"] for entry in result["outside"]], [5]
        )

    def test_the_window_edges_are_inclusive(self):
        board = board_of(
            merge(8, SINCE), merge(9, UNTIL), merge(10, at(19, 59, 59))
        )
        result = self.verdict(board, "PR #8 merged; PR #9 merged.")
        self.assertEqual(result["verdict"], "complete")
        self.assertEqual(
            sorted(entry["number"] for entry in result["covered"]), [8, 9]
        )
        # The merge one second before the window is not owed,
        # and being unnamed costs nothing.
        self.assertEqual(result["missing"], [])

    def test_an_unread_board_is_unverified(self):
        result = repo_verdict(
            REPO, None, "the read failed", parse_batch(""), SINCE, UNTIL,
            probe_from({}),
        )
        self.assertEqual(result["verdict"], "unverified")
        self.assertEqual(result["problem"], "the read failed")


class UnconfirmedSectionTests(unittest.TestCase):
    """Issue #594: an unconfirmed claim is not a merge
    record — a number and a reason, no title, no merge
    instant. Passing it through the merge-record form
    crashed the check with KeyError 'merged_at'."""

    def test_every_unconfirmed_shape_renders_a_verdict(self):
        verdict = repo_verdict(
            REPO, board_of(), "",
            parse_batch(
                "PR #11 merged; PR #12 merged; "
                "PR #13 merged; PR #14 merged."
            ),
            SINCE, UNTIL,
            probe_from({11: "open-pr", 12: "unmerged-pr", 13: "issue"}),
        )
        section = compute_section(
            [verdict], parse_batch(""), "the test batch", SINCE, UNTIL, NOW
        )
        self.assertEqual(section["state"], "incomplete")
        self.assertEqual(section["counts"]["unconfirmed"], 4)
        claims = section["repos"][0]["unconfirmed"]
        self.assertEqual(
            [claim["number"] for claim in claims], [11, 12, 13, 14]
        )
        for claim in claims:
            self.assertEqual(sorted(claim), ["number", "reason"])
        lines = section_lines(section)
        for number, phrase in (
            (11, "still open"), (12, "closed without merging"),
            (13, "is an issue"), (14, "no pull request"),
        ):
            self.assertTrue(any(
                f"PR #{number}" in line and phrase in line for line in lines
            ))


class FakeGh:
    """The seams' fixture: the merged-PR list per repo (a
    repo mapped to None answers None, as a failed read
    does) plus the `gh api` probes per URL path; a path
    outside the map answers None, as a 404 does."""

    def __init__(self, prs=None, api=None):
        self.prs = prs or {}
        self.api = api or {}

    def __call__(self, *args):
        if args[0] == "api":
            if args[1] not in self.api:
                return None
            return json.dumps(self.api[args[1]])
        repo = args[args.index("--repo") + 1]
        data = self.prs.get(repo, [])
        if data is None:
            return None
        return json.dumps(data)


def pr_record(number, when, title=None):
    return {
        "number": number,
        "title": title if title is not None else f"Work {number}",
        "mergedAt": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statusreceipts, "_gh_on_path", lambda: True),
    )


class RunTests(unittest.TestCase):
    def run_check(self, gh, text, repos=(REPO,)):
        gh_patch, path_patch = patched(gh)
        with gh_patch, path_patch:
            return run_receipts_check(
                list(repos), text, "the test batch", SINCE, UNTIL, now=NOW
            )

    def test_a_complete_run_passes(self):
        gh = FakeGh(prs={REPO: [pr_record(7, at(21))]})
        found_result, section = self.run_check(gh, "PR #7 merged.")
        self.assertEqual(found_result.status, "PASS")
        self.assertEqual(section["state"], "complete")
        self.assertEqual(found_result.fields["covered"], 1)

    def test_an_unreadable_board_is_unverified_never_complete(self):
        gh = FakeGh(prs={REPO: None})
        found_result, section = self.run_check(gh, "PR #7 merged.")
        self.assertEqual(found_result.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("could not be read" in line for line in found_result.lines)
        )

    def test_a_missing_merge_fails_and_is_named(self):
        gh = FakeGh(prs={REPO: [pr_record(7, at(21)), pr_record(9, at(21))]})
        found_result, section = self.run_check(gh, "PR #7 merged.")
        self.assertEqual(found_result.status, "FAIL")
        self.assertEqual(section["state"], "incomplete")
        self.assertTrue(
            any("PR #9" in line and "never names it" in line
                for line in found_result.lines)
        )

    def test_a_batch_naming_unmerged_numbers_fails_never_crashes(self):
        # Issue #594, end to end through the gh seams: the
        # batch names an open PR, a draft PR, a
        # closed-unmerged PR, an issue and an absent
        # number — each an unconfirmed claim with its own
        # reason, never a traceback.
        def pull(number, **fields):
            return f"repos/{REPO}/pulls/{number}", {
                "number": number, "title": f"Work {number}",
                "merged_at": None, **fields,
            }

        api = dict([
            pull(11, state="open"),
            pull(12, state="open", draft=True),
            pull(13, state="closed"),
            (f"repos/{REPO}/issues/14", {"number": 14, "title": "Work 14"}),
        ])
        gh = FakeGh(prs={REPO: []}, api=api)
        found_result, section = self.run_check(
            gh,
            "PR #11 merged; PR #12 merged; PR #13 merged; "
            "PR #14 merged; PR #15 merged.",
        )
        self.assertEqual(found_result.status, "FAIL")
        self.assertEqual(section["state"], "incomplete")
        self.assertEqual(found_result.fields["unconfirmed"], 5)
        claims = section["repos"][0]["unconfirmed"]
        self.assertEqual(
            [claim["number"] for claim in claims], [11, 12, 13, 14, 15]
        )
        reasons = {claim["number"]: claim["reason"] for claim in claims}
        self.assertIn("still open", reasons[11])
        self.assertIn("still open", reasons[12])
        self.assertIn("closed without merging", reasons[13])
        self.assertIn("is an issue", reasons[14])
        self.assertIn("no pull request and no issue", reasons[15])
        self.assertTrue(
            any("PR #13" in line and "did not happen" in line
                for line in found_result.lines)
        )

    def test_no_board_named_refuses(self):
        found_result, section = run_receipts_check(
            [], "PR #7 merged.", "the test batch", SINCE, UNTIL, now=NOW
        )
        self.assertEqual(found_result.status, "FAIL")
        self.assertIsNone(section)
        self.assertEqual(found_result.fields["error"], "no-repos")


class HandlerTests(unittest.TestCase):
    def dispatch(self, args, gh=None, stdin_text=""):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "receipts-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        gh_patch, path_patch = patched(gh or FakeGh())
        with gh_patch, path_patch, mock.patch.object(
            sys, "stdin", io.StringIO(stdin_text)
        ):
            status, fields = statusreceipts.receipts_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(
            repo=[REPO], batch="-", since="2026-12-13T20:00:00Z", until=""
        )
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_handler_runs_a_complete_batch_from_stdin(self):
        gh = FakeGh(prs={REPO: [pr_record(7, at(21))]})
        status, fields, _lines = self.dispatch(
            self.base_args(), gh=gh, stdin_text="PR #7 merged."
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "complete")

    def test_the_handler_reads_a_batch_file(self):
        gh = FakeGh(prs={REPO: [pr_record(7, at(21))]})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "batch.md"
            path.write_text("PR #7 merged.\n", encoding="utf-8")
            status, fields, _lines = self.dispatch(
                self.base_args(batch=str(path)), gh=gh
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["covered"], 1)

    def test_a_missing_window_refuses_in_plain_words(self):
        status, fields, lines = self.dispatch(self.base_args(since=""))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-window")
        self.assertTrue(any("--since" in line for line in lines))

    def test_a_missing_board_refuses_in_plain_words(self):
        status, fields, lines = self.dispatch(self.base_args(repo=[]))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-repos")
        self.assertTrue(any("--repo" in line for line in lines))

    def test_an_unreadable_batch_file_refuses(self):
        status, fields, lines = self.dispatch(
            self.base_args(batch="/nonexistent/batch.md")
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "batch-unreadable")
        self.assertTrue(any("cannot be" in line for line in lines))

    def test_a_backwards_window_refuses(self):
        status, fields, _lines = self.dispatch(
            self.base_args(until="2026-12-13T19:00:00Z")
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-window")


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "receipts-check")
        self.assertEqual(
            command.handler, "gameright.core.statusreceipts:receipts_check"
        )
        self.assertEqual(mcp.ACCESS["status receipts-check"], "read")


if __name__ == "__main__":
    unittest.main()
