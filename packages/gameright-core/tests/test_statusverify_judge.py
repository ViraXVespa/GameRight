from statusverifykit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, mcp, statusverify
from gameright.core.statusverify import (
    parse_claims,
    run_verify_check,
    split_units,
)
from statusverifykit import CLOSED_ISSUE_GH, ISSUE_URL, MERGED_PULL_GH, NOW, NO_GH, PULL_URL, claim_text, rendered_issue_claim


class GrammarTests(unittest.TestCase):
    def test_units_split_on_bullets_headings_and_fences(self):
        text = (
            "# A heading that mentions nothing\n\n"
            "- The first claim stands verified.\n"
            "- The second claim is live.\n\n"
            "A paragraph claim: the build is green.\n\n"
            "```\n- verified inside a fence is no claim\n```\n"
        )
        units = split_units(text)
        self.assertEqual(len(units), 3)
        claims = parse_claims("s", text)
        self.assertEqual(len(claims), 3)

    def test_a_unit_with_no_map_moving_word_is_no_claim(self):
        claims = parse_claims("s", "- The desk met at noon.\n")
        self.assertEqual(claims, [])

    def test_the_block_parses_in_its_dress_forms(self):
        claims = parse_claims("s", rendered_issue_claim(bold=True))
        block = claims[0]["block"]
        self.assertEqual(block["kind"], "rendered")
        self.assertIn("526", block["substrate"])
        self.assertEqual(block["figure"], "closed")

    def test_the_kind_is_the_values_first_word(self):
        claims = parse_claims(
            "s",
            claim_text(
                substrate="x", evidence="flag read (a counter)",
                provenance="read 2026-12-13",
            ),
        )
        self.assertEqual(claims[0]["block"]["kind"], "flag")


class JudgeTests(unittest.TestCase):
    def run_check(self, text, gh=CLOSED_ISSUE_GH, extra_files=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        source = root / "claims.md"
        source.write_text(text, encoding="utf-8")
        for name, body in (extra_files or {}).items():
            (root / name).write_text(body, encoding="utf-8")
        with mock.patch.object(statusverify.judge, "_gh_json", gh):
            return run_verify_check([source], root, now=NOW)

    def test_a_rendered_record_passes_at_full_strength(self):
        found, section = self.run_check(rendered_issue_claim())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["strong"], 1)
        self.assertTrue(
            any("agrees with the substrate" in line for line in found.lines)
        )

    def test_a_flag_record_is_weak_labelled_permanently(self):
        text = rendered_issue_claim(evidence="flag")
        found, section = self.run_check(text)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "weakened")
        self.assertEqual(section["counts"]["weak"], 1)
        self.assertEqual(section["counts"]["strong"], 0)
        self.assertTrue(any("WEAK" in line for line in found.lines))
        self.assertTrue(
            any("never presents as a rendered-state witness" in line
                for line in found.lines)
        )
        # The label derives from the record's own kind:
        # a second run over the same record labels it
        # again — it is never silently upgraded.
        found2, section2 = self.run_check(text)
        self.assertEqual(section2["state"], "weakened")
        self.assertEqual(section2["counts"]["weak"], 1)

    def test_an_unrecorded_claim_is_a_named_defect(self):
        found, section = self.run_check(
            "- The pool is drained and the work landed.\n"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        self.assertTrue(
            any("UNRECORDED" in line for line in found.lines)
        )

    def test_a_partial_block_is_malformed(self):
        found, section = self.run_check(
            claim_text(
                substrate=f"the board at {ISSUE_URL}",
                evidence="rendered",
            )
        )
        self.assertEqual(section["state"], "defective")
        self.assertTrue(
            any("MALFORMED" in line and "provenance" in line
                for line in found.lines)
        )

    def test_an_unknown_evidence_kind_is_malformed(self):
        found, section = self.run_check(
            rendered_issue_claim(evidence="vibes")
        )
        self.assertEqual(section["state"], "defective")
        self.assertTrue(any("MALFORMED" in line for line in found.lines))

    def test_a_figure_the_substrate_denies_disagrees(self):
        found, section = self.run_check(
            rendered_issue_claim(figure="open")
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        self.assertTrue(
            any("DISAGREES" in line for line in found.lines)
        )

    def test_a_pull_figure_reads_merged_from_the_reread(self):
        text = claim_text(
            "The signal gate PR stands merged.",
            substrate=f"the pull at {PULL_URL}",
            evidence="rendered",
            provenance="read through gh by the desk, 2026-12-13",
            figure="merged",
        )
        found, section = self.run_check(text, gh=MERGED_PULL_GH)
        self.assertEqual(section["state"], "sound")

    def test_a_provenance_with_no_instant_does_not_resolve(self):
        found, section = self.run_check(
            rendered_issue_claim(provenance="read through gh by the desk")
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertEqual(section["counts"]["unresolved"], 1)

    def test_a_substrate_gh_cannot_read_does_not_resolve(self):
        found, section = self.run_check(rendered_issue_claim(), gh=NO_GH)
        self.assertEqual(section["state"], "unverified")
        self.assertEqual(section["counts"]["unresolved"], 1)

    def test_a_file_substrate_is_reread_in_the_tree(self):
        text = claim_text(
            "The registry file stands verified.",
            substrate="file:gates.md",
            evidence="rendered",
            provenance="read from disk by the desk, 2026-12-13",
        )
        found, section = self.run_check(
            text, extra_files={"gates.md": "# gates\n"}
        )
        self.assertEqual(section["state"], "sound")

    def test_an_unreachable_substrate_is_unreached_not_passed(self):
        text = claim_text(
            "The walk on her laptop stands verified.",
            substrate="the Author's screen, walked by hand",
            evidence="rendered",
            provenance="walked by the desk, 2026-12-13",
        )
        found, section = self.run_check(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertEqual(section["counts"]["unreached"], 1)

    def test_a_flag_read_over_an_unreached_substrate_is_not_weak(self):
        # No rendered read exists for the check to
        # reach, so the weakness rule does not bite —
        # the kind stands labelled and the claim is
        # unreached, never dressed as either kind of
        # strength.
        text = claim_text(
            "The walk on her laptop stands verified.",
            substrate="the Author's screen, walked by hand",
            evidence="flag",
            provenance="walked by the desk, 2026-12-13",
        )
        found, section = self.run_check(text)
        self.assertEqual(section["counts"]["weak"], 0)
        self.assertEqual(section["counts"]["unreached"], 1)
        self.assertTrue(
            any("a flag read" in line for line in found.lines)
        )

    def test_no_claims_is_unverified_never_a_pass(self):
        found, section = self.run_check("- The desk met at noon.\n")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("empty universe" in line for line in found.lines)
        )

    def test_a_missing_source_is_unverified_never_a_pass(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        found, section = run_verify_check(
            [root / "absent.md"], root, now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
