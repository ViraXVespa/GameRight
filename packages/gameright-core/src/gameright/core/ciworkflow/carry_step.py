from __future__ import annotations
from ..ciform import GUARD_TOOL_REL, CiForm, CoupledForm, HomeForm, guard_name
from ..cisteps import (
    CLASSIFY_DOWN_IF,
    CLASSIFY_IF,
    GATE_IF,
    _checkout_step,
    _classified_setup_steps,
    _job_setup_steps,
    _post_gate_steps,
    _run_lines,
    _runner_lines,
)


def _carry_step(job: str, subcommand: str) -> list[str]:
    # The carry probe (issue #902, generalizing the
    # affected-tests probe of issue #897): a prove
    # subcommand stands in the tree ahead of the release
    # that carries it, and the published form installs the
    # latest published build — so until that release
    # publishes, the job's run step would die on argument
    # parsing, in seconds, on every PR, a standing red that
    # teaches its readers to ignore reds. The probe asks
    # the installed build the very question the run would
    # answer — the command's own --help, against the very
    # install the version report just named — and on a
    # build without the command it names the stand-down on
    # the job's face: the log, a warning annotation, and
    # the step summary carry the installed build, the
    # missing command, and this issue. The step itself
    # passes either way; the job's later steps stand down
    # on its output. The first run whose installed release
    # carries the command runs the check with no further
    # change: the surface activates with its release.
    from .prove_job import _carry_step_id
    script = "\n".join(
        [
            f"if gameright prove {subcommand} --help >/dev/null 2>&1; then",
            '  echo "carried=true" >> "$GITHUB_OUTPUT"',
            f'  echo "The installed build ($(gameright --version)) carries prove {subcommand}: the check runs below."',
            "else",
            '  echo "carried=false" >> "$GITHUB_OUTPUT"',
            f'  echo "::warning::{job} stands down: the installed build ($(gameright --version)) does not carry prove {subcommand} yet (issue #902) — the check does not run on this change."',
            "  {",
            f'    echo "## {job}: standing down"',
            f'    echo "The build this job installed at run time — $(gameright --version), the latest published release, named in the version report above — does not carry \\`prove {subcommand}\\` yet: the command stands in the tree, ahead of the release that carries it, so the check cannot run and does not pretend to. The job activates itself, with no further change, on the first run whose installed release carries the command (issue #902)."',
            '  } >> "$GITHUB_STEP_SUMMARY"',
            "fi",
        ]
    )
    return [
        f"      - name: Ask the installed build whether it carries prove {subcommand}",
        f"        id: {_carry_step_id(subcommand)}",
        *_run_lines(script),
    ]


# The header lines a workflow carrying the classify form
# carries: the form, stated in place.
CLASSIFY_HEADER = [
    "#",
    "# This workflow carries the classify form (issue #1734):",
    "# a `changes` job diffs each pull request against its",
    "# base and classifies the changed paths through the",
    "# tool's own derivation (`gameright prove classify`,",
    "# issue #1966), and the",
    "# suite-running job's steps stand down inside it when",
    "# the change stands entirely in the no-tests class",
    "# (words and generated surfaces). The classification is",
    "# fail-safe — a non-pull-request event, an underivable",
    "# or empty change set, or a change to the gating's own",
    "# inputs stands the full run — and no trigger `paths:`",
    "# filter stands anywhere: the scoping lives inside the",
    "# run, so a required context is never starved by a",
    "# workflow that never starts, and the gated job always",
    "# runs, its closing step reporting a stood-down",
    "# sentence as its pass (issue #1416).",
]


def _changes_job(
    form: CiForm = None, platform: str | None = None
) -> list[str]:
    """The changes job (issue #1734): the classifier the
    class-gated job needs. It invokes the tool's own
    derivation (`gameright prove classify`, issue #1966)
    under the standard setup prefix — the install is the
    price of one derivation, and a copied script in the
    workflow was the drift this form retires. Its one
    output is the tests class: the affected-tests job's
    steps stand down inside it when the class is false.
    """
    setup = _job_setup_steps(
        form, full_history=True, platform=platform)
    steps_at = setup.index("    steps:")
    return [
        "  changes:",
        "    name: Classify the change set",
        *setup[:steps_at],
        "    outputs:",
        "      tests: ${{ steps.classify.outputs.tests }}",
        *setup[steps_at:],
        "      - name: Classify the changed paths",
        "        id: classify",
        "        env:",
        "          EVENT_NAME: ${{ github.event_name }}",
        "          BASE_REF: ${{ github.base_ref }}",
        "        run: gameright prove classify",
    ]


def _classified_down_step() -> list[str]:
    """The class-gated job's closing step (issue #1734,
    issue #1416's form): it stands exactly when the
    classification stood the job's steps down, and
    reports the stood-down sentence — in the log and the
    job summary — as the job's pass, so the job's context
    is a reported verdict, never a skip.
    """
    script = "\n".join(
        [
            'echo "affected-tests stands down on the classification: '
            "this change stands entirely in the no-tests class "
            "(words and generated surfaces), so no suite judges "
            'it (issue #1734)."',
            "{",
            '  echo "## affected-tests: stood down on the classification"',
            '  echo "The changes job classified this change entirely '
            "in the no-tests class — docs, markdown, the changelog "
            "pool, repo meta — so the selection has nothing to "
            "run. The job itself ran and reports this sentence as "
            "its pass: a required context is never left skipped "
            '(issue #1416)."',
            '} >> "$GITHUB_STEP_SUMMARY"',
        ]
    )
    return [
        "      - name: Report the stood-down selection",
        CLASSIFY_DOWN_IF,
        *_run_lines(script),
    ]


# The condition the published form's post-probe steps
# carry under the classify form: the class releases the
# step, and the carry probe does too — either standing
# down ends the step, each named on its own face.
_CLASSIFY_CARRIED_IF = (
    "        if: needs.changes.outputs.tests == 'true' && "
    "steps.affected_tests_carry.outputs.carried == 'true'"
)
