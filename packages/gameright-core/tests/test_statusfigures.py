"""The figures check (issue #1046): the extraction
(the JSON walk — entry counts, per-entry record counts,
totals over entries; the markdown read — table rows and
column sums, denominated verdict lines, headline
components checked against the headline), the claims
read and its verdicts (agree, disagreed with its named
classes, unverified over an unread or figureless
source), and the handler's plain-words refusal.

The registry specimen is the issue's own: a filing
claiming 20 mechanism-fired pairs where its registry
held 19 entries with 50 receipts in all, one entry
armed never and fired never. The matching specimen
must pass clean; the disagreement specimen must flag.
No test touches a live record; the handler tests run
over temporary files."""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statusfigures
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusfigures import (
    extract_json,
    extract_markdown,
    parse_claims,
    run_figures_check,
)

NOW = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)


def registry_specimen() -> str:
    """19 entries, 50 receipts in all, one entry that
    armed never and fired never (the issue's specimen)."""
    counts = [3] * 10 + [2] * 6 + [4] * 2
    entries = []
    for index, count in enumerate(counts):
        entries.append(
            {
                "name": f"mechanism-{index}",
                "receipts": [f"receipt-{n}" for n in range(count)],
                "fired": 1,
            }
        )
    entries.append({"name": "dormant", "receipts": [], "fired": 0})
    return json.dumps({"entries": entries}, indent=1)


TALLY = """\
# Sittings record

| Pass | Fired | Held |
| --- | --- | --- |
| 1 | 12 | 3 |
| 2 | 7 | 2 |

Fired pairs: 19
Total receipts: 50 (30 + 20)
"""

HEADLINE_OFF = """\
# Filing summary

Fired pairs: 20 (10 + 8)
"""


def write(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def figures_by_name(figures):
    return {figure["name"]: figure["value"] for figure in figures}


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


class RunTests(unittest.TestCase):
    def run_check(self, root: Path, sources, claims=None):
        return run_figures_check(
            [root / name for name in sources],
            (root / claims) if claims else None,
            now=NOW,
        )

    def test_the_matching_specimen_passes_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "registry.json", registry_specimen())
            write(
                root,
                "claims.txt",
                "entries = 19\nentries[].receipts = 50\n",
            )
            found, section = self.run_check(
                root, ["registry.json"], "claims.txt"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "agree")
        self.assertEqual(found.fields["disagreements"], 0)

    def test_the_disagreement_specimen_flags(self):
        # The issue's specimen: the filing claims 20
        # pairs; its registry holds 19.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "registry.json", registry_specimen())
            write(root, "claims.txt", "entries = 20\n")
            found, section = self.run_check(
                root, ["registry.json"], "claims.txt"
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "disagreed")
        kinds = [d["kind"] for d in section["disagreements"]]
        self.assertEqual(kinds, ["claim-mismatch"])
        self.assertTrue(
            any(
                "carries 19" in line for line in found.lines
            )
        )

    def test_a_headline_that_misses_its_components_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "filing.md", HEADLINE_OFF)
            found, section = self.run_check(root, ["filing.md"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "disagreed")
        kinds = [d["kind"] for d in section["disagreements"]]
        self.assertEqual(kinds, ["self-disagreement"])

    def test_extraction_without_claims_passes_as_extracted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tally.md", TALLY)
            found, section = self.run_check(root, ["tally.md"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "extracted")
        self.assertGreater(found.fields["figures"], 0)

    def test_an_unmatched_claim_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "registry.json", registry_specimen())
            write(root, "claims.txt", "verdicts = 7\n")
            found, section = self.run_check(
                root, ["registry.json"], "claims.txt"
            )
        self.assertEqual(found.status, "FAIL")
        kinds = [d["kind"] for d in section["disagreements"]]
        self.assertEqual(kinds, ["unmatched-claim"])

    def test_an_ambiguous_claim_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "one.md", "Pairs: 3\n")
            write(root, "two.md", "Pairs: 4\n")
            write(root, "claims.txt", "Pairs = 3\n")
            found, section = self.run_check(
                root, ["one.md", "two.md"], "claims.txt"
            )
        self.assertEqual(found.status, "FAIL")
        kinds = [d["kind"] for d in section["disagreements"]]
        self.assertEqual(kinds, ["ambiguous-claim"])

    def test_a_file_qualified_claim_disambiguates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "one.md", "Pairs: 3\n")
            write(root, "two.md", "Pairs: 4\n")
            write(root, "claims.txt", "two.md :: Pairs = 4\n")
            found, section = self.run_check(
                root, ["one.md", "two.md"], "claims.txt"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "agree")

    def test_an_unread_source_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found, section = self.run_check(root, ["missing.json"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")

    def test_a_figureless_source_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "prose.md", "# Just prose\n\nNo counts.\n")
            found, section = self.run_check(root, ["prose.md"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("no figures" in line for line in found.lines)
        )

    def test_an_unparseable_json_source_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "broken.json", "{not json")
            found, section = self.run_check(root, ["broken.json"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("does not parse as JSON" in line for line in found.lines)
        )

    def test_an_unread_claims_file_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "registry.json", registry_specimen())
            found, section = self.run_check(
                root, ["registry.json"], "missing-claims.txt"
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")

    def test_the_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "registry.json", registry_specimen())
            write(root, "claims.txt", "entries = 19\n")
            found, _section = self.run_check(
                root, ["registry.json"], "claims.txt"
            )
            self.assertEqual(found.status, "PASS")
            self.assertEqual(
                sorted(p.name for p in root.iterdir()),
                ["claims.txt", "registry.json"],
            )


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "figures-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusfigures.figures_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(source=[], claims="")
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_no_sources_refuses_in_plain_words(self):
        status, fields, lines = self.dispatch(self.base_args())
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-sources")
        self.assertTrue(any("did not run" in line for line in lines))

    def test_the_handler_runs_the_matching_specimen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry_path = write(
                root, "registry.json", registry_specimen()
            )
            claims_path = write(
                root, "claims.txt", "entries = 19\n"
            )
            status, fields, _lines = self.dispatch(
                self.base_args(
                    source=[str(registry_path)],
                    claims=str(claims_path),
                )
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "agree")

    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "figures-check")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
