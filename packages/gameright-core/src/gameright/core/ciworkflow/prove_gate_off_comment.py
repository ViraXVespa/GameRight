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
from .prove_job import _carried_if, _prove_subcommand
from .carry_step import _carry_step
from .showcase_workflow_comment import _gate_off_comment


def _prove_gate_off_comment(checks: list[str]) -> list[str]:
    """The comment the prove job carries when the tree
    stands size gates down (issue #1751): the umbrella
    reads the declaration itself at run time — no flag
    rides its command — so the comment is the wiring's
    record in the workflow: which checks stand down, and
    what their failures mean while they do."""
    named = ", ".join(checks)
    return [
        "  # Gates stood down by configuration (issue #1751):",
        "  # enforcement follows the surface_config declaration",
        f"  # in design/routes.yaml for {named}. The umbrella",
        "  # below reads the declaration itself: a stood-down",
        "  # check still runs and reports in full, and its failure",
        "  # is carried apart from the run's tally — measured, not",
        "  # blocking — on a surface the declaration does not",
        "  # enforce. The next regeneration drops this comment",
        "  # when the declaration no longer stands a gate down.",
    ]


def _plain_job(
    job: str,
    step_name: str,
    command: str,
    form: CiForm = None,
    guards: frozenset[str] = frozenset(),
    *,
    board_read: bool = False,
    full_history: bool = False,
    platform: str | None = None,
    gate_off: bool = False,
) -> list[str]:
    # A plain tree check: it runs on every event the trigger
    # admits — pull requests, pushes to the default branch,
    # manual dispatch — with no job-level guard (issue #1010:
    # the trigger alone decides which events draw runs, so no
    # event-gated duplicate and no all-skipped twin can stand).
    # In a tree that declares its guards, a job whose surface
    # the registry names takes the gated shape instead
    # (issue #806).
    from .gated_job import _gated_job
    if guard_name(job) in guards:
        return _gated_job(
            job, step_name, command, form,
            board_read=board_read, full_history=full_history,
            platform=platform, gate_off=gate_off,
        )
    lines = []
    if gate_off:
        lines += _gate_off_comment(job)
    lines += [
        f"  {job}:",
        *_job_setup_steps(form, full_history=full_history, platform=platform),
    ]
    # The published form's carry probe (issue #902): a job
    # whose command is a prove subcommand asks the installed
    # build whether it carries that subcommand before its
    # check runs, and the check stands down on the verdict.
    # The coupled form's install is the tree itself, which
    # carries the command by construction — no probe.
    subcommand = _prove_subcommand(command) if form is None else None
    if subcommand is not None:
        lines += _carry_step(job, subcommand)
    lines.append(f"      - name: {step_name}")
    if subcommand is not None:
        lines.append(_carried_if(subcommand))
    if gate_off:
        lines.append("        continue-on-error: true")
    lines += _run_lines(command)
    return lines


def _gate_script(guard: str) -> str:
    """The gate step's script: on a pull request, ask the
    tree's guard tool whether the change touches the guard's
    inputs; on any other event the surface runs in full —
    a manual run and a default-branch push verify the whole
    tree, the scoping is a PR-path property.
    """
    return "\n".join(
        [
            'if [ "${{ github.event_name }}" != "pull_request" ]; then',
            '  echo "run=true" >> "$GITHUB_OUTPUT"',
            "else",
            f'  echo "run=$(python3 {GUARD_TOOL_REL} --base '
            "${{ github.event.pull_request.base.sha }} "
            f'--guard {guard})" >> "$GITHUB_OUTPUT"',
            "fi",
        ]
    )


def _skip_script(job: str, guard: str, display: str) -> str:
    """The not-touched step's script: the skip verdict.

    The verdict is said three ways, so no reader of the run
    can mistake the green for a pass: the step's own log
    line, a SKIPPED section in the job summary with a
    warning annotation, and a companion check run named for
    the job with the skipped conclusion, posted through the
    API — a failure to post it (a token without the checks
    permission, as on a fork PR) is named in the log, and
    the summary still carries the verdict.
    """
    untouched = (
        f"This change touches no {guard} input "
        f"({GUARD_TOOL_REL} GUARD_INPUTS); the check runs in "
        "full on manual runs, on pushes to the default "
        "branch, and on changes to the surface's own inputs."
    )
    template = "\n".join(
        [
            f'echo "{untouched}"',
            "{",
            f'  echo "## SKIPPED — the {display} check did not run"',
            "  echo",
            f'  echo "{untouched} This job\'s green check means '
            '\\"not needed for this change\\", not \\"passed\\"."',
            '} >> "$GITHUB_STEP_SUMMARY"',
            f'echo "::warning title={job} SKIPPED::The {display} '
            "check did not run for this change (the guard gate); "
            'this job\'s green check is a skip, not a pass."',
            'head_sha="${{ github.event.pull_request.head.sha }}"',
            'if [ -z "$head_sha" ]; then head_sha="${{ github.sha }}"; fi',
            f'payload="$RUNNER_TEMP/skip-check-run-{job}.json"',
            "jq -n \\",
            f'  --arg name "{job} — SKIPPED (not run)" \\',
            '  --arg head_sha "$head_sha" \\',
            '  --arg details_url "${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}/attempts/${{ github.run_attempt }}" \\',
            f'  --arg external_id "skip-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}-{job}" \\',
            f'  --arg title "SKIPPED — the {display} check did not run" \\',
            f'  --arg summary "The guard gate ({GUARD_TOOL_REL} GUARD_INPUTS) found no {guard} input in this change, so the {job} job succeeded without running the check. Its green check is this skip, not a pass; the job summary carries the full verdict." \\',
            '  \'{name: $name, head_sha: $head_sha, status: "completed", conclusion: "skipped", details_url: $details_url, external_id: $external_id, output: {title: $title, summary: $summary}}\' \\',
            '  > "$payload"',
            'if ! gh api "repos/${{ github.repository }}/check-runs" --method POST --input "$payload" > /dev/null; then',
            '  echo "The companion SKIPPED check run could not be posted (the token may lack checks: write, e.g. on a fork PR); the job summary above still carries the verdict."',
            "fi",
        ]
    )
    return template
