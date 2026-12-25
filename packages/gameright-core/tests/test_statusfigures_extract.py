from statusfigureskit import *  # noqa: F401,F403
import unittest
from gameright.core.statusfigures import (
    extract_json,
    extract_markdown,
    parse_claims,
    run_figures_check,
)
from statusfigureskit import HEADLINE_OFF, TALLY, figures_by_name, registry_specimen


class JsonExtractionTests(unittest.TestCase):
    def test_the_registry_specimen_extracts_its_counts(self):
        figures = figures_by_name(extract_json(registry_specimen()))
        self.assertEqual(figures["entries"], 19)
        self.assertEqual(figures["entries[].receipts"], 50)
        self.assertEqual(figures["entries[].fired"], 18)
        self.assertEqual(figures["entries[0].receipts"], 3)
        self.assertEqual(figures["entries[18].receipts"], 0)

    def test_a_scalar_list_yields_its_count_alone(self):
        figures = extract_json('{"tags": ["a", "b", "c"]}')
        self.assertEqual(
            [(f["name"], f["value"]) for f in figures],
            [("tags", 3)],
        )

    def test_booleans_are_not_figures(self):
        figures = extract_json('{"armed": true, "count": 2}')
        self.assertEqual(figures_by_name(figures), {"count": 2})

    def test_a_mixed_kind_field_yields_no_total(self):
        figures = figures_by_name(
            extract_json(
                '{"entries": [{"receipts": [1]},'
                ' {"receipts": 4}]}'
            )
        )
        self.assertNotIn("entries[].receipts", figures)
        self.assertEqual(figures["entries[1].receipts"], 4)

    def test_unparseable_json_raises(self):
        with self.assertRaises(ValueError):
            extract_json("{not json")


class MarkdownExtractionTests(unittest.TestCase):
    def test_the_table_yields_rows_and_column_sums(self):
        figures, disagreements = extract_markdown(TALLY)
        by_name = figures_by_name(figures)
        self.assertEqual(by_name["table 1 rows"], 2)
        self.assertEqual(by_name["table 1 sum of Fired"], 19)
        self.assertEqual(by_name["table 1 sum of Held"], 5)
        self.assertEqual(disagreements, [])

    def test_a_column_with_an_empty_cell_yields_no_sum(self):
        figures, _ = extract_markdown(
            "| A | B |\n| --- | --- |\n| 1 | |\n| 2 | 3 |\n"
        )
        by_name = figures_by_name(figures)
        self.assertEqual(by_name["table 1 sum of A"], 3)
        self.assertNotIn("table 1 sum of B", by_name)

    def test_verdict_lines_extract_with_their_lines(self):
        figures, _ = extract_markdown(TALLY)
        by_name = {f["name"]: f for f in figures}
        self.assertEqual(by_name["Fired pairs"]["value"], 19)
        self.assertEqual(by_name["Fired pairs"]["where"], "line 8")
        self.assertEqual(by_name["Total receipts"]["value"], 50)

    def test_agreeing_components_raise_no_disagreement(self):
        _figures, disagreements = extract_markdown(TALLY)
        self.assertEqual(disagreements, [])

    def test_components_that_miss_the_headline_disagree(self):
        figures, disagreements = extract_markdown(HEADLINE_OFF)
        self.assertEqual(figures_by_name(figures)["Fired pairs"], 20)
        self.assertEqual(len(disagreements), 1)
        self.assertEqual(
            disagreements[0]["kind"], "self-disagreement"
        )
        self.assertIn("sum to 18", disagreements[0]["detail"])

    def test_a_non_sum_parenthetical_yields_no_figure(self):
        figures, _ = extract_markdown("Count: 4 (see the note)\n")
        self.assertEqual(figures, [])

    def test_prose_with_a_number_is_not_a_verdict_line(self):
        figures, _ = extract_markdown("Note: 3 things happened.\n")
        self.assertEqual(figures, [])


class ClaimsTests(unittest.TestCase):
    def test_claims_parse_in_both_forms(self):
        claims, malformed = parse_claims(
            "# the filing's figures\n"
            "entries = 19\n"
            "registry.json :: entries[].receipts = 50\n"
        )
        self.assertEqual(malformed, [])
        self.assertEqual(claims[0]["name"], "entries")
        self.assertEqual(claims[0]["file"], "")
        self.assertEqual(claims[1]["file"], "registry.json")
        self.assertEqual(claims[1]["figure"], 50)

    def test_a_line_in_neither_form_is_malformed(self):
        _claims, malformed = parse_claims("entries: nineteen\n")
        self.assertEqual(len(malformed), 1)
        self.assertEqual(malformed[0]["kind"], "malformed-claim")
