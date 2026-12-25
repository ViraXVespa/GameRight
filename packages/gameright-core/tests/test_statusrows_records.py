from statusrowskit import *  # noqa: F401,F403
import unittest
from gameright.core.statusrows import (
    compute_section,
    find_record,
    issue_entry,
    parse_record,
    parse_vocabulary,
    run_rows_check,
)
from statusrowskit import CODEMAP, NOW, VOCAB, board, kinds, record_body


class GrammarTests(unittest.TestCase):
    def test_a_predicted_record_parses_with_its_satellites(self):
        rec = parse_record(record_body(satellites="cli, ops"))
        self.assertEqual(rec["kind"], "row")
        self.assertEqual(rec["slug"], "core-store-flow")
        self.assertEqual(rec["satellites"], ("cli", "ops"))

    def test_a_none_record_parses_either_dash(self):
        for text in ("Row: none — door:docs\n", "Row: none - programme\n"):
            rec = parse_record(text)
            self.assertEqual(rec["kind"], "none")
            self.assertTrue(rec["reason"])

    def test_a_record_stands_anywhere_in_the_text(self):
        rec = parse_record("Some prose first.\n" + record_body())
        self.assertEqual(rec["slug"], "core-store-flow")

    def test_a_claim_comment_is_not_a_derivation_record(self):
        claim = (
            "/claim\nAgent: A desk — account acme\n"
            "Row: core-store-flow — batch: solo\nDate: 2026-12-13\n"
        )
        self.assertIsNone(parse_record(claim))

    def test_prose_without_a_record_parses_to_none(self):
        self.assertIsNone(parse_record("just some prose\n"))
        self.assertIsNone(parse_record(""))
        self.assertIsNone(parse_record(None))


class PrecedenceTests(unittest.TestCase):
    def test_the_body_record_wins_over_a_comment_record(self):
        rec = find_record(
            record_body("cli"),
            [record_body("core-store-flow")],
        )
        self.assertEqual(rec["slug"], "cli")
        self.assertEqual(rec["source"], "body")

    def test_the_first_record_carrying_comment_wins(self):
        rec = find_record(
            "no record here",
            ["plain comment", record_body("cli"),
             record_body("core-store-flow")],
        )
        self.assertEqual(rec["slug"], "cli")
        self.assertEqual(rec["source"], "comment")

    def test_no_record_anywhere_is_none(self):
        self.assertIsNone(find_record("prose", ["more prose"]))


class VocabularyTests(unittest.TestCase):
    def test_the_systems_table_derives_slugs(self):
        self.assertEqual(parse_vocabulary(CODEMAP), VOCAB)

    def test_a_text_without_the_table_has_no_vocabulary(self):
        self.assertIsNone(parse_vocabulary("# Notes\n\nno table\n"))
        self.assertIsNone(parse_vocabulary(""))
        self.assertIsNone(parse_vocabulary(None))


class IssueEntryTests(unittest.TestCase):
    def entry(self, **kwargs):
        kwargs.setdefault("number", 7)
        kwargs.setdefault("body", "")
        kwargs.setdefault("comments", [])
        kwargs.setdefault("label_names", [])
        kwargs.setdefault("vocabulary", VOCAB)
        return issue_entry(**kwargs)

    def test_agreement_record_and_matching_label(self):
        entry = self.entry(
            body=record_body(), label_names=["row:core-store-flow"]
        )
        self.assertEqual(entry["findings"], [])
        self.assertTrue(entry["in_scope"])

    def test_agreement_none_record_and_no_label(self):
        entry = self.entry(body="Row: none — programme\n")
        self.assertEqual(entry["findings"], [])
        self.assertTrue(entry["in_scope"])

    def test_disagreement_record_and_other_label(self):
        entry = self.entry(
            body=record_body(), label_names=["row:cli"]
        )
        self.assertEqual(kinds(entry), ["disagreement"])
        self.assertIn("row:cli", entry["findings"][0]["detail"])
        self.assertIn("core-store-flow", entry["findings"][0]["detail"])

    def test_disagreement_none_record_and_a_label(self):
        entry = self.entry(
            body="Row: none — door:docs\n", label_names=["row:cli"]
        )
        self.assertEqual(kinds(entry), ["disagreement"])
        self.assertIn("door:docs", entry["findings"][0]["detail"])

    def test_record_without_label(self):
        entry = self.entry(body=record_body())
        self.assertEqual(kinds(entry), ["record-without-label"])

    def test_label_without_record(self):
        entry = self.entry(label_names=["row:cli"])
        self.assertEqual(kinds(entry), ["label-without-record"])

    def test_multiple_labels_are_their_own_class(self):
        entry = self.entry(
            body=record_body(),
            label_names=["row:core-store-flow", "row:cli"],
        )
        self.assertEqual(kinds(entry), ["multi-label"])

    def test_multiple_labels_without_a_record_name_both_facts(self):
        entry = self.entry(label_names=["row:cli", "row:ops"])
        self.assertEqual(
            kinds(entry),
            ["multi-label", "label-without-record", "undeclared"],
        )

    def test_out_of_scope_silence(self):
        entry = self.entry(body="an ordinary issue body")
        self.assertEqual(entry["findings"], [])
        self.assertFalse(entry["in_scope"])

    def test_an_undeclared_record_slug_is_named(self):
        entry = self.entry(
            body=record_body("core-store"),
            label_names=["row:core-store"],
        )
        self.assertEqual(kinds(entry), ["undeclared", "undeclared"])

    def test_an_undeclared_label_slug_is_named(self):
        entry = self.entry(
            body=record_body(), label_names=["row:core-store"]
        )
        self.assertEqual(
            kinds(entry), ["disagreement", "undeclared"]
        )

    def test_no_vocabulary_no_undeclared_judgement(self):
        entry = self.entry(
            body=record_body("core-store"),
            label_names=["row:core-store"],
            vocabulary=None,
        )
        self.assertEqual(entry["findings"], [])

    def test_a_comment_record_governs_when_the_body_has_none(self):
        entry = self.entry(
            comments=[{"body": record_body("cli")}],
            label_names=["row:core-store-flow"],
        )
        self.assertEqual(kinds(entry), ["disagreement"])
        self.assertEqual(entry["record"]["source"], "comment")


class SectionTests(unittest.TestCase):
    def test_a_clean_board_passes(self):
        issues = [
            issue_entry(1, record_body(), [], ["row:core-store-flow"], VOCAB),
            issue_entry(2, "ordinary prose", [], [], VOCAB),
        ]
        section = compute_section([board("acme/widgets", issues)], NOW)
        self.assertEqual(section["state"], "clean")
        self.assertEqual(section["counts"]["agreements"], 1)
        self.assertEqual(section["counts"]["in_scope"], 1)

    def test_drift_fails_the_section(self):
        issues = [issue_entry(1, record_body(), [], [], VOCAB)]
        section = compute_section([board("acme/widgets", issues)], NOW)
        self.assertEqual(section["state"], "drifted")
        self.assertEqual(section["counts"]["record-without-label"], 1)

    def test_an_unread_board_is_unverified_never_clean(self):
        unread = board(
            "acme/gadgets", [], verdict="unverified",
            vocabulary="unread", problem="gh read failed",
        )
        section = compute_section([unread], NOW)
        self.assertEqual(section["state"], "unverified")
