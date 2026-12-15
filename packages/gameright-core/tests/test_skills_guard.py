"""The refused-route guard (issue #672): the store law
that a bundled skill may name the legacy combined-status
read only on a line that refuses it, and that
verify-and-merge — the skill carrying the canonical
check-state read — must keep the read's name, the refusal,
and the refusal's symptom, so the guard cannot pass
vacuously over the skill it exists for. The law lives in
gameright.core.skillguard and is applied by load_store;
these pins exercise it directly over synthetic forms and
over the bundled store.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.skillguard import check_refused_routes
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


class RefusedRouteTests(unittest.TestCase):
    def test_the_bundled_store_holds_the_refused_route_law(self):
        skills, variants = load_store()
        self.assertIsNone(check_refused_routes(skills, variants))

    def test_verify_and_merge_is_v2_carrying_read_refusal_and_symptom(self):
        carrier = _carrier()
        self.assertEqual(carrier.version, 2)
        self.assertIn("get_check_runs", carrier.text)
        refusals = [
            line
            for line in carrier.text.splitlines()
            if "get_status" in line and "refused" in line
        ]
        self.assertTrue(refusals, "the refusal must stand in the text")
        self.assertTrue(
            any(
                "total_count 0" in line and "pending" in line
                for line in refusals
            ),
            "the refusal must state the symptom on its face",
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

    def test_verify_and_merge_without_the_symptom_is_refused(self):
        carrier = _carrier()
        gutted = _form(
            "verify-and-merge",
            carrier.text.replace("total_count 0", "nothing"),
        )
        with self.assertRaises(SkillError):
            check_refused_routes([gutted], {})


if __name__ == "__main__":
    unittest.main()
