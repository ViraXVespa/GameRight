from cisetupkit import *  # noqa: F401,F403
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
from cisetupkit import ALL_SURFACES


class Render_part2:
    def test_prove_job_carries_the_pr_range_plumbing(self):
        # Issue #283: the umbrella is diff-driven, so its job
        # is the changelog job's shape — pull-request first.
        # Issue #337: same base-ref fetch, minus the tags.
        # Issue #689: the gate also admits workflow_dispatch
        # (the watcher's re-trigger), and the base falls back
        # to the default branch where no base_ref stands.
        text = render_workflow(["prove"], "9.9.9")
        self.assertNotIn("fetch-depth: 0", text)
        self.assertIn("Fetch the base ref for the diff", text)
        self.assertIn('git merge-base "$base" HEAD', text)
        self.assertNotIn("+refs/tags/", text)
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'workflow_dispatch'",
            text,
        )
        self.assertIn(
            "BASE_REF: origin/${{ github.base_ref || "
            "github.event.repository.default_branch }}",
            text,
        )
        self.assertIn(
            'run: |\n          gameright prove prove --root . '
            '--range "$BASE_REF...HEAD"',
            text,
        )

    def test_prove_job_carries_the_registry_divergence_fallback(self):
        # Issue #502: the published prove step keeps its verdict
        # on the run but no longer ends the job — it is
        # continue-on-error under a named id, and the fallback
        # step sits only on its failure outcome.
        text = render_workflow(["prove"], "9.9.9")
        self.assertIn("id: published_prove", text)
        self.assertIn("continue-on-error: true", text)
        self.assertIn(
            "Prove with the tree's build (the registry-divergence fallback)",
            text,
        )
        self.assertIn(
            "if: steps.published_prove.outcome == 'failure'", text
        )
        # The fallback's gates, in its own words: a tree with no
        # harness source stands the published verdict down, and
        # a tree build that also fails leaves the verdict FAIL.
        self.assertIn("no harness source (no packages/gameright-*)", text)
        self.assertIn("the published build's verdict stands", text)
        self.assertIn("unproven under both builds", text)
        # The registry states are named, never silent: ahead,
        # diverged, identical — each with its reason.
        self.assertIn("AHEAD OF PUBLISHED", text)
        self.assertIn("DIVERGED FROM PUBLISHED", text)
        self.assertIn("IDENTICAL", text)
        # The tree build installs from a copy of the tree in
        # one resolution (the internal pins resolve locally,
        # never against the index; the copy keeps the install's
        # build artefacts out of the tree the prove judges) and
        # proves the same range.
        self.assertIn(
            '( cd "$src" && "$venv/bin/python" -m pip install '
            './packages/gameright-*/ . )',
            text,
        )
        self.assertIn('cp -r packages "$src/"', text)
        self.assertIn(
            '"$tree_gameright" prove prove --root . --range "$BASE_REF...HEAD"',
            text,
        )
        # No other job carries the fallback: it is the prove
        # job's second judge, not a general shape.
        other = render_workflow(["changelog", "roadmap"], "9.9.9")
        self.assertNotIn("registry-divergence fallback", other)

    def test_prove_fallback_names_the_windows_venv_layout(self):
        # Issue #1092: under the Windows runner form the
        # fallback's venv invocation names the layout a
        # Windows venv actually lays down — Scripts, not
        # bin — stated from the tree's recorded platform,
        # so the second judge can sit on a Windows tree.
        # The Linux form's script stands byte for byte.
        text = render_workflow(["prove"], "9.9.9", platform="windows")
        self.assertIn("windows-latest", text)
        self.assertIn(
            '( cd "$src" && "$venv/Scripts/python" -m pip install '
            './packages/gameright-*/ . )',
            text,
        )
        self.assertIn('"$venv/Scripts/python" -c "$dump"', text)
        self.assertIn('tree_gameright="$venv/Scripts/gameright"', text)
        self.assertNotIn('"$venv/bin/', text)
        linux = render_workflow(["prove"], "9.9.9")
        self.assertIn('"$venv/bin/python"', linux)
        self.assertNotIn('"$venv/Scripts/', linux)

    def test_job_commands_are_the_real_cli_invocations(self):
        text = render_workflow(ALL_SURFACES, "9.9.9")
        for command in (
            "gameright doc roadmap check --root .",
            "gameright doc code-map check --root .",
            "gameright prove contracts",
            "gameright prove file-cap --root .",
            "gameright prove script-cap --root .",
            'gameright prove prove --root . --range "$BASE_REF...HEAD"',
        ):
            self.assertIn(f"run: |\n          {command}", text)
        # deps is wired as no job at all (issue #361): its command
        # appears in the scoping comment, never as a run step.
        self.assertNotIn("run: |\n          gameright prove deps", text)
