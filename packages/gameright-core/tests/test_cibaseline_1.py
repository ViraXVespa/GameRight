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
from cibaselinekit import BASES, job_block


class BaselineBaseRenderTests(unittest.TestCase):
    def test_plain_jobs_carry_the_flag_and_full_history(self):
        text = render_workflow(
            ["file-cap", "script-cap", "prove"], "9.9.9", baseline_bases=BASES
        )
        for job, check in (("file-cap", "file-cap"), ("script-cap", "script-cap")):
            block = job_block(text, job)
            self.assertIn(f"gameright prove {check} --root . --baseline-base origin/main", block)
            self.assertIn("fetch-depth: 0", block)

    def test_prove_job_carries_the_common_ref(self):
        text = render_workflow(["prove"], "9.9.9", baseline_bases=BASES)
        self.assertIn("--baseline-base origin/main", job_block(text, "prove"))

    def test_prove_job_carries_no_flag_when_refs_differ(self):
        bases = {"file-cap": "origin/main", "docs-size": "origin/release"}
        text = render_workflow(["prove", "file-cap"], "9.9.9", baseline_bases=bases)
        self.assertNotIn("--baseline-base", job_block(text, "prove"))
        self.assertIn("--baseline-base origin/main", job_block(text, "file-cap"))

    def test_no_declaration_no_flag_no_full_history(self):
        text = render_workflow(["file-cap", "script-cap", "prove"], "9.9.9")
        self.assertNotIn("--baseline-base", text)
        self.assertNotIn("fetch-depth: 0", job_block(text, "file-cap"))


