"""The checks-workflow text ``gameright setup ci`` generates.

The rendering half of :mod:`gameright.core.cisetup`: the detected
surfaces in, the checks workflow's text out. Detection, the
write discipline, the auto-render workflow's text, and the
auto-render runner live in cisetup; what a generated job looks
like lives here.

Step ordering inside the emitted jobs follows the CI direction
(2026-12-09, issue #259): steps that are not order-dependent run
shortest first; dependent steps keep their required order. Every
job emitted here is a pure dependent chain — checkout,
setup-python, the pinned install, then the job's single check —
so no job carries two independent steps whose order could be
swapped. The test suite pins the property: it classifies every
emitted step, and a future step outside the chain must be
duration-classified there and emitted shortest-first among the
job's independent steps, or the suite fails.

Every run step is emitted as a literal block scalar
(``run: |``), never a plain scalar (issue #272). A plain scalar
is read under YAML's comment rule — a ` #` in the text starts a
comment and silently truncates the value — so any step text
carrying an issue citation reaches the runner cut in half (the
failure DepthDriver's issue #906 found, in hand-added guard
steps; the generator's own steps were plain scalars too,
modelling exactly the shape that broke). The block-scalar
discipline removes the shape: whatever a step's text contains,
the command the runner receives is the command the generator
wrote. The test suite pins the round-trip, including a step
whose text cites an issue.

The workflow fires on pull_request, push, and manual dispatch
(issue #334). Firing on push matters because a direct push to
the default branch otherwise lands with no checks at all — the
hole the audit found in this repo's own hand-written CI. The
jobs sort themselves by guard: the diff-driven jobs (changelog,
prove) need a PR base ref, so they guard themselves to
pull_request events only; the plain tree checks carry the
auto-render workflow's default-branch guard, so a push to the
default branch runs them while a push to a PR branch — already
covered by that branch's pull_request runs — does not pay for
the same checks twice.
"""
from __future__ import annotations

# Surface keys in job order: the order jobs appear in the generated
# workflow and in this command's report lines.
SURFACE_ORDER = (
    "changelog", "roadmap", "code-map", "contracts", "load-graph",
    "tasks", "file-cap", "script-cap", "deps", "prove",
)

# Surfaces detected and reported but deliberately given no job:
# wiring one would ship a job that cannot tell the truth on a
# stock runner. deps is the one (issue #361): `prove deps` proves
# a machine is set up for the tools — the declared external
# programs actually installed — and a stock runner never is that
# machine, so the job would be red from its first run without
# saying anything about the tree. The decision is named wherever
# it lands — in cisetup's report (DEPS_NOTE) and in the
# generated workflow where the job would have stood
# (DEPS_WORKFLOW_COMMENT) — never silently: silence is how the
# red-by-design job shipped in the first place.
NO_JOB_SURFACES = ("deps",)

# The comment the generated workflow carries where the deps job
# would have stood: the scoping, named where a reader of the
# YAML meets it.
DEPS_WORKFLOW_COMMENT = [
    "  # No deps job, deliberately (issue #361): `gameright prove deps`",
    "  # proves a machine is set up for the tools — the declared external",
    "  # programs actually installed — and a stock CI runner is never that",
    "  # machine, so the job would be red from its first run without saying",
    "  # anything about this tree. Run it on a set-up machine instead.",
]


def _run_lines(command: str) -> list[str]:
    """A step's ``run`` lines: the command as a literal block scalar.

    Never a plain scalar (the module docstring tells why: YAML's
    comment rule would truncate the value at a ` #`). A literal
    block scalar carries the text verbatim, so the command a step
    runs is the command the generator wrote.
    """
    return ["        run: |", *[f"          {line}" for line in command.splitlines()]]


def _install_step(version: str) -> list[str]:
    return [
        "      - name: Install gameright (pinned)",
        *_run_lines(f'python3 -m pip install "gameright=={version}"'),
    ]


