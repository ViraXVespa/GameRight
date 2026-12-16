"""``gameright setup ci`` tests: the home form (issue #902).

The harness's own tree's generation, on the Author's ruling:
its jobs install gameright from the checkout itself — the
judge and the judged are the same product, so the judge's
source is the checkout — the version report names the
checkout's version and head, and no job carries a carry
probe or a published-build fallback: the checkout carries
every command the tree defines, so there is no published
judge to stand down from or fall back from. The detection
witnesses live in test_ciform; the adopter form's probe
witnesses live in test_cisetup_carry.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.ciform import HomeForm
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    render_autorender_workflow,
    render_sweep_workflow,
    render_workflow,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, make_tree
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind

HOME = HomeForm()
SURFACES = [*ALL_SURFACES, "affected-tests"]

INSTALL_NAME = "- name: Install gameright (this checkout)"


def home_step_kind(step: str) -> str:
    """The classification pin's kinds, with the home form's
    install step read as the setup step it is."""
    if INSTALL_NAME in step:
        return "install"
    return step_kind(step)


class HomeRenderTests(unittest.TestCase):
    def text(self) -> str:
        return render_workflow(SURFACES, "9.9.9", HOME)

    def test_the_header_denominates_the_form(self):
        text = self.text()
        self.assertIn("This tree is the harness's own", text)
        self.assertIn("No job installs a published copy", text)

    def test_every_job_installs_the_checkout(self):
        text = self.text()
        self.assertNotIn("Install gameright (latest)", text)
        self.assertNotIn("python3 -m pip install gameright", text)
        for job, steps in job_steps(text).items():
            with self.subTest(job=job):
                installs = [s for s in steps if INSTALL_NAME in s]
                self.assertEqual(len(installs), 1)
                self.assertIn('src="$RUNNER_TEMP/gameright-checkout"', installs[0])
                self.assertIn("cp -r packages", installs[0])
                self.assertIn(
                    "python3 -m pip install ./packages/gameright-*/ .",
                    installs[0],
                )

    def test_the_version_report_names_the_checkout_and_its_head(self):
        text = self.text()
        self.assertNotIn("latest published release", text)
        for job, steps in job_steps(text).items():
            with self.subTest(job=job):
                reports = [s for s in steps if "pip show gameright" in s]
                self.assertEqual(len(reports), 1)
                self.assertIn('head="$(git rev-parse HEAD)"', reports[0])
                self.assertIn("built from this checkout at $head", reports[0])

    def test_no_probes_no_fallback_no_published_judging(self):
        text = self.text()
        self.assertNotIn("_carry", text)
        self.assertNotIn("outputs.carried", text)
        self.assertNotIn("prove-tree-venv", text)
        self.assertNotIn("published_prove", text)
        self.assertNotIn("continue-on-error", text)

    def test_the_prove_step_stands_on_its_own_verdict(self):
        block = job_steps(self.text())["prove"]
        check = [s for s in block if "gameright prove prove" in s]
        self.assertEqual(len(check), 1)
        self.assertNotIn("if:", check[0])

    def test_affected_tests_runs_unconditional(self):
        block = job_steps(self.text())["affected-tests"]
        fetch = [s for s in block if "Fetch the base ref" in s]
        run = [s for s in block if "Run the affected tests" in s]
        self.assertEqual(len(fetch), 1)
        self.assertEqual(len(run), 1)
        self.assertNotIn("if:", fetch[0])
        self.assertNotIn("if:", run[0])

    def test_step_order_and_classification(self):
        # The setup prefix every home job carries, in order,
        # and the classification pin's discipline over the
        # work steps that follow it (issue #259).
        for job, steps in job_steps(self.text()).items():
            with self.subTest(job=job):
                kinds = [home_step_kind(step) for step in steps]
                self.assertEqual(
                    kinds[:4],
                    ["checkout", "setup-python", "cache", "install"],
                )
                work = [
                    step
                    for step, kind in zip(steps, kinds)
                    if kind == "work"
                ]
                self.assertTrue(work)
                classes = []
                for step in work:
                    matches = [
                        seconds
                        for needle, seconds in WORK_STEP_CLASSES.items()
                        if needle in step
                    ]
                    self.assertEqual(len(matches), 1, step)
                    classes.append(matches[0])
                self.assertEqual(classes, sorted(classes))


class HomeBuildTests(unittest.TestCase):
    def test_build_ci_writes_the_home_workflow(self):
        files = {
            **FULL_TREE_FILES,
            "packages/gameright-core/pyproject.toml": (
                '[project]\nname = "gameright-core"\n'
            ),
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["form"], "home")
        self.assertTrue(any("home form" in line for line in found.lines))
        self.assertIn("Install gameright (this checkout)", text)
        self.assertNotIn("Install gameright (latest)", text)

    def test_the_autorender_and_sweep_install_from_the_checkout(self):
        for render in (render_autorender_workflow, render_sweep_workflow):
            with self.subTest(render=render.__name__):
                text = render("9.9.9", HOME)
                self.assertIn("Install gameright (this checkout)", text)
                self.assertNotIn("Install gameright (latest)", text)
                # The adopter form's renders are untouched.
                adopter = render("9.9.9")
                self.assertIn("Install gameright (latest)", adopter)


if __name__ == "__main__":
    unittest.main()
