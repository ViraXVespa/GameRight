"""Route-dimension tests for gameright.core.skills (issue #557, slice S4).

The base store tests stand in the split test_skills_<n>.py files; the Routes:
header, the variant files, the resolution law and the
--route handler surface stand here, so neither file outgrows
the floor the store's own first skill polices. The fixtures
below mirror the base file's — the two files pin two halves
of one store and share no imports.
"""
import io
import unittest
from pathlib import Path
from types import SimpleNamespace

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import skills as skills_mod
from gameright.core.contract import Reporter
from gameright.core.generate import _command_schema
from gameright.core.registry import Context, load_registry
from gameright.core.skills import (
    ROUTES,
    Skill,
    SkillError,
    check_variants,
    load_skills,
    load_store,
    load_variants,
    parse_skill,
    resolve_form,
)

CORE_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = CORE_ROOT / "src" / "gameright" / "core" / "data" / "skills"

GOOD = """# A title
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.

Body line.
"""

ROUTED = """# A title
Skill: demo
Version: 2
Applies when: a demo is needed
Summary: Demonstrate the shape.
Routes: local, web

Body line.
"""

VARIANT = """# A title — the web form
Skill: demo
Version: 1
Applies when: a demo is needed
Summary: Demonstrate the shape, emitted.
Routes: web

Body line, emitted whole.
"""


def _ctx(name=None, route=None):
    registry = load_registry()
    command = registry.get("doc", "skills")
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(name=name, route=route), out, registry)
    return ctx, out


class RoutesParseTests(unittest.TestCase):
    def test_a_skill_without_a_routes_line_serves_all_three(self):
        skill = parse_skill(GOOD, "demo")
        self.assertEqual(skill.routes, ROUTES)
        self.assertIsNone(skill.form_route)

    def test_a_routes_line_parses_to_its_declaration(self):
        skill = parse_skill(ROUTED, "demo")
        self.assertEqual(skill.routes, ("local", "web"))

    def test_an_unknown_route_is_refused_in_plain_words(self):
        with self.assertRaises(SkillError) as caught:
            parse_skill(ROUTED.replace("local, web", "local, hologram"), "demo")
        self.assertIn("not a route", str(caught.exception))

    def test_a_brand_name_is_refused_as_a_route(self):
        with self.assertRaises(SkillError):
            parse_skill(ROUTED.replace("local, web", "grok"), "demo")

    def test_a_duplicated_route_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(ROUTED.replace("local, web", "web, web"), "demo")

    def test_an_empty_route_entry_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(ROUTED.replace("local, web", "local, "), "demo")


class VariantParseTests(unittest.TestCase):
    def test_a_variant_names_its_base_and_only_its_own_route(self):
        skill = parse_skill(VARIANT, "demo.web")
        self.assertEqual(skill.name, "demo")
        self.assertEqual(skill.form_route, "web")
        self.assertEqual(skill.routes, ("web",))

    def test_a_variant_naming_the_full_stem_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(VARIANT.replace("Skill: demo", "Skill: demo.web"),
                        "demo.web")

    def test_a_variant_without_a_routes_line_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(VARIANT.replace("Routes: web\n", ""), "demo.web")

    def test_a_variant_naming_another_route_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(VARIANT.replace("Routes: web", "Routes: cloud"),
                        "demo.web")

    def test_a_variant_naming_two_routes_is_refused(self):
        with self.assertRaises(SkillError):
            parse_skill(VARIANT.replace("Routes: web", "Routes: web, local"),
                        "demo.web")

    def test_a_dotted_stem_with_a_non_route_suffix_is_refused(self):
        with self.assertRaises(SkillError) as caught:
            parse_skill(GOOD, "demo.extra")
        self.assertIn("not a route", str(caught.exception))


class VariantLawTests(unittest.TestCase):
    def _skill(self, name, routes):
        return Skill(
            name=name, version=1, applies_when="x", summary="y",
            text="t", routes=routes,
        )

    def test_a_variant_for_an_unbundled_base_is_refused(self):
        variant = parse_skill(VARIANT, "demo.web")
        with self.assertRaises(SkillError):
            check_variants([], {("demo", "web"): variant})

    def test_a_variant_for_a_route_the_base_does_not_claim_is_refused(self):
        variant = parse_skill(VARIANT, "demo.web")
        base = self._skill("demo", ("local", "cloud"))
        with self.assertRaises(SkillError) as caught:
            check_variants([base], {("demo", "web"): variant})
        self.assertIn("does not claim", str(caught.exception))

    def test_a_variant_the_base_claims_stands(self):
        variant = parse_skill(VARIANT, "demo.web")
        base = self._skill("demo", ROUTES)
        check_variants([base], {("demo", "web"): variant})


class ResolutionTests(unittest.TestCase):
    def test_the_variant_is_served_on_its_route_the_base_elsewhere(self):
        skills, variants = load_store()
        web = resolve_form("oversized-files", "web", skills, variants)
        self.assertEqual(web.form_route, "web")
        local = resolve_form("oversized-files", "local", skills, variants)
        self.assertIsNone(local.form_route)
        bare = resolve_form("oversized-files", None, skills, variants)
        self.assertIsNone(bare.form_route)
        self.assertIsNone(resolve_form("nope", "web", skills, variants))


class HandlerRouteTests(unittest.TestCase):
    def test_the_list_annotates_the_routes_each_skill_serves(self):
        ctx, out = _ctx()
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("oversized-files (v5) — routes: local, cloud, web", body)
        self.assertIn("flow-understand (v5) — routes: local, cloud", body)

    def test_the_route_filter_shows_only_skills_serving_it(self):
        ctx, out = _ctx(route="web")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["route"], "web")
        body = "\n".join(out.buffered)
        self.assertIn("oversized-files", body)
        self.assertIn("(the web form is a variant file)", body)
        self.assertNotIn("flow-understand", body)
        shown = [
            s for s in load_skills() if "web" in s.routes
        ]
        self.assertEqual(fields["skills"], len(shown))

    def test_print_for_a_route_serves_its_variant_and_says_so(self):
        ctx, out = _ctx("oversized-files", route="web")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["form"], "variant")
        self.assertEqual(fields["route"], "web")
        variant = load_variants()[("oversized-files", "web")]
        self.assertEqual("\n".join(out.buffered),
                         "\n".join(variant.text.splitlines()))

    def test_print_for_a_route_without_a_variant_serves_the_base(self):
        ctx, out = _ctx("oversized-files", route="local")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["form"], "base")
        self.assertEqual(fields["version"], 5)

    def test_a_route_the_skill_does_not_serve_is_refused_in_plain_words(self):
        ctx, out = _ctx("flow-understand", route="web")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "route-not-served")
        self.assertIn("does not serve the web route", "\n".join(out.buffered))

    def test_an_unknown_route_is_refused_in_plain_words(self):
        ctx, out = _ctx(route="hologram")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-route")
        self.assertIn("is not a route", "\n".join(out.buffered))

    def test_the_mcp_schema_carries_route_as_an_optional_argument(self):
        registry = load_registry()
        schema = _command_schema(registry.get("doc", "skills"))
        self.assertIn("route", schema.get("properties", {}))
        self.assertNotIn("route", schema.get("required", []))