def _plain_job(job: str, step_name: str, command: str, version: str) -> list[str]:
    # A plain tree check: it runs on pull_request and dispatch
    # events as before, and — the issue #334 addition — on pushes
    # to the default branch, under the same guard the auto-render
    # workflow carries. Pushes to other branches skip: a branch
    # with a PR is covered by its pull_request runs, and a branch
    # without one has no default-branch landing to prove.
    return [
        f"  {job}:",
        "    if: github.event_name != 'push' || "
        "github.ref_name == github.event.repository.default_branch",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        f"      - name: {step_name}",
        *_run_lines(command),
    ]


def _changelog_job(version: str) -> list[str]:
    # The changelog-pr pattern, generalized: the check needs the PR
    # base ref and the change set's diff, so the checkout is
    # full-history and the job only runs on pull_request events.
    return [
        "  changelog:",
        "    if: github.event_name == 'pull_request'",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "        with:",
        "          fetch-depth: 0",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        "      - name: Check the change set's changelog entry",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref }}",
        *_run_lines(
            'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
            '--base-ref "$BASE_REF"'
        ),
    ]


def _prove_job(version: str) -> list[str]:
    # The changelog job's shape, for the same reason: the umbrella
    # is diff-driven, so it needs the PR base ref and a full-history
    # checkout to read the range.
    return [
        "  prove:",
        "    if: github.event_name == 'pull_request'",
        "    runs-on: ubuntu-latest",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "        with:",
        "          fetch-depth: 0",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        *_install_step(version),
        "      - name: Prove the change set under the tree's ruleset",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref }}",
        *_run_lines(
            'gameright prove prove --root . --range "$BASE_REF...HEAD"'
        ),
    ]


_JOB_BUILDERS = {
    "roadmap": lambda version: _plain_job(
        "roadmap", "Check the roadmap", "gameright doc roadmap check --root .", version
    ),
    "code-map": lambda version: _plain_job(
        "code-map", "Check the code map", "gameright doc code-map check --root .", version
    ),
    "contracts": lambda version: _plain_job(
        "contracts", "Check the CLI contracts", "gameright prove contracts", version
    ),
    "load-graph": lambda version: _plain_job(
        "load-graph", "Check the routing graph", "gameright prove load-graph --root .", version
    ),
    "tasks": lambda version: _plain_job(
        "tasks", "Check the task files", "gameright doc task check --root .", version
    ),
    "file-cap": lambda version: _plain_job(
        "file-cap", "Check the file caps", "gameright prove file-cap --root .", version
    ),
    "script-cap": lambda version: _plain_job(
        "script-cap", "Check the script caps", "gameright prove script-cap --root .", version
    ),
}


def render_workflow(surfaces: list[str], version: str) -> str:
    """The workflow text for a surface set, as `version` generates it."""
    lines = [
        f"# Generated by `gameright setup ci` (gameright {version}): the checks",
        "# this tree carries, wired for GitHub Actions. Generated once, owned",
        "# thereafter — edit freely. `gameright setup ci --check` reports the",
        "# drift from a fresh generation; `--force` regenerates it.",
        "name: GameRight checks",
        "",
        # The push trigger is bare, like the auto-render
        # workflow's: which pushes run which jobs is the jobs'
        # own guards' business (the module docstring tells why),
        # not the trigger's — the trigger cannot name the default
        # branch without presuming it is called "main".
        "on:",
        "  pull_request:",
        "  push:",
        "  workflow_dispatch:",
        "",
        "permissions:",
        "  contents: read",
        "",
        "jobs:",
    ]
    for key in SURFACE_ORDER:
        if key not in surfaces:
            continue
        if key in NO_JOB_SURFACES:
            lines += DEPS_WORKFLOW_COMMENT
        elif key == "changelog":
            lines += _changelog_job(version)
        elif key == "prove":
            lines += _prove_job(version)
        else:
            lines += _JOB_BUILDERS[key](version)
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"
