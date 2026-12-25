from statussourcekit import *  # noqa: F401,F403
import json
import unittest
from gameright.core.statussource import (
    Read,
    parse_claims,
    run_source_check,
    source_check,
)
from statussourcekit import RunCase, pypi_record, stub_fetch


class ParseTests(unittest.TestCase):
    def test_stated_forms_parse(self):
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
