"""The pr-verify body scan (issue #787): the
grammar fixtures and the verdict composition.

The grammar fixtures are the recorded shapes: the
two historical firings (PR #762's body sentence,
standing verbatim on its record; PR #781's shape,
denominated on its reopen comment — a closing
keyword beside the number inside a negation), a
deliberate affirmative close, and the clean shapes
the convention writes (a standalone Refs line,
keyword-free continuation prose, a keyword and a
reference separated beyond the parser's adjacency,
a keyword standing inside a longer word). The
composition fixtures judge verdicts through
``statusprverify.judge``: the scan is a named
section of both verdicts, it flags and never
blocks, and it denominates itself unrun over a
read that carries no text. No test touches live
GitHub.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import statusprscan, statusprverify

T0 = "2026-12-15T10:00:00Z"


def run(name, **extra):
    fact = {
        "name": name,
        "status": "completed",
        "conclusion": "success",
        "started_at": T0,
        "head_sha": "abc123",
    }
    fact.update(extra)
    return fact


def checks(*runs):
    return {"total_count": len(runs), "check_runs": list(runs)}


def pr(**overrides):
    fact = {
        "state": "open",
        "merged_at": None,
        "merge_commit_sha": None,
        "mergeable_state": "clean",
        "mergeable": True,
        "draft": False,
        "head": {"sha": "abc123", "ref": "work/x"},
    }
    fact.update(overrides)
    return fact


class GrammarTests(unittest.TestCase):
    def test_the_first_historical_firing_flags(self):
        # PR #762's body, verbatim: the keyword
        # beside the number inside a negation.
        hits = statusprscan.scan_text(
            "This build does **not** close #663: the "
            "programme continues to its measurement "
            "batches, which dispatch next on this landing."
        )
        self.assertEqual(
            [(hit["text"], hit["issue"]) for hit in hits],
            [("close #663", 663)],
        )

    def test_the_second_historical_firing_flags(self):
        # PR #781's shape, as denominated on its
        # reopen comment: "does not close" beside
        # the issue's number.
        hits = statusprscan.scan_text(
            "This build does not close #663; the "
            "programme continues on its own record."
        )
        self.assertEqual([hit["issue"] for hit in hits], [663])

    def test_a_deliberate_affirmative_close_flags(self):
        hits = statusprscan.scan_text(
            "This PR closes #787 on merge."
        )
        self.assertEqual(
            [(hit["text"], hit["issue"]) for hit in hits],
            [("closes #787", 787)],
        )

    def test_every_keyword_form_flags(self):
        for phrase in (
            "close #1", "closes #1", "closed #1",
            "fix #1", "fixes #1", "fixed #1",
            "resolve #1", "resolves #1", "resolved #1",
            "Fixed #1 in the commit.",
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(
                    len(statusprscan.scan_text(phrase)), 1
                )

    def test_the_reverse_order_flags(self):
        hits = statusprscan.scan_text(
            "On the next landing, #663 closes."
        )
        self.assertEqual([hit["issue"] for hit in hits], [663])

    def test_a_refs_line_and_continuation_prose_stay_clean(self):
        self.assertEqual(
            statusprscan.scan_text(
                "Refs #663\n\nThe programme continues; "
                "its remaining batches stand outstanding "
                "on its own record."
            ),
            [],
        )

    def test_beyond_adjacency_does_not_flag(self):
        self.assertEqual(
            statusprscan.scan_text(
                "This build will close the gap the "
                "programme names at #663 in a later "
                "landing."
            ),
            [],
        )

    def test_a_keyword_inside_a_longer_word_is_no_keyword(self):
        self.assertEqual(
            statusprscan.scan_text(
                "The enclosed #663 summary and the "
                "prefix #663 note stand as data."
            ),
            [],
        )

    def test_a_comment_text_flags_on_its_own_surface(self):
        scan = statusprscan.scan_payload(
            pr(
                body="The build's record.",
                comments=[{"body": "Follow-up fixes #42."}],
            )
        )
        self.assertTrue(scan["ran"])
        self.assertEqual(
            [
                (hit["surface"], hit["issue"])
                for hit in scan["hits"]
            ],
            [("comment", 42)],
        )

    def test_no_carried_text_is_unrun_never_clean(self):
        scan = statusprscan.scan_payload(pr())
        self.assertFalse(scan["ran"])
        lines, fields = statusprscan.scan_section(scan)
        self.assertEqual(fields["body_scan"], "unrun")
        self.assertTrue(any("unrun" in line for line in lines))


class CompositionTests(unittest.TestCase):
    def judge(self, checks_payload, pr_payload=None, issue_payload=None):
        return statusprverify.judge(
            checks_payload, pr_payload, issue_payload
        )

    def test_a_flag_does_not_block_a_mergeable_verdict(self):
        found = self.judge(
            checks(run("tests")),
            pr(body="This PR closes #787 on merge."),
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertEqual(found.fields["body_scan"], "flagged")
        self.assertEqual(
            found.fields["body_scan_hits"],
            [{"surface": "body", "text": "closes #787", "issue": 787}],
        )
        flag_at = next(
            i for i, line in enumerate(found.lines) if "FLAG" in line
        )
        verdict_at = next(
            i for i, line in enumerate(found.lines) if "MERGEABLE" in line
        )
        self.assertLess(flag_at, verdict_at)

    def test_a_clean_body_denominates_clean(self):
        found = self.judge(
            checks(run("tests")),
            pr(body="Refs #663\n\nThe programme continues."),
        )
        self.assertEqual(found.fields["body_scan"], "clean")
        self.assertEqual(found.fields["body_scan_hits"], [])

    def test_no_body_denominates_unrun(self):
        found = self.judge(checks(run("tests")), pr())
        self.assertEqual(found.fields["body_scan"], "unrun")
        self.assertTrue(
            any("stands unrun" in line for line in found.lines)
        )

    def test_no_pr_read_denominates_unrun(self):
        found = self.judge(checks(run("tests")))
        self.assertEqual(found.fields["body_scan"], "unrun")

    def test_the_landing_verdict_carries_the_section(self):
        merged = pr(
            state="closed",
            merged_at="2026-12-15T11:00:00Z",
            merge_commit_sha="deadbeef",
            body="This build does not close #663.",
        )
        found = self.judge(checks(), merged, {"state": "open"})
        self.assertEqual(found.fields["body_scan"], "flagged")
        self.assertTrue(
            any("BODY SCAN FLAG" in line for line in found.lines)
        )


if __name__ == "__main__":
    unittest.main()