class BaselineBaseReadTests(unittest.TestCase):
    RULES = (
        "checks:\n"
        "  file-cap:\n"
        '    baseline-base: "origin/main"\n'
        "  docs-size:\n"
        '    baseline-base: "origin/main"\n'
    )

    def test_reads_declared_bases(self):
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": self.RULES}
        with make_tree(files) as root:
            bases, problems = read_baseline_bases(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(bases, {"file-cap": "origin/main", "docs-size": "origin/main"})

    def test_misplaced_declaration_is_a_problem(self):
        rules = "checks:\n  contracts:\n    baseline-base: \"origin/main\"\n"
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": rules}
        with make_tree(files) as root:
            bases, problems = read_baseline_bases(Path(root))
            found = build_ci(Path(root))
        self.assertEqual(bases, {})
        self.assertTrue(problems)
        self.assertEqual(found.status, "FAIL")

    def test_setup_ci_emits_the_flag_end_to_end(self):
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": self.RULES}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            workflow = (Path(root) / ".github/workflows/gameright.yml").read_text()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("gameright prove file-cap --root . --baseline-base origin/main", workflow)
        self.assertIn("baseline_bases", found.fields)


class ChangeBaseRenderTests(unittest.TestCase):
    """Issue #873: the change-base declaration reaches the
    generated workflow on baseline-base's rails — the plain
    jobs carry their check's ref and the full history it
    needs to resolve, the prove job carries the one common
    ref where the declarations agree."""

    def test_plain_jobs_carry_the_flag_and_full_history(self):
        text = render_workflow(
            ["file-cap", "script-cap", "prove"], "9.9.9", change_bases=BASES
        )
        for job, check in (("file-cap", "file-cap"), ("script-cap", "script-cap")):
            block = job_block(text, job)
            self.assertIn(f"gameright prove {check} --root . --change-base origin/main", block)
            self.assertIn("fetch-depth: 0", block)

    def test_prove_job_carries_the_common_ref(self):
        text = render_workflow(["prove"], "9.9.9", change_bases=BASES)
        self.assertIn("--change-base origin/main", job_block(text, "prove"))

    def test_prove_fetch_carries_the_change_base_branch(self):
        # Issue #977: the prove job's command names
        # --change-base origin/main, so its fetch makes
        # origin/main present beside the base branch, under
        # its own deepen loop — on a stacked PR the base
        # fetch alone never fetches it, and the job failed
        # on the missing ref instead of judging the change.
        # The extra fetch stands down when the PR's base is
        # that branch: the guard names the base it compares.
        text = render_workflow(["prove"], "9.9.9", change_bases=BASES)
        block = job_block(text, "prove")
        self.assertIn('if [ "$base" != "origin/main" ]; then', block)
        self.assertIn(
            'cspec="+refs/heads/main:refs/remotes/origin/main"', block
        )
        self.assertIn(
            'git fetch --no-tags --depth=32 origin "$cspec"', block
        )
        self.assertIn('git merge-base "origin/main" HEAD', block)
        self.assertIn('echo "merge-base origin/main...HEAD = $prev"', block)

    def test_fetch_deepen_loop_is_bounded_with_an_unshallow_terminal(self):
        # Issue #2017: the merge-base deepen loop's doubling
        # is bounded — past the standing cap the loop
        # unshallows both sides and the loop's own exits
        # decide on the full history. Unbounded, the
        # doubling reaches 2^31 on a stacked branch whose
        # deepens never move the shallow boundary, and git
        # dies on the value itself ("fatal: negative depth
        # in --deepen is not supported"). The rendered form
        # carries the cap and both unshallow lines, with the
        # deepen lines standing inside the bound's else.
        text = render_workflow(["prove"], "9.9.9", change_bases=BASES)
        block = job_block(text, "prove")
        self.assertIn('if [ "$depth" -gt 4096 ]; then', block)
        self.assertIn(
            'git fetch --no-tags --unshallow origin "$spec"', block
        )
        self.assertIn(
            'git fetch --no-tags --unshallow origin '
            '"+$HEAD_REF:refs/remotes/origin/pr-head"',
            block,
        )
        cap = block.index('if [ "$depth" -gt 4096 ]; then')
        deepen = block.index("git fetch --no-tags --deepen=$depth")
        self.assertLess(cap, deepen)

    def test_prove_fetch_carries_the_baseline_base_branch(self):
        # Issue #977, the same read for the baseline base:
        # a ref the prove command names is a ref its fetch
        # carries, whichever flag names it.
        text = render_workflow(["prove"], "9.9.9", baseline_bases=BASES)
        block = job_block(text, "prove")
        self.assertIn(
            'cspec="+refs/heads/main:refs/remotes/origin/main"', block
        )

    def test_no_declaration_no_extra_fetch(self):
        # With no ref named, the prove fetch stands exactly
        # as it stood: the base branch alone, no cspec.
        text = render_workflow(["prove"], "9.9.9")
        self.assertNotIn("cspec", job_block(text, "prove"))

    def test_prove_job_carries_no_flag_when_refs_differ(self):
        bases = {"file-cap": "origin/main", "docs-size": "origin/release"}
        text = render_workflow(["prove", "file-cap"], "9.9.9", change_bases=bases)
        self.assertNotIn("--change-base", job_block(text, "prove"))
        self.assertIn("--change-base origin/main", job_block(text, "file-cap"))

    def test_no_declaration_no_flag(self):
        text = render_workflow(["file-cap", "script-cap", "prove"], "9.9.9")
        self.assertNotIn("--change-base", text)


class ChangeBaseReadTests(unittest.TestCase):
    RULES = (
        "checks:\n"
        "  file-cap:\n"
        '    change-base: "origin/main"\n'
        "  docs-size:\n"
        '    change-base: "origin/main"\n'
    )

    def test_reads_declared_bases(self):
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": self.RULES}
        with make_tree(files) as root:
            bases, problems = read_change_bases(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(bases, {"file-cap": "origin/main", "docs-size": "origin/main"})

    def test_misplaced_declaration_is_a_problem(self):
        rules = "checks:\n  contracts:\n    change-base: \"origin/main\"\n"
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": rules}
        with make_tree(files) as root:
            bases, problems = read_change_bases(Path(root))
            found = build_ci(Path(root))
        self.assertEqual(bases, {})
        self.assertTrue(problems)
        self.assertEqual(found.status, "FAIL")

    def test_setup_ci_emits_the_flag_end_to_end(self):
        files = {**FULL_TREE_FILES, "design/prove_rules.yaml": self.RULES}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            workflow = (Path(root) / ".github/workflows/gameright.yml").read_text()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("gameright prove file-cap --root . --change-base origin/main", workflow)
        self.assertIn("change_bases", found.fields)
