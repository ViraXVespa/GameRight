"""The refused-route guard (issue #672; the carrier
half moved by issue #729): the store law that a bundled
skill may name the legacy combined-status read only on
a line that refuses it, and that the canonical read's
carrier — now the reduced verify-and-merge skill and
the ``status pr-verify`` command surface it invokes —
must keep the read's name, the command's name, the
refusal, and the refusal's symptom between them, so
the guard cannot pass vacuously over the surfaces it
exists for. The law lives in gameright.core.skillguard
and is applied by load_store; these pins exercise it
directly over synthetic forms, over synthetic command
surfaces, and over the bundled store.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.skillguard import check_command_surface, check_refused_routes
from gameright.core.skills import Skill, SkillError, load_skills, load_store


def _form(name, text, form_route=None):
    return Skill(
        name=name,
        version=1,
        applies_when="a test is running",
        summary="A synthetic form for the guard's pins.",
        text=text,
        form_route=form_route,
    )


def _carrier():
    return next(s for s in load_skills() if s.name == "verify-and-merge")


def _surface():
    from gameright.core import statusprverify

    return statusprverify.SURFACE_TEXT


class RefusedRouteTests(unittest.TestCase):
    def test_the_bundled_store_holds_the_refused_route_law(self):
        skills, variants = load_store()
        self.assertIsNone(check_refused_routes(skills, variants))

    def test_verify_and_merge_is_v5_carrying_the_command_and_the_read(self):
        carrier = _carrier()
        self.assertEqual(carrier.version, 6)
        self.assertIn("status pr-verify", carrier.text)
        self.assertIn("get_check_runs", carrier.text)

    def test_the_command_surface_carries_the_refusal_and_its_symptom(self):
        surface = _surface()
        self.assertIn("get_check_runs", surface)
        refusals = [
            line
            for line in surface.splitlines()
            if "get_status" in line and "refused" in line
        ]
        self.assertTrue(refusals, "the refusal must stand on the surface")
        self.assertTrue(
            any(
                "total_count 0" in line and "pending" in line
                for line in refusals
            ),
            "the refusal must state the symptom on its face",
        )
        self.assertIsNone(check_command_surface(surface))

    def test_a_command_surface_without_the_canonical_read_is_refused(self):
        gutted = _surface().replace("get_check_runs", "the runs read")
        with self.assertRaises(SkillError):
            check_command_surface(gutted)

    def test_a_command_surface_without_the_symptom_is_refused(self):
        gutted = _surface().replace("total_count 0", "nothing")
        with self.assertRaises(SkillError):
            check_command_surface(gutted)

    def test_the_store_judges_a_handed_command_surface(self):
        with self.assertRaises(SkillError):
            check_refused_routes(
                [_carrier()], {}, command_text="a surface with no read"
            )

    def test_a_skill_routing_check_state_through_the_legacy_read_is_refused(
        self,
    ):
        rogue = _form(
            "rogue",
            "# Rogue\n\nRead check state with `get_status` and merge "
            "on its answer.\n",
        )
        with self.assertRaises(SkillError):
            check_refused_routes([_carrier(), rogue], {})

    def test_a_skill_naming_the_method_without_refusal_is_refused(self):
        aside = _form(
            "aside",
            "# Aside\n\nThe connector also offers a `get_status` "
            "method.\n",
        )
        with self.assertRaises(SkillError):
            check_refused_routes([_carrier(), aside], {})

    def test_a_refusal_mention_in_another_skill_is_allowed(self):
        kin = _form(
            "kin",
            "# Kin\n\n`get_status` is a refused route for check "
            "state; read `get_check_runs` instead.\n",
        )
        self.assertIsNone(check_refused_routes([_carrier(), kin], {}))

    def test_a_variant_naming_the_method_without_refusal_is_refused(self):
        variant = _form(
            "kin",
            "# Kin — the web form\n\nRead `get_status` here.\n",
            form_route="web",
        )
        with self.assertRaises(SkillError) as caught:
            check_refused_routes([_carrier()], {("kin", "web"): variant})
        self.assertIn("kin.web", str(caught.exception))

    def test_the_store_without_verify_and_merge_is_refused(self):
        with self.assertRaises(SkillError):
            check_refused_routes([], {})

    def test_verify_and_merge_without_the_canonical_read_is_refused(self):
        carrier = _carrier()
        gutted = _form(
            "verify-and-merge",
            carrier.text.replace("get_check_runs", "the runs read"),
        )
        with self.assertRaises(SkillError):
            check_refused_routes([gutted], {})

    def test_verify_and_merge_without_the_command_is_refused(self):
        carrier = _carrier()
        gutted = _form(
            "verify-and-merge",
            carrier.text.replace("status pr-verify", "a verdict command"),
        )
        with self.assertRaises(SkillError):
            check_refused_routes([gutted], {})


if __name__ == "__main__":
    unittest.main()
