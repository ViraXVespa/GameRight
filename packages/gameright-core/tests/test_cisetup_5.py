from cisetupkit import *  # noqa: F401,F403
import unittest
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
from gameright.core.ciprove import _FALLBACK_SCRIPT
from gameright.core.ciworkflow.prove_job import _prove_step_script
from cisetupkit import ALL_SURFACES, FETCH_SCRIPT, VERSION_SCRIPT, carry_script, job_names, run_values


class RunScalarTests(unittest.TestCase):
    """The block-scalar pin (issue #272).

    Every emitted run step is a literal block scalar, so the
    command the runner receives is the command the generator
    wrote. DepthDriver's issue #906 is the failure this pins
    against: a plain-scalar run step whose text cites an issue
    is truncated by YAML's comment rule at the ` #`. These
    tests read the generated workflows back under the scalar
    rules (run_values) and check every run value against the
    intended command.
    """

    CITATION_COMMAND = (
        'echo "This change touches no roadmap input '
        "(tools/affected_tests.py GUARD_INPUTS, issue #894); the check "
        'runs in full on manual runs and the roadmap\'s own changes."'
    )

    def workflows(self) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, "9.9.9"),
        }

    def test_no_run_step_is_a_plain_scalar(self):
        for rel, text in self.workflows().items():
            for line in text.splitlines():
                stripped = line.lstrip(" ")
                if stripped.startswith("run: "):
                    with self.subTest(workflow=rel, line=line):
                        self.assertEqual(stripped, "run: |")

    def test_run_values_round_trip_the_generated_workflows(self):
        install = "python3 -m pip install gameright"
        checks = [
            'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
            '--base-ref "$BASE_REF"',
            "gameright doc roadmap check --root .",
            "gameright doc code-map check --root .",
            "gameright prove contracts",
            "gameright prove load-graph --root .",
            "gameright prove file-cap --root .",
            "gameright prove script-cap --root .",
        ]
        # Issue #392: every job's install is followed by the
        # resolved-version report (VERSION_SCRIPT) before its
        # work steps. Issue #337: the two diff-driven jobs
        # (changelog first, prove last) carry FETCH_SCRIPT
        # between the report and the check — the changelog
        # job's with the v* tag fetch, the prove job's without.
        # Issue #502: the prove job's check is followed by the
        # registry-divergence fallback's script, round-tripped
        # here against the generator's own constant (ciprove's
        # _FALLBACK_SCRIPT) — the round-trip is the pin; the
        # script's content is pinned by the RenderTests above.
        # Issue #2203: the prove job's check is itself a
        # script — the event-derived range — round-tripped
        # here against the generator's own derivation
        # (prove_job's _prove_step_script at this render's
        # bases, which are none).
        # Issue #902: a plain job whose command is a prove
        # subcommand carries its carry probe's script between
        # the report and the check.
        fetch_plain = "\n".join(
            line for line in FETCH_SCRIPT.splitlines() if "+refs/tags/" not in line
        )
        probes = {
            "gameright prove contracts": ("contracts", "contracts"),
            "gameright prove load-graph --root .": ("load-graph", "load-graph"),
            "gameright prove file-cap --root .": ("file-cap", "file-cap"),
            "gameright prove script-cap --root .": ("script-cap", "script-cap"),
        }
        expected = (
            [install, VERSION_SCRIPT, FETCH_SCRIPT, checks[0]]
            + [
                value
                for check in checks[1:]
                for value in (
                    install,
                    VERSION_SCRIPT,
                    *(
                        [carry_script(*probes[check])]
                        if check in probes
                        else []
                    ),
                    check,
                )
            ]
            + [
                install,
                VERSION_SCRIPT,
                fetch_plain,
                _prove_step_script(None, None),
                _FALLBACK_SCRIPT,
            ]
        )
        values = run_values(render_workflow(ALL_SURFACES, "9.9.9"))
        self.assertEqual([v.removesuffix("\n") for v in values], expected)

    def test_the_generated_job_runs_the_verify_read(self):
        # Issue #1307: with verify set, the checks workflow
        # carries the generated-surfaces job — the one
        # verify-only read, its step carrying the token the
        # roadmap render reads the board through. Without
        # verify, no such job stands.
        text = render_workflow(ALL_SURFACES, "9.9.9", verify=True)
        self.assertIn("generated", job_names(text))
        self.assertIn("GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}", text)
        plain = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertNotIn("generated", job_names(plain))

    def test_the_generated_job_scopes_the_read_on_pull_requests(self):
        # Issue #1399: on a pull request the generated job
        # hands the read the change set's diff — the read
        # renders only the surfaces the change triggers —
        # and on any other event the unscoped read stands
        # as the backstop. The fetch of the base ref rides
        # the diff-driven jobs' standing step.
        text = render_workflow(ALL_SURFACES, "9.9.9", verify=True)
        values = [v.removesuffix("\n") for v in run_values(text)]
        scoped = [
            v for v in values if "gameright setup verify" in v
        ]
        self.assertEqual(len(scoped), 1, values)
        script = scoped[0]
        self.assertIn(
            'if [ "${{ github.event_name }}" = "pull_request" ]; then',
            script,
        )
        self.assertIn(
            'git diff --name-status "$BASE_REF...HEAD" '
            '> "$RUNNER_TEMP/change.diff"',
            script,
        )
        self.assertIn(
            'gameright setup verify --root . '
            '--diff "$RUNNER_TEMP/change.diff"',
            script,
        )
        self.assertIn("  gameright setup verify --root .\n", script)
        self.assertIn("Fetch the base ref for the diff", text)

    def test_issue_citing_step_text_round_trips_byte_complete(self):
        # The #906 shape: a step whose text cites an issue must
        # reach the runner whole.
        lines = [
            "name: GameRight checks",
            "",
            "jobs:",
            *cisetup._plain_job(
                "roadmap",
                "Surface not touched by this change",
                self.CITATION_COMMAND,
            ),
            "",
        ]
        values = run_values("\n".join(lines))
        self.assertEqual(
            [v.removesuffix("\n") for v in values],
            [
                "python3 -m pip install gameright",
                VERSION_SCRIPT,
                self.CITATION_COMMAND,
            ],
        )

    def test_the_reader_models_the_comment_rule(self):
        # The rig is not vacuous: handed a plain scalar of the
        # pre-#272 shape, it reads the truncated value YAML would
        # read — so the round-trip tests above would catch it.
        text = (
            "      - name: Surface not touched by this change\n"
            f"        run: {self.CITATION_COMMAND}\n"
        )
        self.assertEqual(
            run_values(text),
            ['echo "This change touches no roadmap input '
            "(tools/affected_tests.py GUARD_INPUTS, issue"],
        )
        text = "      - name: Check\n        run: gameright prove deps\n"
        self.assertEqual(run_values(text), ["gameright prove deps"])
