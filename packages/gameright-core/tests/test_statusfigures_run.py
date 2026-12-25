from statusfigureskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, mcp, statusfigures
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusfigures import (
    extract_json,
    extract_markdown,
    parse_claims,
    run_figures_check,
)
from statusfigureskit import HEADLINE_OFF, NOW, TALLY, registry_specimen, write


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
