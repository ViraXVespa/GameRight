from __future__ import annotations
from cibaselinekit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core.cisetup import (
    build_ci,
    detect_surfaces,
    read_baseline_bases,
    read_change_bases,
    read_gate_offs,
    renderable_surfaces,
)
from gameright.core.ciworkflow import render_workflow
from test_cisetup import FULL_TREE_FILES, make_tree
from cibaselinekit import job_block


class GateOffRenderTests(unittest.TestCase):
    """Issue #1751: the gate declaration reaches the
    generated workflow — a stood-down check's plain job
    carries its step as continue-on-error under a comment
    naming the declaration, the prove job carries the
    naming comment, and no wiring stands where no
    declaration stands."""

    OFFS = frozenset({"file-cap", "script-cap", "docs-size"})

    def test_plain_jobs_carry_continue_on_error_under_the_comment(self):
        text = render_workflow(
            ["file-cap", "script-cap", "prove"], "9.9.9", gate_offs=self.OFFS
        )
        for job, check in (("file-cap", "file-cap"), ("script-cap", "script-cap")):
            block = job_block(text, job)
            self.assertIn("continue-on-error: true", block)
            self.assertIn(f"gameright prove {check} --root .", block)
        self.assertIn("The file-cap gate stands down by configuration", text)
        self.assertIn("The script-cap gate stands down by configuration", text)

    def test_prove_job_carries_the_naming_comment(self):
        text = render_workflow(["prove"], "9.9.9", gate_offs=self.OFFS)
        self.assertIn("Gates stood down by configuration (issue #1751)", text)
        self.assertIn("surface_config declaration", text)
        self.assertIn("design/routes.yaml", text)
        self.assertIn("# in design/routes.yaml for docs-size, file-cap, script-cap", text)
        # The umbrella reads the declaration itself: no
        # flag rides its command.
        self.assertIn(
            'gameright prove prove --root . --range "$BASE_REF...HEAD"',
            job_block(text, "prove"),
        )
        self.assertNotIn("--gate", text)

    def test_no_declaration_no_wiring(self):
        text = render_workflow(["file-cap", "script-cap", "prove"], "9.9.9")
        for job in ("file-cap", "script-cap"):
            self.assertNotIn("continue-on-error", job_block(text, job))
        self.assertNotIn("gate stands down", text)
        self.assertNotIn("Gates stood down", text)

    def test_only_the_declared_check_is_wired(self):
        text = render_workflow(
            ["file-cap", "script-cap"], "9.9.9", gate_offs=frozenset({"file-cap"})
        )
        self.assertIn("continue-on-error: true", job_block(text, "file-cap"))
        self.assertNotIn("continue-on-error", job_block(text, "script-cap"))


