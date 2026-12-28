from cisetupkit import *  # noqa: F401,F403
import unittest
from pathlib import Path

from ciformkit import FORM as COUPLED_FORM
from gameright.core.ciform import HomeForm
from gameright.core.cisetup import WORKFLOW_REL, build_ci, render_workflow
from cisetupkit import ALL_SURFACES


HOME_GROUP = (
    "  group: ${{ github.workflow }}-${{ github.event_name == "
    "'pull_request' && github.ref || github.run_id }}"
)


class HomeConcurrencyTests(unittest.TestCase):
    def test_the_home_form_carries_the_superseded_head_cancellation(self):
        # Issue #2425: the harness's own tree's workflow
        # cancels a superseded pull-request head's run, and
        # stands every other event in a group of one.
        text = render_workflow(ALL_SURFACES, "9.9.9", HomeForm())
        head = text.split("\njobs:\n", 1)[0]
        self.assertIn("\nconcurrency:\n", head)
        self.assertIn(HOME_GROUP, head)
        self.assertIn(
            "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}",
            head,
        )
        self.assertEqual(head.count("concurrency:"), 1)

    def test_the_published_form_carries_no_concurrency_block(self):
        text = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertNotIn("concurrency:", text)

    def test_the_coupled_form_keeps_its_gated_block_only(self):
        text = render_workflow(ALL_SURFACES, "9.9.9", COUPLED_FORM)
        self.assertNotIn(HOME_GROUP, text)

    def test_this_trees_workflow_stands_as_generated(self):
        # The drift read over the harness's own tree: the
        # committed workflow is what the generator emits,
        # as deviated by the tree's declared deviations.
        root = Path(__file__).resolve().parents[3]
        if not (root / "packages" / "gameright-core").is_dir():
            self.skipTest("not the harness's own checkout")
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "PASS", "\n".join(found.lines))
        self.assertTrue((root / WORKFLOW_REL).is_file())


if __name__ == "__main__":
    unittest.main()
