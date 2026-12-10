"""The pin between the subset readers (#295, finding F-014).

The routes subset — the indentation ``key: value`` shape of
design/routes.yaml, design/prove_rules.yaml, design/status.yaml
and the constitution's job-table block — has ONE value parser
(``gameright.core.found.parse_routes``) and, since #295, ONE
readability scan behind its two file judges
(``found._subset_scan_problem``, reached as ``_routes_problem``
for routes and ``_prove_rules_problem`` for prove-rules). F-014
found five hand-rolled readers and no test holding any two of
them to the same reading; the value parser was consolidated by
the landings since (#277 rode prove-rules on parse_routes
deliberately), the scan was still a hand copy in prove.py, and
nothing fed the same documents through both judges.

This suite is the mechanism instead: one corpus of subset
documents — valid, invalid, and the edges — goes through both
scans asserting identical accept/refuse judgement, through the
consumers (``read_routes``, ``prove_ruleset``, ``read_job_table``)
asserting agreement on the fields each claims to read, and the
two judges' deliberate wording differences (each file's noun,
each file's line clipping) are pinned exactly, so unifying or
changing a message is a conscious act, never a drift.

The other subset grammars are different formats with their own
readers and stay out of this pin by design: the roadmap subset
(doc's parse_roadmap — its agreement with the status packet is
pinned by gameright-doc's test_roadmap_packet_parity, #264),
task-file heads, changelog entries, and deps.toml.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.found import _routes_problem, parse_routes, read_routes
from gameright.prove.botstatus import read_job_table
from gameright.prove.prove import _prove_rules_problem, prove_ruleset

REPO_ROOT = Path(__file__).resolve().parents[3]

# (name, text) — every document is fed through both scans.
CORPUS: list[tuple[str, str]] = [
    ("flat map", "name: demo\nversion: 2\n"),
    ("nested map", "ship:\n  target: pages\n  source: site\n"),
    ("deep nesting", "a:\n  b:\n    c:\n      leaf: yes\n"),
    ("flow list", "code_roots: [packages, tools]\n"),
    ("empty flow list", "code_roots: []\n"),
    ("block list", "owners:\n  - mira\n  - jon\n"),
    ("empty map value", "jobs: {}\n"),
    ("inline map kept literal", "point: {x: 1, y: 2}\n"),
    ("block scalar literal", "notes: |\n  anything at all\n  no colon shape\n"),
    ("block scalar folded", "notes: >\n  folded text\n  more text\nafter: 1\n"),
    ("comments interleaved", "# head\na: 1\n  # not a comment line shape\nb: 2\n"),
    ("single-quoted scalar", "name: 'demo x'\n"),
    ("double-quoted scalar", 'name: "demo x"\n'),
    ("quoted key", "'my key': 1\n"),
    ("value with a colon", "url: https://example.test/a:b\n"),
    ("duplicate keys", "a: 1\na: 2\n"),
    ("unicode values", "name: café ☃\n"),
    ("crlf endings", "a: 1\r\nb: 2\r\n"),
    ("tab-indented line", "a:\n\tb: 1\n"),
    ("list under a key", "checks:\n  - one\n  - two\n"),
    ("empty text", ""),
    ("blank lines only", "\n\n  \n"),
    ("comments only", "# one\n# two\n"),
    ("list only, no keys", "- one\n- two\n"),
    ("bare scalar document", "just a string\n"),
    ("line without a colon", "a: 1\nnot an entry\n"),
    ("unclosed flow list", "a: [one, two\n"),
    ("unclosed inline map", "a: {x: 1\n"),
    ("bad line after a block scalar", "notes: |\n  literal\nbroken line\n"),
    ("bad line inside block scalar is literal", "notes: |\n  broken line\na: 1\n"),
    ("eighty-char line, no colon", "x" * 80 + "\n"),
    ("long line, no colon", "nocolon" + "y" * 120 + "\n"),
    ("long unclosed list", "k: [" + "z" * 120 + "\n"),
]


class ScanJudgementEquivalenceTests(unittest.TestCase):
    """Both readability scans judge every corpus document alike."""

    def test_scans_agree_on_accept_refuse(self):
        for name, text in CORPUS:
            with self.subTest(document=name):
                routes_refusal = _routes_problem(text) != ""
                rules_refusal = _prove_rules_problem(text) != ""
                self.assertEqual(
                    routes_refusal,
                    rules_refusal,
                    f"routes scan {'refuses' if routes_refusal else 'accepts'} "
                    f"but prove-rules scan "
                    f"{'refuses' if rules_refusal else 'accepts'}: {text!r}",
                )

    def test_scan_acceptance_matches_the_parser_consumers(self):
        # Where the scans accept, the file consumers standing on
        # parse_routes read the document without a problem; where
        # they refuse, read_routes refuses it too.
        for name, text in CORPUS:
            with self.subTest(document=name):
                with tempfile.TemporaryDirectory() as td:
                    path = Path(td) / "routes.yaml"
                    path.write_text(text, encoding="utf-8")
                    data, problem = read_routes(path)
                if _routes_problem(text):
                    self.assertIsNone(data)
                    self.assertNotEqual("", problem)
                else:
                    self.assertEqual("", problem)
                    self.assertEqual(parse_routes(text), data)


class ScanWordingPinsTests(unittest.TestCase):
    """The two judges' messages differ only where they ever did:
    the file's noun, and the line clipping. Pinned exactly."""

    def test_no_colon_line_wording(self):
        text = "a: 1\nnot an entry\n"
        self.assertEqual(
            "line 2 is not a routes entry: 'not an entry' has no 'key:' shape",
            _routes_problem(text),
        )
        self.assertEqual(
            "line 2 is not a prove-rules entry: 'not an entry' has no 'key:' shape",
            _prove_rules_problem(text),
        )

    def test_empty_document_wording(self):
        self.assertEqual(
            "the file holds no routes entries (it is empty, or comments only)",
            _routes_problem(""),
        )
        self.assertEqual(
            "the file holds no prove-rules entries (it is empty, or comments only)",
            _prove_rules_problem(""),
        )

    def test_list_only_wording(self):
        text = "- one\n- two\n"
        self.assertEqual(
            "the file holds no 'key:' entries (it is a list, not a routes mapping)",
            _routes_problem(text),
        )
        self.assertEqual(
            "the file holds no 'key:' entries (it is a list, not a prove-rules mapping)",
            _prove_rules_problem(text),
        )

    def test_long_line_clipping_differs_by_design(self):
        # routes clips with _clip (77 chars + "..."), prove-rules
        # takes the raw first 80 — the one byte-level difference
        # the shared scan preserves.
        text = "nocolon" + "y" * 120 + "\n"
        self.assertEqual(
            f"line 1 is not a routes entry: {'nocolon' + 'y' * 70 + '...'!r} "
            "has no 'key:' shape",
            _routes_problem(text),
        )
        self.assertEqual(
            f"line 1 is not a prove-rules entry: {('nocolon' + 'y' * 120)[:80]!r} "
            "has no 'key:' shape",
            _prove_rules_problem(text),
        )

    def test_unclosed_list_wording(self):
        text = "a: [one, two\n"
        self.assertEqual(
            "line 1 opens a '[' list it never closes: 'a: [one, two'",
            _routes_problem(text),
        )
        self.assertEqual(
            "line 1 opens a '[' list it never closes: 'a: [one, two'",
            _prove_rules_problem(text),
        )


