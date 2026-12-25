from statussourcekit import *  # noqa: F401,F403
import tempfile
from pathlib import Path
from gameright.core.statussource import (
    Read,
    parse_claims,
    run_source_check,
    source_check,
)
from statussourcekit import NOW, RunCase, stub_fetch


class CountTests(RunCase):
    def test_the_stated_method_corrects_the_claim(self):
        """The issue's first type case, in its figures:
        768 claimed, 1,515 under the stated method."""
        found, section, base = self.run_claims(
            "count: value = 768, roots = ledger, kind = matches, match = receipt\n",
            files={"ledger/ledger.txt": "receipt " * 1515},
        )
        outcome = section["outcomes"][0]
        self.assertEqual(outcome["state"], "refuted")
        self.assertIn("reads 1515, not 768", found.lines[1])

    def test_a_count_with_no_roots_states_no_method(self):
        found, section, _ = self.run_claims("count: value = 5\n")
        outcome = section["outcomes"][0]
        self.assertEqual(outcome["state"], "unverifiable")
        self.assertIn("no method stated", outcome["read"])

    def test_a_count_over_a_planted_tree_verifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "tree"
            root.mkdir()
            (root / "a.py").write_text("x\n", encoding="utf-8")
            (root / "b.py").write_text("y\n", encoding="utf-8")
            (root / "c.md").write_text("z\n", encoding="utf-8")
            claims = Path(tmp) / "claims.txt"
            claims.write_text(
                f"count: value = 2, roots = {root}, include = *.py\n",
                encoding="utf-8",
            )
            found, section = run_source_check(
                claims, fetch=stub_fetch({}), now=NOW
            )
        self.assertEqual(section["state"], "verified")
        self.assertEqual(found.status, "PASS")

    def test_include_and_exclude_globs_are_the_claims_own_method(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "tree"
            (root / "build").mkdir(parents=True)
            (root / "a.py").write_text("x\n", encoding="utf-8")
            (root / "b.py").write_text("y\n", encoding="utf-8")
            (root / "c.md").write_text("z\n", encoding="utf-8")
            (root / "build" / "d.py").write_text("w\n", encoding="utf-8")
            claims = Path(tmp) / "claims.txt"
            claims.write_text(
                f"count: value = 2, roots = {root}, include = *.py, "
                "exclude = build\n",
                encoding="utf-8",
            )
            found, section = run_source_check(
                claims, fetch=stub_fetch({}), now=NOW
            )
        self.assertEqual(section["state"], "verified")


class QuoteTests(RunCase):
    def test_a_span_the_source_carries_verifies(self):
        found, section, _ = self.run_claims(
            "quote: source = record.md, text = the quick brown fox\n",
            files={"record.md": "over the lazy dog,\nthe quick\nbrown fox jumps\n"},
        )
        self.assertEqual(section["outcomes"][0]["state"], "verified")

    def test_a_span_the_source_does_not_carry_refutes(self):
        found, section, _ = self.run_claims(
            "quote: source = record.md, text = the quick red fox\n",
            files={"record.md": "the quick brown fox\n"},
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")

    def test_an_unreadable_source_is_unverifiable(self):
        found, section, _ = self.run_claims(
            "quote: source = absent.md, text = anything\n"
        )
        self.assertEqual(section["outcomes"][0]["state"], "unverifiable")
