"""``gameright setup ci`` tests: the classify form (issue #1734).

The generator's adoption of the harness repo's own
hand-written classify job (issue #1399): where a tree's
affected-tests surface earns its job, a ``changes`` job
stands ahead of the jobs and classifies each pull
request's changed paths, and the suite-running job's
steps stand down inside it when the change stands
entirely in the no-tests class. The pins here: the job
stands exactly when the gated job stands; its one output
is the tests class; the gated job always runs (no
job-level condition — issue #1416) with its steps
conditioned and its closing step reporting the
stood-down sentence; no trigger ``paths:`` filter stands
anywhere; and the emitted classification script itself,
run against scratch git trees, classifies as the form
promises — a words-only change stands the selection
down, and every doubt (a non-pull-request event, an
underivable or empty change set, a change to the
gating's own inputs) stands the full run.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.ciform import HomeForm
from gameright.core.cisetup import render_workflow
from test_cisetup import ALL_SURFACES
from test_cisetup_steps import job_steps

SURFACES = [*ALL_SURFACES, "affected-tests"]
CLASSIFY_IF = "if: needs.changes.outputs.tests == 'true'"
CLASSIFY_DOWN_IF = "if: needs.changes.outputs.tests != 'true'"


def job_block(text: str, key: str) -> str:
    """One job's block from a rendered workflow."""
    steps = job_steps(text)
    assert key in steps
    return "\n".join(steps[key])


class ChangesJobRenderTests(unittest.TestCase):
    def test_the_changes_job_stands_with_the_gated_job(self):
        for form in (None, HomeForm()):
            with self.subTest(form=form):
                text = render_workflow(SURFACES, "9.9.9", form)
                self.assertIn("changes", job_steps(text))
                self.assertIn("affected-tests", job_steps(text))

    def test_no_changes_job_without_the_gated_job(self):
        text = render_workflow(ALL_SURFACES, "9.9.9", None)
        self.assertNotIn("changes", job_steps(text))
        self.assertNotIn("Classify the change set", text)

    def test_the_changes_job_carries_one_output(self):
        text = render_workflow(SURFACES, "9.9.9", None)
        self.assertIn("outputs:\n      tests: ${{ steps.classify.outputs.tests }}", text)
        self.assertNotIn("outputs:\n      docs:", text)

    def test_no_trigger_paths_filter_stands_anywhere(self):
        # No workflow line declares a paths filter (the
        # header's prose names the refused form; the pin
        # judges declaration lines, not mentions).
        for form in (None, HomeForm()):
            with self.subTest(form=form):
                text = render_workflow(SURFACES, "9.9.9", form)
                for line in text.splitlines():
                    self.assertFalse(
                        line.strip().startswith("paths:"), line
                    )

    def test_the_header_states_the_form(self):
        text = render_workflow(SURFACES, "9.9.9", None)
        self.assertIn("This workflow carries the classify form (issue #1734)", text)
        self.assertIn("issue #1416", text)


class GatedJobTests(unittest.TestCase):
    def assert_gated(self, text: str) -> None:
        block = job_block(text, "affected-tests")
        lines = text.splitlines()
        job_head = next(
            i for i, line in enumerate(lines) if line == "  affected-tests:"
        )
        # The job needs the classification, and no job-level
        # condition names it: within the events the job
        # serves it always runs, its steps standing down
        # inside it (issue #1416). The one job-level
        # condition the head may carry is the surface's
        # standing event gate (pull request or dispatch —
        # the gate the surface has always carried), which
        # is an event scope, not a classification skip.
        head = lines[job_head : job_head + 5]
        self.assertTrue(any("needs: changes" in line for line in head), head)
        for line in head:
            if line.strip().startswith("if:"):
                self.assertIn("github.event_name", line)
                self.assertNotIn("needs.changes", line)
        steps = job_steps(text)["affected-tests"]
        down = [s for s in steps if "Report the stood-down selection" in s]
        self.assertEqual(len(down), 1)
        self.assertIn(CLASSIFY_DOWN_IF, down[0])
        self.assertIn("stands down on the classification", down[0])
        for step in steps:
            if "Report the stood-down selection" in step:
                continue
            self.assertIn(CLASSIFY_IF, step, step.splitlines()[0])

    def test_the_published_form_is_gated(self):
        self.assert_gated(render_workflow(SURFACES, "9.9.9", None))

    def test_the_home_form_is_gated(self):
        self.assert_gated(render_workflow(SURFACES, "9.9.9", HomeForm()))


def extract_classify_script(text: str) -> str:
    """The classification script out of a rendered workflow:
    the heredoc body of the changes job's classify step."""
    lines = text.splitlines()
    start = next(
        i for i, line in enumerate(lines) if line.strip() == "python3 - <<'PYEOF'"
    )
    body: list[str] = []
    for line in lines[start + 1 :]:
        if line.strip() == "PYEOF":
            break
        body.append(line[10:] if line.startswith(" " * 10) else line)
    return "\n".join(body) + "\n"


