from cisetupkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import __version__, cli
from gameright.core import cisetup
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
    renderable_surfaces,
)
from cisetupkit import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree
from test_cisetup_9 import WorkflowsSurface_part2  # noqa: F401


class WorkflowsSurfaceTests(unittest.TestCase, WorkflowsSurface_part2):
    def test_the_checks_workflow_file_alone_detects_the_surface(self):
        # Issue #738, re-keyed by issue #1308: the workflows
        # surface stands on the generated checks workflow's
        # presence alone — the tree's standing CI setup is
        # the detection, the reading the drift check gives
        # the file. (The surface was earned by the
        # auto-render workflow's presence while that
        # workflow stood; its authoring role is retired.)
        files = {WORKFLOW_REL: "# the generated checks\n"}
        with make_tree(files) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertIn("workflows", surfaces)

    def test_no_workflow_file_no_workflows_surface(self):
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertNotIn("workflows", surfaces)

    def test_workflows_is_renderable_but_earns_no_job(self):
        self.assertIn("workflows", renderable_surfaces(["workflows", "deps"]))
        with_workflows = render_workflow(ALL_SURFACES + ["workflows"], "9.9.9")
        self.assertEqual(
            job_names(with_workflows),
            job_names(render_workflow(ALL_SURFACES, "9.9.9")),
        )

    def test_the_scoping_comment_renders_where_the_job_would_stand(self):
        text = render_workflow(ALL_SURFACES + ["workflows"], "9.9.9")
        self.assertIn("No workflows job of its own (issue #738)", text)
        self.assertLess(text.index("prove:"), text.index("No workflows job"))
        self.assertTrue(
            text.rstrip().endswith("the drift read for the checks workflow itself.")
        )

    def test_the_generation_is_self_consistent_from_birth(self):
        # A `setup ci` generation writes the checks workflow
        # carrying the workflows surface its own presence
        # states, so the drift check passes on it from its
        # first commit — the generator's own output owes no
        # settle commit.
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertIn("workflows", found.fields["surfaces"].split(","))
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "PASS", checked.lines)

    def test_regeneration_settles_a_stale_workflow(self):
        # The regeneration: a check-set change's PR carries
        # the generator's inputs; the workflow left behind
        # is regenerated from the tree's surfaces and
        # verified clean, and a second regeneration changes
        # nothing — the property the landed-tree check
        # reads. The tree carries a renderable surface (the
        # roadmap), so the regenerated workflow carries the
        # generated-surfaces job (verify=True).
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            checks = Path(root) / WORKFLOW_REL
            checks.write_text("name: Stale\n", encoding="utf-8")
            found = regenerate_workflows(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["changed"], 1)
            self.assertEqual(
                checks.read_text(encoding="utf-8"),
                render_workflow(
                    detect_surfaces(Path(root))[0], __version__, verify=True
                ),
            )
            again = regenerate_workflows(Path(root))
            self.assertEqual(again.status, "PASS", again.lines)
            self.assertEqual(again.fields["changed"], 0)

    def test_floor_check_surface_detected_from_a_declared_floor(self):
        # Issue #843: a pyproject whose requires-python
        # names a >= floor earns the surface; a tree
        # declaring no floor does not.
        files = dict(FULL_TREE_FILES)
        files["pyproject.toml"] = (
            '[project]\nname = "x"\nrequires-python = ">=3.11"\n'
        )
        with make_tree(files) as root:
            surfaces, problems = detect_surfaces(Path(root))
            self.assertEqual(problems, [])
            self.assertIn("floor-check", surfaces)
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, _ = detect_surfaces(Path(root))
            self.assertNotIn("floor-check", surfaces)

    def test_floor_check_surface_detected_from_a_project_godot(self):
        files = dict(FULL_TREE_FILES)
        files["project.godot"] = 'config/features=PackedStringArray("4.2")\n'
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
            self.assertIn("floor-check", surfaces)

    def test_floor_check_job_is_wired(self):
        files = dict(FULL_TREE_FILES)
        files["pyproject.toml"] = (
            '[project]\nname = "x"\nrequires-python = ">=3.11"\n'
        )
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
            text = render_workflow(surfaces, __version__)
            self.assertIn("floor-check", job_names(text))
            self.assertIn("gameright prove floor-check", text)

    def test_pr_sweep_surface_detected_from_its_settings_file(self):
        # Issue #838: the sweep's settings file is the
        # tree's opt-in — its presence earns the surface,
        # and nothing else does.
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            surfaces, problems = detect_surfaces(Path(root))
            self.assertEqual(problems, [])
            self.assertIn("pr-sweep", surfaces)
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, _ = detect_surfaces(Path(root))
            self.assertNotIn("pr-sweep", surfaces)

    def test_pr_sweep_earns_no_job_in_the_checks_workflow(self):
        # The sweep is a scheduled actor, not a check: the
        # checks workflow carries the named comment where
        # its job would have stood, and no sweep job.
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
            text = render_workflow(surfaces, __version__)
            self.assertIn("No pr-sweep job, deliberately", text)
            self.assertNotIn("pr-sweep:", job_names(text))

    def test_pr_sweep_workflow_is_generated_and_drift_read(self):
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            sweep_file = Path(root) / cisetup.SWEEP_WORKFLOW_REL
            self.assertTrue(sweep_file.is_file())
            text = sweep_file.read_text(encoding="utf-8")
            self.assertEqual(
                text, cisetup.render_sweep_workflow(__version__)
            )
            self.assertIn('cron: "15 * * * *"', text)
            self.assertIn("gameright status pr-sweep", text)
            checked = build_ci(Path(root), check=True)
            self.assertEqual(checked.status, "PASS", checked.lines)
            sweep_file.write_text("name: Stale\n", encoding="utf-8")
            drifted = build_ci(Path(root), check=True)
            self.assertEqual(drifted.status, "FAIL")
            self.assertEqual(drifted.fields["error"], "sweep-stale")

    def test_pr_sweep_workflow_regenerates_at_landing(self):
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            build_ci(Path(root))
            sweep_file = Path(root) / cisetup.SWEEP_WORKFLOW_REL
            sweep_file.write_text("name: Stale\n", encoding="utf-8")
            found = regenerate_workflows(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(
                sweep_file.read_text(encoding="utf-8"),
                cisetup.render_sweep_workflow(__version__),
            )
