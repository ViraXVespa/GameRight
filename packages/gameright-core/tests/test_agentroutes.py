"""Agent routes (issue #557, slice S1): the capability model
as data — closed axis vocabularies, the presets' exact
vectors, the declaration grammar in design/routes.yaml's
boot section, and its refusals in plain words. The read's
own pins live in test_routesread.py.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.agentroutes import (
    AXES, PRESETS, RouteError, classify, validate_vector, vector_text,
)
from gameright.core.found import parse_routes
from gameright.core.routedecl import declared_routes

DECLARED = """\
boot:
  routes:
    local:
    cloud:
    review-tablet:
      reach: none
      code: emit
      execution: none
      persistence: session
  profiles:
    grok-build:
      route: local
    tablet-reviewer:
      route: review-tablet
    night-reader:
      reach: none
      code: none
      execution: none
      persistence: session
"""

CUSTOM = {"reach": "none", "code": "emit",
          "execution": "none", "persistence": "session"}


def _declared(text=DECLARED):
    return declared_routes(parse_routes(text))


class ModelTests(unittest.TestCase):
    def test_the_axes_and_their_vocabularies_are_the_model(self):
        self.assertEqual(dict(AXES), {
            "reach": ("local", "hosted", "none"),
            "code": ("write", "propose", "emit", "none"),
            "execution": ("full", "host-mediated", "none"),
            "persistence": ("workspace", "session")})

    def test_each_preset_resolves_to_its_exact_vector(self):
        self.assertEqual(PRESETS["local"], {
            "reach": "local", "code": "write",
            "execution": "full", "persistence": "workspace"})
        self.assertEqual(PRESETS["cloud"], {
            "reach": "hosted", "code": "propose",
            "execution": "full", "persistence": "workspace"})
        self.assertEqual(PRESETS["web"], {
            "reach": "none", "code": "emit",
            "execution": "host-mediated", "persistence": "session"})


class ValidateVectorTests(unittest.TestCase):
    def test_each_axis_refuses_a_value_outside_its_closed_set(self):
        for axis, values in AXES:
            bad = dict(PRESETS["local"], **{axis: "sideways"})
            with self.assertRaises(RouteError) as caught:
                validate_vector(bad, "a test vector")
            message = str(caught.exception)
            self.assertIn(axis, message)
            self.assertIn("'sideways'", message)
            for value in values:
                self.assertIn(value, message)

    def test_a_missing_axis_is_refused_and_named(self):
        bad = dict(PRESETS["local"])
        del bad["persistence"]
        with self.assertRaises(RouteError) as caught:
            validate_vector(bad, "a test vector")
        self.assertIn("persistence", str(caught.exception))

    def test_an_unknown_capability_key_is_refused(self):
        with self.assertRaises(RouteError) as caught:
            validate_vector(dict(PRESETS["local"], speed="fast"), "x")
        self.assertIn("'speed'", str(caught.exception))


class ClassifyTests(unittest.TestCase):
    def test_each_preset_vector_classifies_to_itself(self):
        for name, vector in PRESETS.items():
            self.assertEqual(classify(dict(vector)), (name, []))

    def test_a_custom_vector_reports_its_nearest_preset(self):
        exact, nearest = classify(dict(CUSTOM))
        self.assertIsNone(exact)
        self.assertEqual(nearest, [("web", ("execution",))])

    def test_a_tie_names_every_preset_at_that_distance(self):
        vector = {"reach": "local", "code": "propose",
                  "execution": "full", "persistence": "workspace"}
        exact, nearest = classify(vector)
        self.assertIsNone(exact)
        self.assertEqual(nearest,
                         [("local", ("code",)), ("cloud", ("reach",))])


class DeclaredRoutesTests(unittest.TestCase):
    def test_two_presets_and_a_custom_route_resolve(self):
        routes, _profiles = _declared()
        self.assertEqual([r.name for r in routes],
                         ["local", "cloud", "review-tablet"])
        self.assertEqual(routes[0].vector, PRESETS["local"])
        self.assertEqual(routes[0].preset, "local")
        custom = routes[2]
        self.assertIsNone(custom.preset)
        # The custom vector round-trips: what was declared is
        # exactly what the reader holds.
        self.assertEqual(custom.vector, CUSTOM)
        self.assertEqual(vector_text(custom.vector),
                         "reach none, code emit, execution none, "
                         "persistence session")

    def test_profiles_ride_routes_or_carry_their_own_vector(self):
        _routes, profiles = _declared()
        by_name = {p.name: p for p in profiles}
        self.assertEqual(by_name["grok-build"].route, "local")
        self.assertEqual(by_name["grok-build"].vector, PRESETS["local"])
        self.assertEqual(by_name["tablet-reviewer"].route, "review-tablet")
        self.assertEqual(by_name["tablet-reviewer"].vector, CUSTOM)
        self.assertIsNone(by_name["night-reader"].route)
        self.assertEqual(by_name["night-reader"].vector["code"], "none")

    def test_no_boot_section_declares_nothing(self):
        self.assertEqual(declared_routes({}), ([], []))
        self.assertEqual(
            declared_routes({"boot": {"agents": "A.md"}}), ([], []))

    def test_the_grammar_refusals(self):
        # Each case: the fixture with one break, and a word the
        # refusal must name.
        cases = [
            # a preset with capability lines of its own
            (DECLARED.replace("    local:\n",
                              "    local:\n      reach: local\n"), "fixed"),
            # a custom route missing an axis
            (DECLARED.replace("      persistence: session\n", "", 1),
             "persistence"),
            # an axis value outside its closed set
            (DECLARED.replace("reach: none", "reach: sideways"),
             "'sideways'"),
            # a route name that is not a slug
            (DECLARED.replace("review-tablet:", "Review Tablet:"), "slug"),
            # a profile naming a route nothing declares
            (DECLARED.replace("route: local", "route: nowhere"),
             "'nowhere'"),
            # a profile with a route AND capabilities
            (DECLARED.replace("      route: local\n",
                              "      route: local\n      reach: local\n"),
             "one or the other"),
            # a profile carrying an unknown key
            (DECLARED.replace("      route: local\n",
                              "      route: local\n      mood: calm\n"),
             "'mood'"),
        ]
        for text, named in cases:
            with self.subTest(named=named):
                with self.assertRaises(RouteError) as caught:
                    _declared(text)
                self.assertIn(named, str(caught.exception))

    def test_routes_as_a_list_is_refused(self):
        with self.assertRaises(RouteError) as caught:
            declared_routes({"boot": {"routes": ["local", "cloud"]}})
        self.assertIn("mapping", str(caught.exception))


FACTS = DECLARED.replace(
    "    grok-build:\n      route: local\n",
    "    grok-build:\n"
    "      route: local\n"
    "      boot: run the named command\n"
    "      files:\n"
    "        .grok/config.toml: Grok's project config\n"
    "      allow:\n"
    "        - the same-system work the task names\n"
    "      ask:\n"
    "        - a design decision\n"
    "      addendum: worktree rules stand in BOT.md\n",
)


class ProfileFactsTests(unittest.TestCase):
    """Issue #557, slice S2: a profile's facts live in the
    same declaration the generation renders from."""

    def test_facts_parse_into_the_profile(self):
        _routes, profiles = _declared(FACTS)
        by_name = {p.name: p for p in profiles}
        grok = by_name["grok-build"]
        self.assertEqual(grok.boot, "run the named command")
        self.assertEqual(
            grok.files,
            ((".grok/config.toml", "Grok's project config"),))
        self.assertEqual(
            grok.allow, ("the same-system work the task names",))
        self.assertEqual(grok.ask, ("a design decision",))
        self.assertEqual(grok.addendum, "worktree rules stand in BOT.md")
        # A profile without facts carries none, unchanged.
        self.assertEqual(by_name["tablet-reviewer"].files, ())
        self.assertIsNone(by_name["tablet-reviewer"].boot)

    def test_fact_refusals(self):
        cases = [
            # files that are not a mapping
            (FACTS.replace("      files:\n"
                           "        .grok/config.toml: Grok's project config\n",
                           "      files: .grok/config.toml\n"),
             "mapping"),
            # a file path that escapes the tree
            (FACTS.replace(".grok/config.toml", "../outside.toml"),
             "tree-relative"),
            # an absolute file path
            (FACTS.replace(".grok/config.toml", "/abs/config.toml"),
             "tree-relative"),
            # a file with nothing saying what it is
            (FACTS.replace(": Grok's project config", ":"), "what it is"),
            # allow that is not a list
            (FACTS.replace("      allow:\n"
                           "        - the same-system work the task names\n",
                           "      allow: everything\n"),
             "list of plain-words lines"),
            # boot that is not a line of text
            (FACTS.replace("boot: run the named command",
                           "boot:\n        named: command"), "one line"),
        ]
        for text, named in cases:
            with self.subTest(named=named):
                with self.assertRaises(RouteError) as caught:
                    _declared(text)
                self.assertIn(named, str(caught.exception))


