"""The source check (issue #1042): the claims read
(denominated forms parsed, a line in no form malformed
and named), each class at its stated strength against
its live read — PyPI existence and version, the family
under a stem, a domain's RDAP registration state, a
GitHub handle's account record, a count re-run under
its stated method, a quotation read at its source —
and unverifiable denominated with its reason (no
source named, no method stated, a source unreachable
or refusing).

The specimens are the issue's two type cases: a count
claimed at 768 whose stated method re-reads 1,515,
and a domain claimed clear that an RDAP read shows
registered. No test touches a live source: every
network read is a stub keyed by URL, and the handler
tests run over the local classes (count, quote) over
temporary files. One specimen runs the whole check
over a temporary tree and reads the tree back
byte-for-byte: the check writes nothing.
"""
import hashlib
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

from gameright.core import definitions, statussource
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statussource import (
    Read,
    parse_claims,
    run_source_check,
    source_check,
)

NOW = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)


def stub_fetch(mapping):
    """A fetch over a URL → Read table; an unstubbed
    URL is a read that never landed."""
    calls = []

    def fetch(url):
        calls.append(url)
        return mapping.get(url, Read(None, problem="no stub for the read"))

    fetch.calls = calls
    return fetch


def pypi_record(name, version):
    return Read(200, json.dumps({"info": {"name": name, "version": version}}))


class ParseTests(unittest.TestCase):
    def test_denominated_forms_parse(self):
        claims, malformed = parse_claims(
            "# a comment\n"
            "\n"
            "pypi: package = gameright, version = 0.3.4\n"
            "count: value = 3, roots = a b, include = *.py\n"
            "quote: source = doc.md, text = a span, with a comma\n"
        )
        self.assertEqual(malformed, [])
        self.assertEqual([c["cls"] for c in claims], ["pypi", "count", "quote"])
        self.assertEqual(claims[0]["fields"]["version"], "0.3.4")
        self.assertEqual(claims[1]["fields"]["roots"], "a b")
        self.assertEqual(claims[2]["fields"]["text"], "a span, with a comma")
        self.assertEqual(claims[2]["line"], 5)

    def test_a_line_in_no_form_is_malformed_and_named(self):
        claims, malformed = parse_claims(
            "the moon is green\nbogus: x = 1\npypi: package = gameright\n"
        )
        self.assertEqual(len(claims), 1)
        self.assertEqual([m["line"] for m in malformed], [1, 2])


