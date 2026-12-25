from statusgatecheckkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, statusgatecheck, statusgates
from gameright.core.statusgatecheck import run_gate_check
from statusgatecheckkit import NOW, ODD_STATE, OVERRIDDEN, OVERRIDE_UNCITED, RELEASED, RELEASED_UNCITED, SCOPED, UNSCOPED, write_registry


class ScopeParseTests(unittest.TestCase):
    def test_the_scope_field_is_captured(self):
        entries = statusgates.parse_registry(SCOPED)
        self.assertEqual(entries[0]["scope"], "print, poster")
        self.assertEqual(
            statusgatecheck.scope_terms(entries[0]),
            ["print", "poster"],
        )

    def test_no_scope_field_states_none(self):
        entries = statusgates.parse_registry(UNSCOPED)
        self.assertIsNone(entries[0]["scope"])
        self.assertIsNone(statusgatecheck.scope_terms(entries[0]))

    def test_terms_normalize_case_and_whitespace(self):
        self.assertEqual(
            statusgatecheck.act_terms(["  Print ", "HARBOUR   Day", "print"]),
            ["print", "harbour day"],
        )


class VerdictTests(unittest.TestCase):
    def run_over(self, text, terms):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), text)
            return run_gate_check(path, terms, now=NOW)

    def test_a_covering_gate_blocks_and_names_its_release(self):
        found, verdict = self.run_over(SCOPED, ["print"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(verdict["state"], "blocked")
        self.assertEqual(found.fields["covering"], 1)
        joined = "\n".join(found.lines)
        self.assertIn("G-1 · The harbour festival poster", joined)
        self.assertIn("committee's recorded approval of the proof", joined)
        self.assertIn("BLOCKED", joined)

    def test_a_parked_gate_covers_too(self):
        found, verdict = self.run_over(
            SCOPED.replace("WAITING.", "PARKED.", 1), ["poster"]
        )
        self.assertEqual(verdict["state"], "blocked")
        self.assertEqual(found.status, "FAIL")

    def test_disjoint_terms_clear(self):
        found, verdict = self.run_over(SCOPED, ["ferry", "schedule"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(verdict["state"], "clear")
        self.assertIn("proceeds", "\n".join(found.lines))

    def test_matching_is_over_normalized_terms(self):
        _found, verdict = self.run_over(SCOPED, ["  PRINT "])
        self.assertEqual(verdict["state"], "blocked")

    def test_an_unscoped_standing_gate_is_residue(self):
        found, verdict = self.run_over(UNSCOPED, ["print"])
        self.assertEqual(found.status, "INFO")
        self.assertEqual(verdict["state"], "residue")
        self.assertEqual(found.fields["residue"], 1)
        self.assertIn("states no scope", "\n".join(found.lines))

    def test_a_cited_override_over_a_covering_gate_is_residue(self):
        found, verdict = self.run_over(OVERRIDDEN, ["print"])
        self.assertEqual(found.status, "INFO")
        self.assertEqual(verdict["state"], "residue")
        self.assertIn("Override", "\n".join(found.lines))

    def test_an_uncited_override_does_not_unblock(self):
        found, verdict = self.run_over(OVERRIDE_UNCITED, ["print"])
        self.assertEqual(verdict["state"], "blocked")
        self.assertIn("does not stand", "\n".join(found.lines))

    def test_a_released_covering_gate_is_a_fact_not_a_block(self):
        found, verdict = self.run_over(RELEASED, ["print"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(verdict["state"], "clear")
        self.assertEqual(found.fields["released"], 1)
        self.assertIn("does not block", "\n".join(found.lines))

    def test_an_uncited_release_does_not_clear(self):
        found, verdict = self.run_over(RELEASED_UNCITED, ["print"])
        self.assertEqual(found.status, "INFO")
        self.assertEqual(verdict["state"], "residue")
        self.assertIn("cites no releasing event", "\n".join(found.lines))

    def test_an_unreadable_state_is_residue(self):
        _found, verdict = self.run_over(ODD_STATE, ["print"])
        self.assertEqual(verdict["state"], "residue")

    def test_an_unscoped_released_gate_is_moot(self):
        text = UNSCOPED.replace(
            "- **State:** WAITING.",
            "- **State:** RELEASED — approved on 2026-12-10 (log #3).",
        )
        found, verdict = self.run_over(text, ["print"])
        self.assertEqual(verdict["state"], "clear")
        self.assertEqual(found.status, "PASS")

    def test_a_missing_registry_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "gates.md"
            found, verdict = run_gate_check(missing, ["print"], now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(verdict["state"], "unverified")

    def test_a_registry_with_no_entries_is_unverified(self):
        found, verdict = self.run_over("# Nothing here\n", ["print"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(verdict["state"], "unverified")

    def test_a_gate_added_to_the_registry_is_caught_on_the_reread(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), UNSCOPED)
            _found, first = run_gate_check(path, ["tours"], now=NOW)
            self.assertEqual(first["state"], "residue")
            write_registry(Path(tmp), SCOPED)
            _found, second = run_gate_check(path, ["tours"], now=NOW)
        self.assertEqual(second["state"], "blocked")
        self.assertEqual(second["covering"][0]["name"].split(" ")[0], "G-2")
