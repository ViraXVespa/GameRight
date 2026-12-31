from cisetupkit import *  # noqa: F401,F403
from ciformkit import FORM as COUPLED_FORM
from gameright.core.ciform import HomeForm
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_sweep_workflow,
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
        # Issue #2203: the gate also admits push, and the
        # step's script derives the range from the event —
        # the base ref on a pull request or a dispatch, the
        # push's own before on a push (with the change-base
        # at the before where one is declared), and the
        # whole tree where a push names no before.
        text = render_workflow(["prove"], "9.9.9")
        self.assertNotIn("fetch-depth: 0", text)
        self.assertIn("Fetch the base ref for the diff", text)
        self.assertIn('git merge-base "$base" HEAD', text)
        self.assertNotIn("+refs/tags/", text)
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'workflow_dispatch'"
            " || github.event_name == 'push'",
            text,
        )
        self.assertIn(
            "BASE_REF: origin/${{ github.base_ref || "
            "github.event.repository.default_branch }}",
            text,
        )
        self.assertIn("EVENT_NAME: ${{ github.event_name }}", text)
        self.assertIn("PUSH_BEFORE: ${{ github.event.before }}", text)
        self.assertIn(
            'if [ "$EVENT_NAME" = "push" ] && [ -n "$PUSH_BEFORE" ]',
            text,
        )
        self.assertIn(
            'gameright prove prove --root . '
            '--range "$PUSH_BEFORE...HEAD"',
            text,
        )
        self.assertIn(
            'gameright prove prove --root . '
            '--range "$BASE_REF...HEAD"',
            text,
        )

    def test_prove_job_runs_on_a_push_in_the_coupled_form(self):
        # Issue #2203, the coupled form: the prove job's gate
        # admits a push and its step derives the push range,
        # while the changelog job keeps its pull-request gate
        # — the asymmetry's cure is the prove job's, in every
        # form the generator renders.
        text = render_workflow(
            ["changelog", "prove"], "9.9.9", COUPLED_FORM
        )
        prove = text.split("  prove:\n", 1)[1]
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'push'",
            prove,
        )
        self.assertIn('--range "$PUSH_BEFORE...HEAD"', prove)
        changelog = text.split("  changelog:\n", 1)[1].split(
            "  prove:\n", 1
        )[0]
        self.assertIn(
            "if: github.event_name == 'pull_request'", changelog
        )
        self.assertNotIn("github.event_name == 'push'", changelog)

    def test_prove_job_runs_on_a_push_in_the_home_form(self):
        # Issue #2203, the home form: on a push the step
        # judges the push's own range with the change-base
        # standing at the before, as this form's tree
        # declares one — a direct push lands proved in the
        # harness's own tree too.
        text = render_workflow(
            ["prove"],
            "9.9.9",
            HomeForm(),
            change_bases={"file-cap": "origin/main"},
        )
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'workflow_dispatch'"
            " || github.event_name == 'push'",
            text,
        )
        self.assertIn(
            'gameright prove prove --root . '
            '--range "$PUSH_BEFORE...HEAD" '
            '--change-base "$PUSH_BEFORE"',
            text,
        )
        self.assertIn("PUSH_BEFORE: ${{ github.event.before }}", text)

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
        # proves the same range — derived from the event as
        # the published step derives it (issue #2203): the
        # push's own before on a push, the base ref otherwise,
        # the whole tree where a push names no before.
        self.assertIn(
            '( cd "$src" && "$venv/bin/python" -m pip install '
            './packages/gameright-*/ . )',
            text,
        )
        self.assertIn('cp -r packages "$src/"', text)
        self.assertIn('range="$PUSH_BEFORE...HEAD"', text)
        self.assertIn('range="$BASE_REF...HEAD"', text)
        self.assertIn(
            '"$tree_gameright" prove prove --root . --range "$range"',
            text,
        )
        self.assertIn('"$tree_gameright" prove prove --root .', text)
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

    def test_coupled_jobs_install_the_coupled_checkout(self):
        # GR #2962 (the Author's ruling on DD #3183's named
        # question, form (a)): a coupled job installs the
        # coupled checkout into its environment — the home
        # form's scratch-copy install, applied to the partner
        # checkout — ahead of its judging invocations, so the
        # bare gameright program the jobs invoke stands on
        # PATH as an installed distribution and the prove
        # legs mint their verdicts from it. No path step
        # stands beside the install: the path set's only
        # consumers in a job were those invocations, and a
        # PYTHONPATH write would shadow the installed build.
        text = render_workflow(
            ["changelog", "prove"], "9.9.9", COUPLED_FORM
        )
        self.assertIn("Install gameright (coupled checkout)", text)
        self.assertIn(
            'src="$RUNNER_TEMP/gameright-coupled-checkout"', text
        )
        self.assertIn(
            'cp -r .coupling/GameRight/packages "$src/"', text
        )
        self.assertIn(
            "cp .coupling/GameRight/pyproject.toml "
            ".coupling/GameRight/README.md "
            '.coupling/GameRight/LICENSE "$src/"',
            text,
        )
        self.assertIn(
            '( cd "$src" && python3 -m pip install '
            './packages/gameright-*/ . )',
            text,
        )
        self.assertNotIn("Couple gameright by path", text)
        self.assertNotIn("PYTHONPATH", text)
        # The install stands ahead of the judging invocation:
        # in the prove job, the install step precedes the
        # prove step that mints the verdict.
        prove = text.split("  prove:\n", 1)[1]
        self.assertLess(
            prove.index("Install gameright (coupled checkout)"),
            prove.index("gameright prove prove"),
        )
        # The WDB specimen (PR #471, charged into this course
        # at 8241078836): the check invocations answer too,
        # not only the judging legs. In a clean environment
        # the path form left every bare gameright invocation
        # at "command not found"; taken as a whole, each
        # rendered job that invokes the bare program carries
        # the install ahead of its first invocation, so the
        # entry point stands on PATH when the check runs.
        changelog = text.split("  changelog:\n", 1)[1].split(
            "\n  prove:\n", 1
        )[0]
        self.assertLess(
            changelog.index(
                "Install gameright (coupled checkout)"
            ),
            changelog.index("gameright doc changelog check"),
        )
        # Per-job sections, split on the two-space job keys:
        # a job whose steps invoke the bare program (a run
        # line opening with it) carries the install ahead of
        # the first such line.
        chunks = text.split("\njobs:\n", 1)[1]
        for chunk in chunks.split("\n  "):
            invoked = [
                chunk.find(marker)
                for marker in (
                    "\n          gameright ",
                    "\n            gameright ",
                )
                if chunk.find(marker) != -1
            ]
            if not invoked:
                continue
            self.assertIn(
                "Install gameright (coupled checkout)", chunk
            )
            self.assertLess(
                chunk.index(
                    "Install gameright (coupled checkout)"
                ),
                min(invoked),
            )
        # The version report names the installed build beside
        # the checkout's head: the version read from the
        # install (the partner's core dist, pip show), the
        # head from the checkout's git — the pre-#2924
        # coupled report's shape, on the installed build.
        self.assertIn(
            "python3 -m pip show gameright-core", text
        )
        self.assertIn(
            "git -C .coupling/GameRight rev-parse HEAD", text
        )
        self.assertIn(
            "Report the installed gameright version", text
        )
        self.assertNotIn(
            "Report the coupled gameright version", text
        )
        # The sweep workflows open through the same prefix:
        # a coupled sweep job carries the install, not the
        # retired path step.
        sweep = render_sweep_workflow("9.9.9", COUPLED_FORM)
        self.assertIn("Install gameright (coupled checkout)", sweep)
        self.assertNotIn("Couple gameright by path", sweep)
        self.assertNotIn("PYTHONPATH", sweep)

    def test_job_commands_are_the_real_cli_invocations(self):
        text = render_workflow(ALL_SURFACES, "9.9.9")
        for command in (
            "gameright doc roadmap check --root .",
            "gameright doc code-map check --root .",
            "gameright prove contracts",
            "gameright prove file-cap --root .",
            "gameright prove script-cap --root .",
        ):
            self.assertIn(f"run: |\n          {command}", text)
        # Issue #2203: the prove step's script derives its
        # range from the event, so its invocations stand as
        # the script's branch lines, not as a run block's
        # first line — each is still the real CLI invocation.
        for command in (
            'gameright prove prove --root . --range "$PUSH_BEFORE...HEAD"',
            "gameright prove prove --root .",
            'gameright prove prove --root . --range "$BASE_REF...HEAD"',
        ):
            self.assertIn(f"\n            {command}", text)
        # deps is wired as no job at all (issue #361): its command
        # appears in the scoping comment, never as a run step.
        self.assertNotIn("run: |\n          gameright prove deps", text)
