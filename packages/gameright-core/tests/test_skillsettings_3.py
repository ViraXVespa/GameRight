from skillsettingskit import *  # noqa: F401,F403
import unittest
from gameright.core import scenarioprofile, skillsettings


class BudgetJudgmentTests(unittest.TestCase):
    """Issue #1441: a governed text is judged on its
    renders — the stored form may stand over the budgets
    when every form the render can serve stands inside
    them, and a render outside them refuses the load."""

    def _skill(self, text):
        from types import SimpleNamespace

        return SimpleNamespace(name="specimen", text=text)

    def test_a_stored_form_over_budget_with_fitting_renders_stands(self):
        passage = "x" * 1500
        text = "Spine.\n" + "".join(
            f"<!-- gameright-setting:changelog_mode:{mode}:start -->\n"
            f"{passage}\n"
            f"<!-- gameright-setting:changelog_mode:{mode}:end -->\n"
            for mode in ("pooled", "sequential", "labelled"))
        self.assertGreater(len(text.encode("utf-8")), 4000)
        skillsettings.check_store_texts(
            [self._skill(text)], {}, 4000, 30)

    def test_a_render_over_budget_refuses(self):
        text = (
            "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
            + "x" * 4500 + "\n"
            "<!-- gameright-setting:changelog_mode:pooled:end -->\n")
        with self.assertRaises(skillsettings.SettingError) as caught:
            skillsettings.check_store_texts(
                [self._skill(text)], {}, 4000, 30)
        self.assertIn("rendered under", str(caught.exception))
        self.assertIn("over the 4000-byte", str(caught.exception))
