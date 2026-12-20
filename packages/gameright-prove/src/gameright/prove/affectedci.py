"""affectedci — the generated CI surface for affected-test selection.

Split out of ``affectedrun`` (issue #901): the workflow text
``--emit-ci`` writes — an affected-tests job running the PR
selection, plus one gated job per declared guard.

The job's run plan follows the spec (issue #1563): a pull
request runs the partial selection only, and a push to the
default branch runs the whole suite. The push form is a
completion loop, expressed in the platform's own idiom: the
workflow's concurrency group (one run in flight per ref,
never cancelled in progress, at most one owed) holds a
merge that lands mid-run to a single owed run, and the
push checkout names the branch itself, so the owed run
tests the branch's head when it starts — the latest main,
not the push that was superseded.

Every job the surface emits installs the latest published
gameright at run time and then runs a command from it, so
every job carries the provenance discipline the house's own
generated affected-tests job carries (issue #897): the
installed build is named on the job's face before anything
runs — provenance replaces the pin — and a carry probe asks
the installed build whether it carries the selection
command. A build predating the command stands the job down
named and green, never dying on argument parsing in
seconds; the first run whose installed release carries the
command runs for real with no regeneration.
"""
from __future__ import annotations

from gameright.core.cisteps import _runner_lines


# The condition a job's work steps carry: they stand only
# when the carry probe found the selection command in the
# installed build.
_CARRIED_IF = (
    "        if: steps.affected_tests_carry.outputs.carried == 'true'"
)


def _version_report_lines() -> list[str]:
    # The installed build named on the job's face (the
    # generated workflows' standing rule, issue #392):
    # provenance replaces the pin, and a job that cannot
    # name its version fails at this step instead of proving
    # against an unnamed substrate.
    script = [
        'resolved="$(python3 -m pip show gameright | grep \'^Version:\' | cut -d \' \' -f 2)"',
        'if [ -z "$resolved" ]; then',
        '  echo "The installed gameright version could not be named, so this run proves against nothing it can cite." >&2',
        "  exit 1",
        "fi",
        'echo "gameright $resolved — the latest published release, resolved at run time"',
        "{",
        '  echo "## gameright $resolved"',
        '  echo "This job installed the latest published gameright at run time and proves against $resolved (issue #392: provenance replaces the pin)."',
        '} >> "$GITHUB_STEP_SUMMARY"',
    ]
    return [
        "      - name: Report the installed gameright version",
        "        run: |",
        *[f"          {line}" for line in script],
    ]


def _carry_probe_lines(what: str) -> list[str]:
    # The carry probe (issue #901, the house job's form from
    # issue #897): the selection command can stand in the
    # tree ahead of the release that carries it, and this
    # surface installs the latest published build — so until
    # that release publishes, an unprobed run step dies on
    # argument parsing, in seconds, a standing red that
    # teaches its readers to ignore reds. The probe asks the
    # installed build the very question the run would answer
    # — the command's own --help, against the very install
    # the version report just named — and on a build without
    # the command it names the stand-down on the job's face:
    # the log, a warning annotation, and the step summary
    # carry the installed build, the missing command, and
    # this issue. The step itself passes either way; the
    # job's work steps stand down on its output. ``what`` is
    # the work the job carries: "the selection" for the
    # affected job, "the guard gate" for a guard job.
    script = [
        "if gameright prove affected-tests --help >/dev/null 2>&1; then",
        '  echo "carried=true" >> "$GITHUB_OUTPUT"',
        f'  echo "The installed build ($(gameright --version)) carries prove affected-tests: {what} runs below."',
        "else",
        '  echo "carried=false" >> "$GITHUB_OUTPUT"',
        f'  echo "::warning::affected-tests stands down: the installed build ($(gameright --version)) does not carry prove affected-tests yet (issue #901) — {what} does not run on this change."',
        "  {",
        '    echo "## affected-tests: standing down"',
        f'    echo "The build this job installed at run time — $(gameright --version), the latest published release, named in the version report above — does not carry \\`prove affected-tests\\` yet: the command stands in the tree, ahead of the release that carries it, so {what} cannot run and does not pretend to. The job activates itself, with no further change, on the first run whose installed release carries the command (issue #901)."',
        '  } >> "$GITHUB_STEP_SUMMARY"',
        "fi",
    ]
    return [
        "      - name: Ask the installed build whether it carries the selection",
        "        id: affected_tests_carry",
        "        run: |",
        *[f"          {line}" for line in script],
    ]


