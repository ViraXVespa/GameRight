"""The skill registration check (issue #778): the
accounting half of the store's laws.

The load half was always enforced — ``load_store`` and
the pack suites make a malformed header, an unbundled
member, or an orphaned variant fail by construction.
These pins cover what stood uncovered: every skill
stated into exactly one accounting class from the
tree's own declarations, and every standing version pin
resolved against the store's declared versions, with
the coverage printed as a census. The fixture classes
prove the failure modes on synthetic stores. The companion
live run (``test_skillregistry_live``) was cut under #2028:
no true catch, and a kept family already invokes the same calls.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.skillpacks import Pack
from gameright.core.skillpins import Pin, extract_pins
from gameright.core.skillregistry import (
    CORPUS_MEASURED,
    DOC_STANDALONE,
    PACK_MEMBER,
    check_registration,
    corpus_states,
)
from gameright.core.skills import Skill


def _skill(name, version=1):
    return Skill(
        name=name,
        version=version,
        applies_when="a test is running",
        summary=f"The {name} fixture skill.",
        text=f"# {name}\n",
    )


def _pack(name, members):
    return Pack(name, 1, f"The {name} fixture pack.", tuple(members))


def _corpus(rows):
    import json

    return "\n".join(json.dumps(row) for row in rows) + "\n"


def _row(skill, state):
    return {"kind": "skill-coverage", "skill": skill, "state": state}


class AccountingFixtureTests(unittest.TestCase):
    def test_a_planted_unaccounted_skill_fails_naming_it(self):
        report = check_registration(
            [_skill("known"), _skill("ghost-skill")],
            {},
            [_pack("landing", ["known"])],
            _corpus([]),
            "The docs name known and nothing else.",
            [],
        )
        self.assertEqual(len(report.failures), 1)
        self.assertIn("ghost-skill", report.failures[0])
        self.assertIn("registered nowhere", report.failures[0])
        kinds = {r.name: r.kind for r in report.registrations}
        self.assertEqual(kinds["known"], PACK_MEMBER)
        self.assertIsNone(kinds["ghost-skill"])

    def test_the_failure_names_the_corpus_state_the_skill_stands_at(self):
        report = check_registration(
            [_skill("staged")],
            {},
            [],
            _corpus([_row("staged", "unmeasured")]),
            "No skill is named here.",
            [],
        )
        self.assertEqual(len(report.failures), 1)
        self.assertIn("staged", report.failures[0])
        self.assertIn("'unmeasured'", report.failures[0])

    def test_classes_derive_in_pack_corpus_doc_order(self):
        report = check_registration(
            [_skill("everywhere"), _skill("measured"), _skill("prose")],
            {},
            [_pack("prove", ["everywhere"])],
            _corpus([_row("everywhere", "measured"), _row("measured", "measured")]),
            "everywhere, measured and prose all stand named.",
            [],
        )
        self.assertEqual(report.failures, [])
        kinds = {r.name: r.kind for r in report.registrations}
        self.assertEqual(kinds["everywhere"], PACK_MEMBER)
        self.assertEqual(kinds["measured"], CORPUS_MEASURED)
        self.assertEqual(kinds["prose"], DOC_STANDALONE)

    def test_the_corpus_latest_row_rules(self):
        states = corpus_states(
            _corpus(
                [
                    _row("a-skill", "unmeasured"),
                    _row("a-skill", "measured"),
                    _row(None, "none"),
                    _row("b-skill", "measured"),
                    _row("b-skill", "unmeasured"),
                ]
            )
        )
        self.assertEqual(states, {"a-skill": "measured", "b-skill": "unmeasured"})

    def test_a_doc_prefix_does_not_account_for_the_longer_name(self):
        # The boundary rule reads whole tokens only.
        report = check_registration(
            [_skill("flow-gather-agent-terse")],
            {},
            [],
            _corpus([]),
            "The doc names `flow-gather-agent-terse-extra` only.",
            [],
        )
        self.assertEqual(len(report.failures), 1)
        self.assertIn("flow-gather-agent-terse", report.failures[0])

    def test_an_empty_store_fails_rather_than_passing_vacuously(self):
        report = check_registration([], {}, [], "", "", [])
        self.assertEqual(len(report.failures), 1)
        self.assertIn("no skills", report.failures[0])

    def test_a_variant_registers_with_its_base(self):
        variant = Skill(
            name="webby",
            version=1,
            applies_when="a test is running",
            summary="The web form.",
            text="# Webby\n",
            form_route="web",
        )
        report = check_registration(
            [_skill("webby")],
            {("webby", "web"): variant},
            [_pack("landing", ["webby"])],
            _corpus([]),
            "",
            [],
        )
        self.assertEqual(report.failures, [])
        self.assertTrue(
            any("route variant: webby.web" in line for line in report.lines)
        )


class PinFixtureTests(unittest.TestCase):
    def test_a_planted_dangling_pin_fails_naming_the_pin(self):
        report = check_registration(
            [_skill("known")],
            {},
            [_pack("landing", ["known"])],
            _corpus([]),
            "",
            [Pin("retired-skill", 2, "test_somewhere.a_test")],
        )
        self.assertEqual(len(report.failures), 1)
        self.assertIn("retired-skill", report.failures[0])
        self.assertIn("v2", report.failures[0])
        self.assertIn("test_somewhere.a_test", report.failures[0])
        self.assertIn("dangles", report.failures[0])

    def test_a_stale_pin_fails_naming_both_versions(self):
        report = check_registration(
            [_skill("bumped", version=3)],
            {},
            [_pack("landing", ["bumped"])],
            _corpus([]),
            "",
            [Pin("bumped", 2, "test_somewhere.a_test")],
        )
        self.assertEqual(len(report.failures), 1)
        self.assertIn("pins bumped at v2", report.failures[0])
        self.assertIn("stands at v3", report.failures[0])

    def test_the_census_states_pinned_and_unpinned(self):
        report = check_registration(
            [_skill("pinned-one"), _skill("loose-one")],
            {},
            [_pack("landing", ["pinned-one", "loose-one"])],
            _corpus([]),
            "",
            [Pin("pinned-one", 1, "test_somewhere.a_test")],
        )
        self.assertEqual(report.failures, [])
        census = "\n".join(report.lines)
        self.assertIn("pinned: pinned-one", census)
        self.assertIn("unpinned: loose-one", census)


LOOKUP_FORM = '''
import unittest


class PinTests(unittest.TestCase):
    def test_a_lookup_assert_is_a_pin(self):
        skill = next(s for s in load_skills() if s.name == "alpha")
        self.assertEqual(skill.version, 4)
'''

HELPER_FORM = '''
import unittest


def _carrier():
    return next(s for s in load_skills() if s.name == "beta")


class PinTests(unittest.TestCase):
    def test_a_helper_bound_assert_is_a_pin(self):
        carrier = _carrier()
        self.assertEqual(carrier.version, 3)
'''

PARSE_FIXTURE_FORM = '''
import unittest


class PinTests(unittest.TestCase):
    def test_a_parse_fixture_is_not_a_pin(self):
        skill = parse_skill(TEXT, "demo")
        self.assertEqual(skill.version, 2)
'''

ECHO_FORM = '''
import unittest


class PinTests(unittest.TestCase):
    def test_a_handler_echo_is_a_pin(self):
        ctx, out = _ctx("gamma")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(fields["version"], 5)

    def test_an_echo_without_a_subject_is_not_a_pin(self):
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(fields["version"], 5)
'''

NAMESPACE_FORM = '''
import unittest
from types import SimpleNamespace


class PinTests(unittest.TestCase):
    def test_a_namespace_named_echo_is_a_pin(self):
        ctx = Context(command, SimpleNamespace(name="delta"), out, full)
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(fields["version"], 1)
'''

LISTING_FORM = '''
import unittest


class PinTests(unittest.TestCase):
    def test_a_listing_stated_form_is_a_pin(self):
        self.assertIn("epsilon (v2) — form: base form — unmodified", text)

    def test_an_ungathered_string_is_not_a_pin(self):
        expected = "zeta (v9) — form: base form"
        self.assertIn("unrelated", text)
'''


class ExtractorFixtureTests(unittest.TestCase):
    def test_the_lookup_assert_form(self):
        pins = extract_pins(LOOKUP_FORM, "test_fixture")
        self.assertEqual(
            [(p.skill, p.version) for p in pins], [("alpha", 4)]
        )
        self.assertIn("test_a_lookup_assert_is_a_pin", pins[0].site)

    def test_the_helper_bound_form(self):
        pins = extract_pins(HELPER_FORM, "test_fixture")
        self.assertEqual([(p.skill, p.version) for p in pins], [("beta", 3)])

    def test_a_parse_fixture_is_not_gathered(self):
        self.assertEqual(extract_pins(PARSE_FIXTURE_FORM, "test_fixture"), [])

    def test_the_handler_echo_forms(self):
        pins = extract_pins(ECHO_FORM, "test_fixture")
        self.assertEqual([(p.skill, p.version) for p in pins], [("gamma", 5)])
        pins = extract_pins(NAMESPACE_FORM, "test_fixture")
        self.assertEqual([(p.skill, p.version) for p in pins], [("delta", 1)])

    def test_the_listing_stated_form(self):
        pins = extract_pins(LISTING_FORM, "test_fixture")
        self.assertEqual(
            [(p.skill, p.version) for p in pins], [("epsilon", 2)]
        )


if __name__ == "__main__":
    unittest.main()
