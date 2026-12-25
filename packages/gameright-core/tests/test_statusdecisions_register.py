from statusdecisionskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.statusdecisions import (
    parse_register,
    parse_stamp,
    run_cards,
    run_decisions_check,
    run_lag_check,
)
from statusdecisionskit import COMMENT_PATH, NOW, SOUND, defects_of, fake_gh, run_register


class ParseRegisterTests(unittest.TestCase):
    def test_entries_sections_and_inherited_dates(self):
        register = parse_register(SOUND)
        entries = register["entries"]
        self.assertEqual(
            [e["section"] for e in entries],
            ["open", "decided", "decided"],
        )
        # Both decided entries carry their own dates
        # (the widget entry's text names 2026-12-12);
        # inheritance from the heading is pinned by
        # the mode entry of the citation tests' bare
        # fixtures and by the parse below.
        self.assertEqual(entries[1]["date"], "2026-12-13")
        self.assertEqual(entries[2]["date"], "2026-12-12")
        self.assertEqual(entries[0]["date"], "2026-12-10")

    def test_subjects_and_quotes(self):
        register = parse_register(SOUND)
        open_entry, mode_entry, widget_entry = register["entries"]
        # A desk-word reference names a bare subject.
        self.assertEqual(
            [(s["repo"], s["number"]) for s in open_entry["subjects"]],
            [(None, 486)],
        )
        self.assertEqual(mode_entry["quotes"], ["Shadow first."])
        self.assertEqual(
            [(s["repo"], s["number"]) for s in widget_entry["subjects"]],
            [("acme/widgets", 9)],
        )

    def test_numbered_and_decided_lines_are_entries(self):
        text = (
            "## Decided 2026-12-09\n\n"
            "0. **DECIDED 2026-12-09 — the first thing.**\n\n"
            "DECIDED — 12. **The twelfth thing (Vira,\n"
            "2026-12-09).**\n\n"
            "- **The undated thing.** It carries no date "
            "of its own.\n"
        )
        register = parse_register(text)
        self.assertEqual(len(register["entries"]), 3)
        self.assertTrue(
            all(e["section"] == "decided" for e in register["entries"])
        )
        # An entry with no date of its own inherits
        # its section heading's.
        self.assertEqual(register["entries"][2]["date"], "2026-12-09")


class CitationTests(unittest.TestCase):
    def test_the_sound_register_passes(self):
        found, section = run_register(SOUND)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["cited"], 2)
        decided = [e for e in section["entries"] if e["section"] == "decided"]
        self.assertEqual(decided[0]["citation"], "in-register")
        self.assertEqual(decided[1]["citation"], "pointer")

    def test_uncited_decision_is_a_defect(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The orphan ruling.** Ruled 2026-12-12 in "
            "the main chat, they said.\n"
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["uncited-decision"])

    def test_a_decided_entry_with_no_date_is_uncited(self):
        text = (
            "## Decided\n\n"
            '- **The timeless ruling (Vira): "Ship it."**\n'
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["uncited-decision"])

    def test_a_bare_reference_is_an_unresolvable_citation(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The bare ruling.** Ruled 2026-12-12 — see "
            "DD #1234 for the record.\n"
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            defects_of(section), ["unresolvable-citation"]
        )

    def test_a_pointer_that_cannot_be_read_is_unverified(self):
        found, section = run_register(SOUND, gh=fake_gh({}))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        widget = section["entries"][2]
        self.assertTrue(widget["unverifiable"])

    def test_a_quote_its_source_does_not_carry_is_a_defect(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The misquoted ruling (acme/widgets#9).** "
            'Ruled 2026-12-12: "Never ship on a Friday." '
            "Record: https://github.com/acme/widgets/"
            "issues/9#issuecomment-42424242.\n"
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["unresolved-quote"])

    def test_a_quote_its_source_carries_resolves(self):
        gh = fake_gh(
            {COMMENT_PATH: {"body": "Ruling: Never ship on a Friday."}}
        )
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The quoted ruling (acme/widgets#9).** "
            'Ruled 2026-12-12: "Never ship on a Friday." '
            "Record: https://github.com/acme/widgets/"
            "issues/9#issuecomment-42424242.\n"
        )
        found, section = run_register(text, gh=gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["entries"][0]["citation"], "pointer")

    def test_a_file_citation_resolves_against_the_tree(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The filed ruling.** Ruled 2026-12-12: "
            '"Keep the gate." Record: '
            "file:notes/ruling.md#L1-L2.\n"
        )
        found, section = run_register(
            text,
            files={"notes/ruling.md": "Keep the gate.\nSo recorded.\n"},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["entries"][0]["citation"], "pointer")

    def test_an_empty_register_is_defective_never_passed(self):
        found, section = run_register("# Open Decisions\n\n## Open\n")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")

    def test_a_missing_register_is_unverified(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        found, section = run_decisions_check(
            Path(tmp.name) / "open-decisions.md", now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
