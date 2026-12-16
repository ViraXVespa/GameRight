"""Issue #828: the baseline-base declaration reaches the
generated workflow.

The declaration surface is the prove ruleset's per-check
`baseline-base` key (the prove package's ruleset reader
validates it; this suite pins the generator's half): the
file-cap and script-cap plain jobs carry their check's
declared ref as --baseline-base and check out the full
history so the ref resolves on every event, the prove job
carries the one common ref where the declarations agree,
and no flag stands where no declaration stands.
"""
from __future__ import annotations

import unittest
from pathlib import Path

from gameright.core.cisetup import build_ci, read_baseline_bases
from gameright.core.ciworkflow import render_workflow

from test_cisetup import FULL_TREE_FILES, make_tree

BASES = {"file-cap": "origin/main", "script-cap": "origin/main", "docs-size": "origin/main"}


def job_block(workflow: str, job: str) -> str:
    lines = workflow.splitlines()
    start = next(i for i, line in enumerate(lines) if line == f"  {job}:")
    block = []
    for line in lines[start + 1 :]:
        if line.startswith("  ") and not line.startswith("   ") and line.rstrip().endswith(":"):
            break
        block.append(line)
    return "\n".join(block)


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


if __name__ == "__main__":
    unittest.main()
