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
from .fetch_base_step import _fetch_base_step


# The header lines a coupled consumer's workflow carries:
# the form, stated in place, so the render names the
# decisions it carries instead of reverting them silently.
COUPLED_HEADER = [
    "#",
    "# This tree is a coupled consumer (coupling.toml): every job",
    "# checks the declared partner out beside the tree and installs",
    "# its toolsets from that checkout into its own environment,",
    "# so the checks judge with the partner's live main as an",
    "# installed build — the same tree a coupled workstation",
    "# judges with — and no job installs a published copy",
    "# (issue #806). The version each job reports is the",
    "# partner's core dist's, which is the coupled tree's version.",
]


# The header lines a guard-declaring tree's workflow carries.
GUARDED_HEADER = [
    "#",
    "# This tree declares its guards (the guard registry in",
    "# tools/affected_tests.py): a plain job whose surface the",
    "# registry names is gated on the change touching that",
    "# surface's inputs, and a not-touched job reports a skip",
    "# verdict — a summary section, a warning annotation, and a",
    "# companion check run — so its green reads as a skip, not a",
    "# pass (issue #806). The diff-driven jobs are never gated:",
    "# the changelog check is diff-scoped by its own tooling, and",
    "# the prove umbrella and affected-test selection are",
    "# themselves selections.",
]


# The concurrency block a gated workflow carries, in the
# consumer's idiom: a PR's superseded runs cancel; pushes
# to the default branch never do — the group is per ref,
# and cancel-in-progress is off for push events.
CONCURRENCY_BLOCK = [
    "# A new push to a pull request cancels that PR's run still in",
    "# progress — only the newest code matters. Pushes to the",
    "# default branch are never cancelled: the group is per ref,",
    "# and cancel-in-progress is off for push events.",
    "concurrency:",
    "  group: ${{ github.workflow }}-${{ github.ref }}",
    "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}",
    "",
]


# The concurrency block the harness's own tree's workflow
# carries (issue #2425, issue #2391's slice 4 re-homed): a
# superseded pull-request head's prove run cancels when the
# newer head's run joins their group. The group carries the
# run's own id for every event but pull_request, so a push
# to main or a dispatch stands in a group of one and is
# never pending-replaced under the platform's default
# queue. The text is the landed file's, byte for byte.
HOME_CONCURRENCY_BLOCK = [
    "# Issue #2425 (issue #2391's slice 4, re-homed): a",
    "# superseded pull-request head's prove run cancels when",
    "# the newer head's run joins their group — one group per",
    "# PR, stable across its heads. Only pull_request cancels:",
    "# the group carries this run's own id for every other",
    "# event, so a push to main or a dispatch stands in a",
    "# group of one and can neither cancel nor be cancelled —",
    "# a landing's run is never spent by a later landing, and",
    "# no pending run of theirs is replaced under the",
    "# platform's default queue.",
    "concurrency:",
    "  group: ${{ github.workflow }}-${{ github.event_name == 'pull_request' && github.ref || github.run_id }}",
    "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}",
    "",
]


# The checks that take --baseline-base (issue #472), whose
# ruleset entries may declare it (issue #828). Of these,
# file-cap and script-cap run as plain jobs; docs-size
# rides the prove umbrella.
BASELINE_BASE_CHECKS = ("docs-size", "file-cap", "script-cap")


_PLAIN_BASELINE_CHECKS = ("file-cap", "script-cap")


def _common_baseline_base(
    baseline_bases: dict[str, str] | None, surfaces: list[str]
) -> str | None:
    """The one ref every baseline check among ``surfaces``
    (docs-size riding prove counts where prove stands)
    declares, or None: the prove job carries a single
    --baseline-base flag only where the declarations agree;
    differing per-check refs ride the umbrella's own
    ruleset read instead, which carries each check's own.
    """
    if not baseline_bases:
        return None
    refs = {
        baseline_bases[key]
        for key in BASELINE_BASE_CHECKS
        if key in baseline_bases
        and (key in surfaces or (key == "docs-size" and "prove" in surfaces))
    }
    return refs.pop() if len(refs) == 1 else None


# The checks that take --change-base (issue #873) are the
# baseline-base checks themselves: the same three size
# baselines, judged as a change against the ref's copies.
CHANGE_BASE_CHECKS = BASELINE_BASE_CHECKS


def _common_change_base(
    change_bases: dict[str, str] | None, surfaces: list[str]
) -> str | None:
    """The one ref every baseline check among ``surfaces``
    declares as its change base, or None — _common_baseline_base's
    rule for the change judgement (issue #873): the prove job
    carries a single --change-base flag only where the
    declarations agree; differing per-check refs ride the
    umbrella's own ruleset read instead."""
    if not change_bases:
        return None
    refs = {
        change_bases[key]
        for key in CHANGE_BASE_CHECKS
        if key in change_bases
        and (key in surfaces or (key == "docs-size" and "prove" in surfaces))
    }
    return refs.pop() if len(refs) == 1 else None


def _generated_job(
    form: CiForm = None,
    platform: str | None = None,
) -> list[str]:
    """The generated-surfaces job (issue #1307): the one
    verify-only read over every declared generated surface,
    run by CI as `gameright setup verify` — the committed
    files checked against their sources, CI authoring
    nothing. The job stands in the checks workflow in
    place of the retired auto-render's freshness role: it
    renders in a scratch worktree of the checkout and
    writes nothing to the tree. The token stands on the
    step because the roadmap render reads the board
    through ``gh``, the retired workflow's token form
    carried to the read. The checkout keeps the history
    whole, as the diff-driven jobs do: the baselines
    derivation reads the committed state it judges.

    On a pull request the read is scoped (issue #1399):
    the job fetches the base ref in the diff-driven jobs'
    standing form, writes the change set's diff, and
    hands it to the read, which renders only the
    surfaces the change triggers and names the rest as
    not triggered. On any other event — a push to the
    default branch, a manual dispatch — the read stands
    unscoped over every surface, the backstop the scoped
    form scopes from.
    """
    lines = [
        "  generated:",
        *_job_setup_steps(form, full_history=True, platform=platform),
        *_fetch_base_step(with_tags=False),
        "      - name: Verify the generated surfaces",
        "        env:",
        "          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(
            'if [ "${{ github.event_name }}" = "pull_request" ]; then\n'
            '  git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            '  gameright setup verify --root . --diff "$RUNNER_TEMP/change.diff"\n'
            "else\n"
            "  gameright setup verify --root .\n"
            "fi"
        ),
    ]
    return lines