class ClassifyScriptTests(unittest.TestCase):
    """The emitted script, run: the form's fail-safe paths
    are behaviour, and behaviour is pinned by running it.

    One scratch repo serves the whole class (built once in
    setUpClass): the scenarios differ by branch, not by
    repo, and a repo build per test is spawns the suite
    pays for without judging more."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        base = Path(cls.tmp.name)
        cls.script = base / "classify.py"
        cls.script.write_text(
            extract_classify_script(render_workflow(SURFACES, "9.9.9", None)),
            encoding="utf-8",
        )
        cls.repo = base / "repo"
        cls.repo.mkdir()
        cls.output = base / "output.txt"
        cls.summary = base / "summary.md"
        cls.git("init", "-q", "-b", "main", ".")
        cls.git("config", "user.email", "test@example.invalid")
        cls.git("config", "user.name", "Classify Test")
        (cls.repo / "src").mkdir()
        (cls.repo / "src" / "code.py").write_text("x = 1\n", encoding="utf-8")
        (cls.repo / "docs").mkdir()
        (cls.repo / "docs" / "page.md").write_text("# Page\n", encoding="utf-8")
        cls.git("add", "-A")
        cls.git("commit", "-qm", "base")
        cls.git("update-ref", "refs/remotes/origin/main", "HEAD")

    @classmethod
    def git(cls, *args: str) -> None:
        subprocess.run(
            ["git", *args], cwd=cls.repo, check=True, capture_output=True
        )

    def classify(self, event: str, base_ref: str) -> str:
        self.output.unlink(missing_ok=True)
        env = {
            **os.environ,
            "GITHUB_OUTPUT": str(self.output),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "EVENT_NAME": event,
            "BASE_REF": base_ref,
        }
        subprocess.run(
            [sys.executable, str(self.script)],
            cwd=self.repo,
            env=env,
            check=True,
            capture_output=True,
        )
        return self.output.read_text(encoding="utf-8").strip()

    def branch_with_change(self, name: str, rel: str, extra: str) -> None:
        # From main, named: the class shares one repo, and
        # a test leaves HEAD standing on its own branch, so
        # a branch taken from HEAD would inherit the last
        # scenario's change beside its own.
        self.git("checkout", "-qb", name, "main")
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(path.read_text(encoding="utf-8") + extra if path.exists() else extra, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", name)
        self.git("checkout", "-q", "main")

    def test_a_words_only_change_stands_the_selection_down(self):
        self.branch_with_change("pr-docs", "docs/page.md", "More words.\n")
        self.git("checkout", "-q", "pr-docs")
        self.assertEqual(self.classify("pull_request", "main"), "tests=false")

    def test_a_records_only_change_stands_the_selection_down(self):
        # Issue #1952: baseline records, the materialized
        # baselines and the generated surfaces stand in the
        # no-tests class the header names — a re-derivation
        # is judged by the generated check and the baselines'
        # own judges, never by the suites.
        self.branch_with_change(
            "pr-records",
            "design/baseline-records/file-cap-baseline/core--a--b.json",
            "{}\n",
        )
        self.branch_with_change(
            "pr-baseline", "design/file-cap-baseline.json", "{}\n"
        )
        self.branch_with_change("pr-generated", "generated/catalog.md", "x\n")
        for branch in ("pr-records", "pr-baseline", "pr-generated"):
            with self.subTest(branch=branch):
                self.git("checkout", "-q", branch)
                self.assertEqual(
                    self.classify("pull_request", "main"), "tests=false"
                )

    def test_a_code_change_stands_the_full_run(self):
        self.branch_with_change("pr-code", "src/code.py", "y = 2\n")
        self.git("checkout", "-q", "pr-code")
        self.assertEqual(self.classify("pull_request", "main"), "tests=true")

    def test_a_workflow_change_stands_the_full_run(self):
        self.branch_with_change("pr-ci", ".github/workflows/x.yml", "name: x\n")
        self.git("checkout", "-q", "pr-ci")
        self.assertEqual(self.classify("pull_request", "main"), "tests=true")

    def test_a_non_pull_request_event_stands_the_full_run(self):
        self.git("checkout", "-q", "main")
        self.assertEqual(self.classify("push", "main"), "tests=true")
        self.assertEqual(self.classify("workflow_dispatch", ""), "tests=true")

    def test_an_empty_change_set_stands_the_full_run(self):
        self.git("checkout", "-q", "main")
        self.assertEqual(self.classify("pull_request", "main"), "tests=true")


if __name__ == "__main__":
    unittest.main()
