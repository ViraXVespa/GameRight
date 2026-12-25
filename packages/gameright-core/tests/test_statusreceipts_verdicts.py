from statusreceiptskit import *  # noqa: F401,F403
import unittest
from gameright.core.statusreceipts import (
    compute_section,
    parse_batch,
    repo_verdict,
    run_receipts_check,
    section_lines,
)
from statusreceiptskit import NOW, REPO, SINCE, UNTIL, at, board_of, merge, probe_from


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