def render_ci_workflow(
    decl: Declaration,
    platform: str | None = None,
    default_branch: str = "main",
) -> str:
    """The generated CI surface: an affected-tests job running the
    PR selection, plus one gated job per declared guard. The
    jobs' runner form follows the tree's recorded
    platform (issue #946), handed in by the emit path; a tree
    recording none generates the Linux form. The push trigger
    names the tree's default branch (issue #1010), discovered
    by the emit path and handed in the same way: a push to
    any other branch draws no run, so a pull request head
    draws exactly one run set, and the pull_request trigger
    names no branch filter, so a stacked pull request draws
    the surface like any other."""
    lines = [
        "# Generated by `gameright prove affected-tests --emit-ci` (issue #844):",
        "# the affected-test selection and guard gates for this tree.",
        "# Regenerate after changing design/affected.yaml; edit the",
        "# declaration, not this file.",
        "#",
        "# The run plan (issue #1563): a pull request runs the partial",
        "# selection only; a push to the default branch runs the whole",
        "# suite, as a completion loop — the concurrency group below",
        "# holds at most one run in flight and one owed per ref, never",
        "# cancels a run in progress, and the push checkout names the",
        "# branch, so an owed run tests the branch's head when it",
        "# starts: the latest main, not a superseded push.",
        "name: affected",
        "on:",
        "  pull_request:",
        "  push:",
        f"    branches: [{default_branch}]",
        "concurrency:",
        "  group: affected-${{ github.workflow }}-${{ github.ref }}",
        "  cancel-in-progress: false",
        "jobs:",
        "  affected:",
        *_runner_lines(platform),
        "    steps:",
        "      - uses: actions/checkout@v4",
        "        if: github.event_name == 'push'",
        "        with:",
        "          fetch-depth: 0",
        f"          ref: {default_branch}",
        "      - uses: actions/checkout@v4",
        "        if: github.event_name != 'push'",
        "        with:",
        "          fetch-depth: 0",
        "      - uses: actions/setup-python@v5",
        "        with:",
        "          python-version: '3.12'",
        "      - run: pip install gameright",
        *_version_report_lines(),
        *_carry_probe_lines("the selection"),
        "      - name: Run the affected tests (a pull request runs the partial selection)",
        _CARRIED_IF + " && github.event_name == 'pull_request'",
        "        run: gameright prove affected-tests --base ${{ github.event.pull_request.base.sha }} --pr --run",
        "      - name: Run the whole suite (a push runs the full corpus)",
        _CARRIED_IF + " && github.event_name != 'pull_request'",
        "        run: gameright prove affected-tests --all --run",
    ]
    for guard in sorted(decl.guards):
        lines += [
            f"  guard-{guard.replace('_', '-').replace('/', '-').lower()}:",
            *_runner_lines(platform),
            "    steps:",
            "      - uses: actions/checkout@v4",
            "        with:",
            "          fetch-depth: 0",
            "      - uses: actions/setup-python@v5",
            "        with:",
            "          python-version: '3.12'",
            "      - run: pip install gameright",
            *_version_report_lines(),
            *_carry_probe_lines("the guard gate"),
            "      - id: gate",
            _CARRIED_IF,
            f"        run: echo \"run=$(gameright prove affected-tests --base ${{{{ github.event.pull_request.base.sha }}}} --guard {guard})\" >> \"$GITHUB_OUTPUT\"",
            f"      - name: Guard {guard}",
            "        if: steps.gate.outputs.run == 'true'",
            f"        run: echo \"guard {guard}: its inputs changed; run the guard's own check here\"",
        ]
    return "\n".join(lines) + "\n"
