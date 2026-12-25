from statusreceiptskit import *  # noqa: F401,F403
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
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
from statusreceiptskit import FakeGh, NOW, REPO, SINCE, UNTIL, at, patched, pr_record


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
        self.assertEqual(mcp.ACCESS["status receipts-check"], "read")


if __name__ == "__main__":
    unittest.main()
