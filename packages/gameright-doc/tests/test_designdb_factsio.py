"""The design database's fact-file forms (GR #2750): every fact file
in the standing corpus round-trips through the fact grain at data
identity, and the shapes the grain cannot carry refuse in plain
words. Pure — no database stands for these.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.doc.designdb import factsio  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]

#: The fact stratum as the crossing names it in this course
#: (GR #2750's design statement): the corpus's data files.
FACT_FILES = (
    "design/affected.yaml",
    "design/ci-deviations.toml",
    "design/doc-dupes-allow.json",
    "design/word-ban.toml",
    "design/routes.yaml",
    "design/roadmap.yaml",
    "design/platform_cases.yaml",
)


class FactRoundTripTests(unittest.TestCase):
    def test_corpus_fact_files_round_trip_at_data_identity(self):
        for rel in FACT_FILES:
            with self.subTest(file=rel):
                text = (ROOT / rel).read_text(encoding="utf-8")
                data = factsio.parse_fact_file(rel, text)
                triples = factsio.split_records(rel, data)
                rendered = factsio.dump_fact_file(
                    rel, factsio.join_records(triples)
                )
                reparsed = factsio.parse_fact_file(rel, rendered)
                self.assertEqual(
                    factsio.json_normalize(reparsed),
                    factsio.json_normalize(data),
                )

    def test_list_topped_file_keys_by_ordinal(self):
        triples = factsio.split_records(
            "design/doc-dupes-allow.json", [{"a": 1}, {"b": 2}]
        )
        self.assertEqual([t[0] for t in triples], ["[0]", "[1]"])
        self.assertEqual(
            factsio.join_records(triples), [{"a": 1}, {"b": 2}]
        )

    def test_scalar_top_level_refuses_in_plain_words(self):
        with self.assertRaises(factsio.FactsIoError):
            factsio.split_records("design/prove_rules.yaml", None)

    def test_leading_comment_lifts_and_json_has_none(self):
        text = "# First line.\n#\n# Second.\n\nversion: 1\n"
        self.assertEqual(
            factsio.leading_comment("design/x.yaml", text),
            "First line.\n\nSecond.",
        )
        self.assertEqual(
            factsio.leading_comment("design/x.json", text), ""
        )

    def test_render_carries_the_generated_notice(self):
        out = factsio.dump_fact_file("design/x.yaml", {"version": 1})
        self.assertTrue(out.startswith("# Generated from the design database"))
        out = factsio.dump_fact_file("design/x.json", {"version": 1})
        self.assertNotIn("Generated", out)


if __name__ == "__main__":
    unittest.main()