class ConsumerAgreementTests(unittest.TestCase):
    """The consumers read the fields they claim from one parse."""

    def test_ruleset_fields_agree_with_the_parse(self):
        text = (
            "checks:\n"
            "  catalogs:\n"
            "    classes: [drift, stale]\n"
            "  docs-size:\n"
            "    limit: 12000\n"
            "  selftests:\n"
            "    enabled: false\n"
        )
        parsed = parse_routes(text)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "design").mkdir()
            (root / "design" / "prove_rules.yaml").write_text(text, encoding="utf-8")
            ruleset, problem = prove_ruleset(root)
        self.assertEqual("", problem)
        self.assertIsNotNone(ruleset)
        assert ruleset is not None
        # the fields prove claims to read, as the parse read them
        self.assertEqual(
            tuple(parsed["checks"]["catalogs"]["classes"]),
            ruleset["catalogs"]["classes"],
        )
        self.assertEqual(
            int(parsed["checks"]["docs-size"]["limit"]),
            ruleset["docs-size"]["limit"],
        )
        self.assertFalse(ruleset["selftests"]["enabled"])

    def test_job_table_fields_agree_with_the_parse(self):
        block = (
            "jobs:\n"
            "  size-sweep:\n"
            "    goal: Every file stands under the floor.\n"
            "    tools: [prove file-cap, prove script-cap]\n"
        )
        parsed = parse_routes(block)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "protocol").mkdir()
            (root / "protocol" / "refactorer.md").write_text(
                "# Constitution\n\n```yaml\n" + block + "```\n", encoding="utf-8"
            )
            jobs, problem = read_job_table(root)
        self.assertEqual("", problem)
        self.assertEqual(1, len(jobs))
        job_id, goal, tools = jobs[0]
        self.assertEqual("size-sweep", job_id)
        self.assertEqual(parsed["jobs"]["size-sweep"]["goal"], goal)
        self.assertEqual(tuple(parsed["jobs"]["size-sweep"]["tools"]), tools)


class RealFixtureAgreementTests(unittest.TestCase):
    """This tree's own subset files, through every reader of them."""

    @unittest.skipUnless(
        (REPO_ROOT / "design" / "routes.yaml").is_file(),
        "the source tree itself is absent (wheel install)",
    )
    def test_this_trees_routes_reads_the_same_everywhere(self):
        text = (REPO_ROOT / "design" / "routes.yaml").read_text(encoding="utf-8-sig")
        self.assertEqual("", _routes_problem(text))
        data, problem = read_routes(REPO_ROOT / "design" / "routes.yaml")
        self.assertEqual("", problem)
        self.assertEqual(parse_routes(text), data)

    @unittest.skipUnless(
        (REPO_ROOT / "design" / "prove_rules.yaml").is_file(),
        "the source tree itself is absent (wheel install)",
    )
    def test_this_trees_ruleset_reads_clean(self):
        text = (REPO_ROOT / "design" / "prove_rules.yaml").read_text(
            encoding="utf-8-sig"
        )
        self.assertEqual("", _prove_rules_problem(text))
        self.assertEqual("", _routes_problem(text))
        ruleset, problem = prove_ruleset(REPO_ROOT)
        self.assertEqual("", problem)
        self.assertIsNotNone(ruleset)

    @unittest.skipUnless(
        (REPO_ROOT / "examples" / "sample-project" / "design" / "routes.yaml").is_file(),
        "the source tree itself is absent (wheel install)",
    )
    def test_sample_project_routes_reads_clean(self):
        path = REPO_ROOT / "examples" / "sample-project" / "design" / "routes.yaml"
        text = path.read_text(encoding="utf-8-sig")
        self.assertEqual("", _routes_problem(text))
        data, problem = read_routes(path)
        self.assertEqual("", problem)
        self.assertEqual(parse_routes(text), data)


if __name__ == "__main__":
    unittest.main()
