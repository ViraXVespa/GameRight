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


class ReadDeclarationTests(unittest.TestCase):
    def read(self, text: str | None):
        files = {} if text is None else {DECLARATIONS_REL: text}
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        return read_deviations(root)

    def test_absent_file_declares_nothing(self):
        deviations, problems = self.read(None)
        self.assertEqual(deviations, [])
        self.assertEqual(problems, [])

    def test_well_formed_entries(self):
        deviations, problems = self.read(
            "[[deviation]]\n"
            'job = "alpha"\n'
            'action = "removed"\n'
            'reason = "runs in our own workflow"\n'
            "\n"
            "[[deviation]]\n"
            'job = "own-job"\n'
            'action = "added"\n'
            'reason = "a job of our own"\n'
            f'file = "{SWEEP_WORKFLOW_REL}"\n'
        )
        self.assertEqual(problems, [])
        self.assertEqual(
            deviations,
            [
                Deviation("alpha", "removed", "runs in our own workflow"),
                Deviation(
                    "own-job",
                    "added",
                    "a job of our own",
                    SWEEP_WORKFLOW_REL,
                ),
            ],
        )

    def test_unparseable_file_is_a_problem(self):
        deviations, problems = self.read("[[deviation]\njob = ")
        self.assertEqual(deviations, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("could not be read", problems[0])

    def test_missing_reason_is_not_a_declaration(self):
        deviations, problems = self.read(
            '[[deviation]]\njob = "alpha"\naction = "removed"\n'
        )
        self.assertEqual(deviations, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("records no reason", problems[0])

    def test_empty_reason_is_not_a_declaration(self):
        deviations, problems = self.read(
            '[[deviation]]\njob = "alpha"\naction = "removed"\nreason = "  "\n'
        )
        self.assertEqual(deviations, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("records no reason", problems[0])

    def test_unknown_action_is_a_problem(self):
        deviations, problems = self.read(
            '[[deviation]]\njob = "alpha"\naction = "ignored"\nreason = "x"\n'
        )
        self.assertEqual(deviations, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("'removed' and 'added'", problems[0])

    def test_unknown_file_is_a_problem(self):
        deviations, problems = self.read(
            '[[deviation]]\njob = "alpha"\naction = "removed"\n'
            'reason = "x"\nfile = ".github/workflows/other.yml"\n'
        )
        self.assertEqual(deviations, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("one of the generated workflows", problems[0])

    def test_unknown_key_is_a_problem(self):
        deviations, problems = self.read(
            '[[deviation]]\njob = "alpha"\naction = "removed"\n'
            'reason = "x"\nscope = "all"\n'
        )
        self.assertEqual(deviations, [])
        self.assertTrue(any("does not carry" in p for p in problems))

    def test_duplicate_entry_is_a_problem(self):
        deviations, problems = self.read(
            '[[deviation]]\njob = "alpha"\naction = "removed"\nreason = "x"\n'
            '[[deviation]]\njob = "alpha"\naction = "removed"\nreason = "y"\n'
        )
        self.assertEqual(deviations, [])
        self.assertTrue(any("a second time" in p for p in problems))

    def test_stray_top_level_key_is_a_problem(self):
        deviations, problems = self.read('blanket = true\n')
        self.assertEqual(deviations, [])
        self.assertTrue(any("top-level" in p for p in problems))


class CheckIntegrationTests(unittest.TestCase):
    def generated_tree(self, extra: dict[str, str] | None = None):
        tmp, root = make_tree({**TREE_FILES, **(extra or {})})
        self.addCleanup(tmp.cleanup)
        found = build_ci(root)
        self.assertEqual(found.status, "PASS")
        return root

    def test_declared_removal_reads_clean_with_declarations(self):
        root = self.generated_tree({DECLARATIONS_REL: DECLARATION})
        workflow = root / WORKFLOW_REL
        workflow.write_text(drop_job(workflow.read_text(), "roadmap"), newline="\n")
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            found.fields.get("deviations"),
            f"{WORKFLOW_REL}:roadmap:removed",
        )
        self.assertTrue(any("declared:" in line for line in found.lines))

    def test_the_same_removal_undeclared_reads_as_drift(self):
        root = self.generated_tree()
        workflow = root / WORKFLOW_REL
        workflow.write_text(drop_job(workflow.read_text(), "roadmap"), newline="\n")
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "workflow-stale")

    def test_declaration_standing_over_a_restored_job_is_stale(self):
        root = self.generated_tree({DECLARATIONS_REL: DECLARATION})
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(any("not in effect" in line for line in found.lines))

    def test_declaration_for_a_job_the_render_dropped_is_stale(self):
        root = self.generated_tree({DECLARATIONS_REL: DECLARATION})
        workflow = root / WORKFLOW_REL
        workflow.write_text(drop_job(workflow.read_text(), "roadmap"), newline="\n")
        (root / "design/roadmap.yaml").unlink()
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(
            any("no longer stands" in line for line in found.lines)
        )

    def test_broken_declaration_refuses_the_read(self):
        root = self.generated_tree(
            {DECLARATIONS_REL: '[[deviation]]\njob = "roadmap"\n'}
        )
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviations-unreadable")

    def test_declaration_on_a_file_that_does_not_stand_is_stale(self):
        declaration = (
            "[[deviation]]\n"
            'job = "sweep"\n'
            'action = "removed"\n'
            'reason = "we run our own sweep"\n'
            'file = ".github/workflows/gameright-pr-sweep.yml"\n'
        )
        root = self.generated_tree({DECLARATIONS_REL: declaration})
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(any("cannot stand" in line for line in found.lines))

    def test_declared_addition_reads_clean(self):
        declaration = (
            "[[deviation]]\n"
            'job = "own-job"\n'
            'action = "added"\n'
            'reason = "a job of our own, wired beside the generated ones"\n'
        )
        root = self.generated_tree({DECLARATIONS_REL: declaration})
        workflow = root / WORKFLOW_REL
        workflow.write_text(workflow.read_text() + "\n" + JOB_OWN, newline="\n")
        found = build_ci(root, check=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            found.fields.get("deviations"),
            f"{WORKFLOW_REL}:own-job:added",
        )