class RunCase(unittest.TestCase):
    def run_claims(self, text, fetch=None, files=None):
        """(Found, section) for one claims file in a
        temporary tree, with any named files planted."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for name, content in (files or {}).items():
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        claims_path = base / "claims.txt"
        claims_path.write_text(text, encoding="utf-8")
        found, section = run_source_check(
            claims_path,
            fetch=fetch or stub_fetch({}),
            now=NOW,
        )
        return found, section, base


class PypiTests(RunCase):
    URL = "https://pypi.org/pypi/gameright/json"

    def test_verified_at_the_claimed_version(self):
        found, section, _ = self.run_claims(
            "pypi: package = gameright, version = 0.3.4\n",
            fetch=stub_fetch({self.URL: pypi_record("gameright", "0.3.4")}),
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "verified")
        self.assertIn("gameright at version 0.3.4", found.lines[1])

    def test_a_version_the_record_does_not_carry_refutes(self):
        found, section, _ = self.run_claims(
            "pypi: package = gameright, version = 9.9.9\n",
            fetch=stub_fetch({self.URL: pypi_record("gameright", "0.3.4")}),
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["outcomes"][0]["state"], "refuted")
        self.assertIn("not 9.9.9", found.lines[1])

    def test_no_such_package_refutes(self):
        found, section, _ = self.run_claims(
            "pypi: package = gameright-nope\n",
            fetch=stub_fetch(
                {"https://pypi.org/pypi/gameright-nope/json": Read(404, "")}
            ),
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")

    def test_an_unlanded_read_is_unverifiable_never_refuted(self):
        found, section, _ = self.run_claims("pypi: package = gameright\n")
        self.assertEqual(section["outcomes"][0]["state"], "unverifiable")
        self.assertEqual(section["state"], "unverifiable")
        self.assertEqual(found.status, "FAIL")


class FamilyTests(RunCase):
    def test_the_family_standing_verifies(self):
        fetch = stub_fetch(
            {
                "https://pypi.org/pypi/gameright/json": pypi_record(
                    "gameright", "0.3.4"
                ),
                "https://pypi.org/pypi/gameright-core/json": pypi_record(
                    "gameright-core", "0.3.4"
                ),
            }
        )
        found, section, _ = self.run_claims(
            "pypi-family: stem = gameright, members = gameright gameright-core\n",
            fetch=fetch,
        )
        self.assertEqual(section["state"], "verified")

    def test_a_member_pypi_does_not_carry_refutes(self):
        fetch = stub_fetch(
            {
                "https://pypi.org/pypi/gameright/json": pypi_record(
                    "gameright", "0.3.4"
                ),
                "https://pypi.org/pypi/gameright-nope/json": Read(404, ""),
            }
        )
        found, section, _ = self.run_claims(
            "pypi-family: stem = gameright, members = gameright gameright-nope\n",
            fetch=fetch,
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")
        self.assertIn("gameright-nope", found.lines[1])

    def test_a_member_outside_the_stem_refutes(self):
        found, section, _ = self.run_claims(
            "pypi-family: stem = gameright, members = otheright\n"
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")
        self.assertIn("does not stand under the stem", found.lines[1])


class DomainTests(RunCase):
    URL = "https://rdap.org/domain/candidatename.com"

    def test_rdap_refutes_a_clear_claim(self):
        """The issue's second type case: the document
        spent a delegation read as a registration read;
        the RDAP read shows the domain registered."""
        fetch = stub_fetch(
            {
                self.URL: Read(
                    200,
                    json.dumps(
                        {
                            "ldhName": "candidatename.com",
                            "entities": [
                                {"roles": ["registrar"], "handle": "REG-1"}
                            ],
                        }
                    ),
                )
            }
        )
        found, section, _ = self.run_claims(
            "domain: name = candidatename.com, state = unregistered\n",
            fetch=fetch,
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")
        self.assertIn("registered", found.lines[1])
        self.assertIn("registrar REG-1", found.lines[1])

    def test_rdap_verifies_both_states(self):
        fetch = stub_fetch({self.URL: Read(404, "")})
        found, section, _ = self.run_claims(
            "domain: name = candidatename.com, state = unregistered\n",
            fetch=fetch,
        )
        self.assertEqual(section["state"], "verified")

    def test_an_rdap_answer_the_check_does_not_spend_is_unverifiable(self):
        fetch = stub_fetch({self.URL: Read(501, "")})
        found, section, _ = self.run_claims(
            "domain: name = candidatename.com, state = registered\n",
            fetch=fetch,
        )
        self.assertEqual(section["outcomes"][0]["state"], "unverifiable")


class HandleTests(RunCase):
    URL = "https://api.github.com/users/ViraXVespa"

    def test_the_account_record_verifies(self):
        fetch = stub_fetch(
            {
                self.URL: Read(
                    200,
                    json.dumps({"login": "ViraXVespa", "type": "User"}),
                )
            }
        )
        found, section, _ = self.run_claims(
            "github-handle: handle = ViraXVespa, kind = user\n", fetch=fetch
        )
        self.assertEqual(section["state"], "verified")

    def test_a_kind_the_record_does_not_carry_refutes(self):
        fetch = stub_fetch(
            {
                self.URL: Read(
                    200,
                    json.dumps({"login": "ViraXVespa", "type": "User"}),
                )
            }
        )
        found, section, _ = self.run_claims(
            "github-handle: handle = ViraXVespa, kind = org\n", fetch=fetch
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")

    def test_no_such_account_refutes_and_a_refused_read_does_not(self):
        fetch = stub_fetch({self.URL: Read(404, "")})
        found, section, _ = self.run_claims(
            "github-handle: handle = ViraXVespa\n", fetch=fetch
        )
        self.assertEqual(section["outcomes"][0]["state"], "refuted")
        fetch = stub_fetch({self.URL: Read(403, "")})
        found, section, _ = self.run_claims(
            "github-handle: handle = ViraXVespa\n", fetch=fetch
        )
        self.assertEqual(section["outcomes"][0]["state"], "unverifiable")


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


class RunShapeTests(RunCase):
    def test_no_claims_is_unverifiable_never_a_pass(self):
        found, section, _ = self.run_claims("# only a comment\n")
        self.assertEqual(section["state"], "unverifiable")
        self.assertEqual(found.status, "FAIL")

    def test_a_missing_claims_file_is_unverifiable(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, section = run_source_check(
                Path(tmp) / "absent.txt", fetch=stub_fetch({}), now=NOW
            )
        self.assertEqual(section["state"], "unverifiable")
        self.assertIn("is not a file", section["claims_problem"])

    def test_a_malformed_line_fails_the_run_and_is_named(self):
        found, section, base = self.run_claims(
            "count: value = 1, roots = one\nnot a claim\n",
            files={"one/a.txt": "x\n"},
        )
        self.assertEqual(section["state"], "refuted")
        self.assertTrue(
            any("malformed claim (line 2)" in line for line in found.lines),
            found.lines,
        )

    def test_the_check_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "tree").mkdir()
            (base / "tree" / "a.py").write_text("x\n", encoding="utf-8")
            (base / "record.md").write_text(
                "the quick brown fox\n", encoding="utf-8"
            )
            claims = base / "claims.txt"
            claims.write_text(
                f"count: value = 1, roots = {base}/tree\n"
                "quote: source = record.md, text = the quick brown fox\n",
                encoding="utf-8",
            )

            def snapshot():
                return {
                    str(path.relative_to(base)): hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    for path in sorted(base.rglob("*"))
                    if path.is_file()
                }

            before = snapshot()
            found, section = run_source_check(
                claims, fetch=stub_fetch({}), now=NOW
            )
            self.assertEqual(section["state"], "verified")
            self.assertEqual(snapshot(), before)


class HandlerTests(unittest.TestCase):
    def ctx(self, **args):
        return SimpleNamespace(args=SimpleNamespace(**args), out=[])

    def test_no_claims_is_a_plain_words_refusal(self):
        ctx = self.ctx(claims="", document="")
        status, fields = source_check(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-claims")
        self.assertIn("name the claims", ctx.out[0])

    def test_the_command_dispatches_under_its_registered_id(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "source-check")
        self.assertEqual(command.id, "status source-check")
        with tempfile.TemporaryDirectory() as tmp:
            claims = Path(tmp) / "claims.txt"
            claims.write_text("count: value = 5\n", encoding="utf-8")
            stream = io.StringIO()
            out = Reporter(stream)
            args = SimpleNamespace(claims=str(claims), document="")
            ctx = Context(command, args, out, registry)
            status, fields = source_check(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverifiable")
        self.assertTrue(
            any("no method stated" in line for line in out.buffered),
            out.buffered,
        )

    def test_the_handler_runs_the_local_classes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tree = base / "tree"
            tree.mkdir()
            (tree / "a.txt").write_text("x\n", encoding="utf-8")
            claims = base / "claims.txt"
            claims.write_text(
                f"count: value = 1, roots = {tree}\n", encoding="utf-8"
            )
            ctx = self.ctx(claims=str(claims), document="")
            status, fields = source_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "verified")
        self.assertTrue(any("verified" in line for line in ctx.out))


if __name__ == "__main__":
    unittest.main()