class GateOffReadTests(unittest.TestCase):
    RULES = (
        "checks:\n"
        "  file-cap:\n"
        "    gate: off\n"
        "  docs-size:\n"
        "    gate: off\n"
        "  script-cap:\n"
        "    gate: on\n"
    )

    def test_reads_declared_offs(self):
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": self.RULES}
        with make_tree(files) as root:
            offs, problems = read_gate_offs(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(offs, frozenset({"file-cap", "docs-size"}))

    def test_misplaced_declaration_is_a_problem(self):
        rules = "checks:\n  contracts:\n    gate: off\n"
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": rules}
        with make_tree(files) as root:
            offs, problems = read_gate_offs(Path(root))
            found = build_ci(Path(root))
        self.assertEqual(offs, frozenset())
        self.assertTrue(problems)
        self.assertEqual(found.status, "FAIL")

    def test_bad_value_is_a_problem(self):
        rules = "checks:\n  file-cap:\n    gate: maybe\n"
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": rules}
        with make_tree(files) as root:
            offs, problems = read_gate_offs(Path(root))
        self.assertEqual(offs, frozenset())
        self.assertTrue(problems)

    def test_setup_ci_wires_the_declaration_end_to_end(self):
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": self.RULES}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            workflow = (Path(root) / ".github/workflows/gameright.yml").read_text()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("continue-on-error: true", workflow)
        self.assertEqual(found.fields["gate_off"], "docs-size,file-cap")

    SURFACE_ROUTES = (
        "code_roots: [scripts]\n"
        "doors:\n"
        "  overview:\n"
        "    file: design/overview.md\n"
        "    jobs: {}\n"
        "surface_config:\n"
        "  local:\n    size_enforcement: false\n"
        "  cloud:\n    size_enforcement: true\n"
    )

    def test_surface_config_governs_the_generation(self):
        # Issue #1942's precedence, the run time's own: a
        # tree declaring surface_config stands no tree-wide
        # offs for the generation — the surface declaration
        # governs, and each check's own verdict carries the
        # surface form at run time. The ruleset's gate keys
        # stand as the fallback they are and wire nothing.
        files = {
            **FULL_TREE_FILES,
            "design/prove_rules.yaml": self.RULES,
            "design/routes.yaml": self.SURFACE_ROUTES,
        }
        with make_tree(files) as root:
            offs, problems = read_gate_offs(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(offs, frozenset())

    def test_setup_ci_wires_no_stand_down_under_surface_config(self):
        files = {
            **FULL_TREE_FILES,
            "design/prove_rules.yaml": self.RULES,
            "design/routes.yaml": self.SURFACE_ROUTES,
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            workflow = (Path(root) / ".github/workflows/gameright.yml").read_text()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["gate_off"], "")
        self.assertNotIn("gate stands down", workflow)
        self.assertNotIn("Gates stood down", workflow)
        self.assertNotIn(
            "continue-on-error", job_block(workflow, "file-cap")
        )


class BaselinesSurfaceTests(unittest.TestCase):
    """Issue #873: the baselines surface — detected where a
    prove size baseline stands, given no job (the no-job
    comment stands where it would have), renderable by the
    auto-render's landing derivation."""

    def test_detection_on_any_standing_baseline(self):
        for rel in (
            "design/file-cap-baseline.json",
            "design/docs-baseline.json",
            "design/script-cap-baseline.json",
        ):
            with self.subTest(rel=rel):
                with make_tree({rel: "[]\n"}) as root:
                    surfaces, problems = detect_surfaces(Path(root))
                self.assertEqual(problems, [])
                self.assertIn("baselines", surfaces)

    def test_no_job_comment_stands_in_the_workflow(self):
        text = render_workflow(["baselines", "prove"], "9.9.9")
        self.assertIn("# No baselines job of its own (issue #873)", text)
        self.assertNotIn("  baselines:", text)

    def test_the_surface_is_renderable(self):
        self.assertEqual(renderable_surfaces(["baselines"]), ["baselines"])

    def test_the_verify_job_stands_for_a_renderable_tree(self):
        # Issue #1307: a tree carrying the baselines surface
        # (renderable) earns the generated-surfaces job in
        # its checks workflow — the verify-only read that
        # judges the baselines' committed copies.
        text = render_workflow(["baselines", "prove"], "9.9.9", verify=True)
        self.assertIn("  generated:", text)
        self.assertIn("gameright setup verify --root .", text)

    def test_a_baselines_only_tree_reports_the_note(self):
        with make_tree({"design/file-cap-baseline.json": "[]\n"}) as root:
            found = build_ci(Path(root))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("baselines: the tree carries" in line for line in found.lines),
            found.lines,
        )

    def test_the_full_tree_report_names_the_surface(self):
        files = {**FULL_TREE_FILES, "design/file-cap-baseline.json": "[]\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            workflow = (Path(root) / ".github/workflows/gameright.yml").read_text()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("baselines", found.fields["surfaces"])
        self.assertIn("# No baselines job of its own (issue #873)", workflow)
        self.assertTrue(
            any("baselines: the tree carries" in line for line in found.lines),
            found.lines,
        )


if __name__ == "__main__":
    unittest.main()
