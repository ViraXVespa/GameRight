from statusdispatchkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, statusdispatch
from gameright.core.statusdispatch import (
    parse_citation,
    parse_entry,
    resolve_entry,
    run_dispatch_check,
    run_dispatch_render,
)
from statusdispatchkit import COMMENT_URL, QUOTE, SOUND_GH, entry_text, fake_gh


class ParseEntryTests(unittest.TestCase):
    def test_a_sound_entry_parses(self):
        entry = parse_entry("the-build", entry_text(gates="G-1 WAITING"))
        self.assertEqual(entry["defects"], [])
        self.assertEqual(entry["title"], "Dispatch — the build")
        self.assertEqual(entry["authority"], COMMENT_URL)
        self.assertEqual(entry["quote"], QUOTE)
        self.assertEqual(entry["target"], "GameRight desk")
        self.assertEqual(entry["date"], "2026-12-13")
        self.assertEqual(entry["gates"], [{"id": "G-1", "state": "WAITING"}])
        self.assertIn("Build the thing", entry["scope"])

    def test_the_own_direction_form_parses(self):
        entry = parse_entry(
            "own",
            entry_text(authority="none — main's own direction", quote=None),
        )
        self.assertEqual(entry["defects"], [])
        self.assertTrue(entry["own_direction"])
        self.assertIsNone(entry["quote"])

    def test_a_quote_under_an_authority_of_none_is_malformed(self):
        entry = parse_entry(
            "own",
            entry_text(authority="none — main's own direction"),
        )
        kinds = [d["detail"] for d in entry["defects"]]
        self.assertTrue(any("Authority of none" in d for d in kinds))

    def test_missing_fields_are_malformed_and_named(self):
        entry = parse_entry(
            "bare", entry_text(target=None, date=None, scope=None)
        )
        details = " ".join(d["detail"] for d in entry["defects"])
        self.assertIn("no Target field", details)
        self.assertIn("no Date field", details)
        self.assertIn("no Scope section", details)

    def test_a_bad_date_is_malformed(self):
        entry = parse_entry("d", entry_text(date="last Tuesday"))
        self.assertTrue(
            any("YYYY-MM-DD" in d["detail"] for d in entry["defects"])
        )

    def test_a_gate_in_an_unknown_state_word_is_malformed(self):
        entry = parse_entry("g", entry_text(gates="G-1 OPEN"))
        self.assertTrue(
            any("vocabulary" in d["detail"] for d in entry["defects"])
        )


class CitationTests(unittest.TestCase):
    def test_the_comment_url_form(self):
        citation = parse_citation(COMMENT_URL)
        self.assertEqual(citation["kind"], "comment")
        self.assertEqual(citation["comment"], "7682283269")

    def test_the_issue_and_pull_url_forms(self):
        self.assertEqual(
            parse_citation(
                "https://github.com/ViraXVespa/GameRight/issues/524"
            )["kind"],
            "issue",
        )
        self.assertEqual(
            parse_citation(
                "https://github.com/ViraXVespa/GameRight/pull/527"
            )["kind"],
            "pull",
        )

    def test_the_file_form_with_and_without_a_span(self):
        plain = parse_citation("file:open-decisions.md")
        self.assertEqual(plain["kind"], "file")
        self.assertIsNone(plain["span"])
        spanned = parse_citation("file:MEMORY.md#L12-L15")
        self.assertEqual(spanned["span"], (12, 15))

    def test_an_unresolvable_form_is_none(self):
        self.assertIsNone(parse_citation("the main chat, yesterday"))
        self.assertIsNone(parse_citation(""))


class ResolveTests(unittest.TestCase):
    def resolve(self, text, gh=SOUND_GH, root=None):
        entry = parse_entry("x", text)
        with mock.patch.object(statusdispatch.resolve, "_gh_json", gh):
            resolve_entry(entry, root or Path("/nonexistent-tree"))
        return entry

    def test_a_quote_resolves_verbatim(self):
        entry = self.resolve(entry_text())
        self.assertEqual(entry["defects"], [])
        self.assertNotIn("unverifiable", entry)

    def test_one_changed_word_does_not_resolve(self):
        entry = self.resolve(entry_text(quote=QUOTE.replace("new", "old")))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("unresolved-quote", kinds)

    def test_a_citation_with_no_quote_is_missing_quote(self):
        entry = self.resolve(entry_text(quote=None))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("missing-quote", kinds)

    def test_a_quote_with_no_resolvable_citation_is_uncited(self):
        entry = self.resolve(entry_text(authority="the main chat"))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("uncited-quote", kinds)

    def test_an_unreadable_source_is_unverifiable_not_defective(self):
        entry = self.resolve(entry_text(), gh=fake_gh({}))
        self.assertEqual(entry["defects"], [])
        self.assertIn("unverifiable", entry)

    def test_a_file_citation_resolves_against_the_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "record.md").write_text(
                f"Some prose.\n\n{QUOTE}\n", encoding="utf-8"
            )
            entry = self.resolve(
                entry_text(authority="file:record.md"), root=root
            )
        self.assertEqual(entry["defects"], [])

    def test_a_file_span_that_excludes_the_quote_does_not_resolve(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "record.md").write_text(
                f"first line\n{QUOTE}\n", encoding="utf-8"
            )
            entry = self.resolve(
                entry_text(authority="file:record.md#L1-L1"), root=root
            )
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("unresolved-quote", kinds)
