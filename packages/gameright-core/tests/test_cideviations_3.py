from cideviationskit import *  # noqa: F401,F403
import unittest
from gameright.core.cideviations import (
    SWEEP_WORKFLOW_REL,
    DECLARATIONS_REL,
    WORKFLOW_REL,
    Deviation,
    deviated_render,
    judge_workflow,
    read_deviations,
)
from gameright.core.cisetup import build_ci, regenerate_workflows
from cideviationskit import DECLARATION, JOB_OWN, TREE_FILES, drop_job, make_tree


class RegenerateIntegrationTests(unittest.TestCase):
    """Issue #1412: the regeneration path — `setup verify`,
    the commit-time hook and the merge resolver all
    dispatch here — judges and writes as-deviated."""

    def generated_tree(self, extra: dict[str, str] | None = None):
        tmp, root = make_tree({**TREE_FILES, **(extra or {})})
        self.addCleanup(tmp.cleanup)
        found = build_ci(root)
        self.assertEqual(found.status, "PASS")
        return root

    def test_standing_deviated_file_regenerates_clean(self):
        root = self.generated_tree({DECLARATIONS_REL: DECLARATION})
        workflow = root / WORKFLOW_REL
        deviated = drop_job(workflow.read_text(), "roadmap")
        workflow.write_text(deviated, newline="\n")
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(
            found.fields.get("deviations"),
            f"{WORKFLOW_REL}:roadmap:removed",
        )
        self.assertEqual(workflow.read_text(), deviated)

    def test_regeneration_writes_the_deviated_render(self):
        # The declared-removed job stands in the file (a
        # hand restoration, or the declaration newly
        # recorded): the regeneration removes it under the
        # declaration instead of writing the undeviated
        # pair around it, and the drift read agrees after.
        root = self.generated_tree({DECLARATIONS_REL: DECLARATION})
        workflow = root / WORKFLOW_REL
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["changed"], 1)
        self.assertNotIn("roadmap:", workflow.read_text())
        checked = build_ci(root, check=True)
        self.assertEqual(checked.status, "PASS", checked.lines)

    def test_declared_addition_survives_regeneration(self):
        declaration = (
            "[[deviation]]\n"
            'job = "own-job"\n'
            'action = "added"\n'
            'reason = "a job of our own, wired beside the generated ones"\n'
        )
        root = self.generated_tree({DECLARATIONS_REL: declaration})
        workflow = root / WORKFLOW_REL
        workflow.write_text(workflow.read_text() + "\n" + JOB_OWN, newline="\n")
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["changed"], 0)
        self.assertIn("own-job:", workflow.read_text())
        again = regenerate_workflows(root)
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual(again.fields["changed"], 0)

    def test_stale_declaration_refuses_the_regeneration(self):
        root = self.generated_tree({DECLARATIONS_REL: DECLARATION})
        workflow = root / WORKFLOW_REL
        before = workflow.read_text()
        (root / "design/roadmap.yaml").unlink()
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(
            any("no longer stands" in line for line in found.lines)
        )
        self.assertEqual(workflow.read_text(), before)

    def test_broken_declaration_refuses_the_regeneration(self):
        root = self.generated_tree(
            {DECLARATIONS_REL: '[[deviation]]\njob = "roadmap"\n'}
        )
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviations-unreadable")

    def test_declaration_on_a_file_that_does_not_stand_refuses(self):
        declaration = (
            "[[deviation]]\n"
            'job = "sweep"\n'
            'action = "removed"\n'
            'reason = "we run our own sweep"\n'
            'file = ".github/workflows/gameright-pr-sweep.yml"\n'
        )
        root = self.generated_tree({DECLARATIONS_REL: declaration})
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(any("cannot stand" in line for line in found.lines))

    def test_undeviated_tree_regenerates_as_before(self):
        root = self.generated_tree()
        workflow = root / WORKFLOW_REL
        workflow.write_text("name: Stale\n", encoding="utf-8")
        found = regenerate_workflows(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["changed"], 1)
        self.assertNotIn("deviations", found.fields)


if __name__ == "__main__":
    unittest.main()
