"""The checks-workflow text ``gameright setup ci`` generates.

The rendering half of :mod:`gameright.core.cisetup`: the detected
surfaces in, the checks workflow's text out. Detection, the write
discipline, and the sweep workflows live in cisetup; what a
generated job looks like lives here.

Step ordering inside the emitted jobs follows the CI direction
(2026-12-09, issue #259): steps that are not order-dependent run
shortest first; dependent steps keep their required order. Every
job emitted here is a pure dependent chain — checkout,
setup-python, the pip-cache restore, the latest install, the
resolved-version report, then the job's single check. The test
suite pins the property: it classifies every emitted step, and
a future step outside the chain must be duration-classified
there and emitted shortest-first among the job's independent
steps, or the suite fails.

The install is unpinned (issue #392): a generated workflow
takes the latest published gameright at run time, never the
version that generated it — a consumer frozen to its
generating version was the staleness class this abolishes (it
stranded DepthDriver on a stale harness until a release and a
re-pin rescued it). Provenance replaces the pin's implicit
identity: every job reports the version it actually resolved,
in its log and its step summary, before its check runs, and a
job that cannot name its version fails at that step instead of
proving against an unnamed substrate.

The home form is the standing exception (issue #902): in the
harness's own tree the judge and the judged are the same
product, so its jobs install the checkout's own build instead
— no published copy stands between the tree and its verdict,
and the version report names the checkout's version and head.
What the published package proves is proved where the
published artifact is the subject: at release time and by the
release benchmarks, not by pull-request self-judgement.

Every run step is emitted as a literal block scalar
(``run: |``), never a plain scalar (issue #272): a plain scalar
is read under YAML's comment rule — a ` #` starts a comment and
silently truncates the value — so a step citing an issue would
reach the runner cut in half (the failure DepthDriver's issue
#906 found). The block-scalar discipline removes the shape.
The test suite pins the round-trip, including a step whose
text cites an issue.

The workflow fires on pull requests, on pushes to the
default branch, and on manual dispatch — one trigger
discipline (issue #1010), superseding issue #334's
job-guard form. The push trigger names the tree's default
branch, discovered at generation and stated in the
generated header, so a push to any other branch draws no
run at all: a pull request head draws exactly one run
set, the pull-request one. (Issue #334's form admitted
every push and let each plain job guard itself by ref, so
every push to a PR branch drew a second, all-skipped run
whose skipped check runs stood paired with the
pull-request run's real ones — the twin clusters a
name-grouped read could collapse into a false green,
issue #963's specimen.)
The pull-request trigger carries no branch filter, by
design: a stacked pull request — one based on another
pull request's branch — draws the full run set like any
other, a designed state the generated header names in the
open, not an absence. The jobs sort by kind, not by
guard: the diff-driven jobs (changelog, prove,
affected-tests) need a PR base ref, so they run on pull
requests and dispatch; the plain tree checks run on
every event the trigger admits. A direct push to the
default branch still lands checked — issue #334's hole
stays closed — because the push trigger admits it.

The affected-tests job (issues #844, #868) stands with the
diff-driven jobs on the same terms: its selection reads the
change set against the base ref, so it runs on PRs only —
beside manual dispatch in the published form.

The affected-tests job alone carries provisioning steps
(issue #907, :mod:`gameright.core.ciprovision`): it is the
one generated job that runs the tree's own test suites, so
it stands up the external programs the tree's deps
declarations name — the apt set and the pinned Godot
fetch, derived from the tree's aggregate by the caller —
between its version report and its run. The same
derivation installs the tree's own declared Python
requirements (issue #1435): where a requirements.txt
stands at the tree's root, the job installs it last
among the provisioning steps, immediately before the
run — the suites import what the file names, and the
gameright install cannot carry the tree's environment.
The other jobs
judge with the gameright install alone and need no
machine but the stock runner; this one's verdict is the
suites', and the suites shell out. In the published form
the provisioning steps stand down on the carry probe with
the fetch and the run: no provisioning for a run that
will not happen.

The published form's prove-subcommand jobs carry one more
step (issue #902, generalizing the affected-tests probe of
issue #897): a carry probe between the version report and
the job's own work, asking the installed build whether it
carries the job's prove subcommand at all. A prove command
enters the tree ahead of the release that carries it, and
the published form installs the latest published build —
so until that release publishes, an unprobed run step dies
on argument parsing, in seconds, on every PR. The
generator derives the probe from the job's own command, so
a subcommand wired as a job tomorrow carries its probe by
construction: the probe names the stand-down on the job's
face (the log, a warning annotation, the step summary) and
the steps the command's run needs stand down on its
output; the first run whose installed release carries the
command runs the check with no further change — the
surface activates with its release. Three shapes stand
outside the rule. The coupled form needs no probe: its
install is the tree itself, which carries the command by
construction. The home form needs none either: its install
is the checkout itself, on the same construction. And the
prove umbrella job carries none: its published step is
already paired with the tree-build fallback as second
judge (issue #502) — the stronger form of the same
discipline, in which a published build that cannot judge
changes judges instead of standing down.

The prove job alone carries a second step past its check
(issue #502): the registry-divergence fallback emitted by
:mod:`gameright.core.ciprove`. It is a dependent step, not an
independent one — it sits only when the published prove step
failed — and it is duration-classified in the step tests like
every other work step. The module docstring there carries
the design: what the fallback preserves of issue #392, and
the named registry states it reports.

A tree's declared form (issue #806, :mod:`gameright.core.ciform`)
varies the render. A coupled consumer's jobs carry the
coupling installs in place of the published install (the
setup prefix itself, in cisteps), and its diff-driven jobs
take the consumer's standing shape: the full checkout, the
base ref read directly, PR-only — and no registry-divergence
fallback, whose premise is a published judge; the coupled
form keeps no published-copy route, so there is no second
judge to fall back to. A tree that declares its guards
gates every plain job the registry names: the job checks
out at depth 2 (the gate's three-dot diff needs the merge
commit and its first parent), a gate step asks the tree's
guard tool whether the change touches the surface's
inputs, and a not-touched job runs a skip-verdict step —
a summary section, a warning annotation, and a companion
check run with the skipped conclusion — instead of the
check, so its green reads as a skip, not a pass; every
later step carries the gate's condition. The diff-driven
jobs are never gated: the changelog check is diff-scoped
by its own tooling, and the prove umbrella and
affected-test selection are themselves selections. Where
any job is gated the workflow carries a
concurrency block in the consumer's idiom — a PR's
superseded runs cancel, pushes to the default branch
never do — because gated jobs answer run for every
non-PR event the trigger admits, and the workflow's
shape around them is part of the form.

A tree may stand a size check's gate down in the same
ruleset (issue #1751: `gate: off` on the same three
entries). The declaration is the tree's configuration,
not a workflow edit: the generator reads it (cisetup's
read_gate_offs, on the baseline bases' subset-parse
terms) and wires the non-blocking form — a plain job
whose check stands down carries its check step as
continue-on-error under a comment naming the
declaration, so the check runs and its measurement
prints while its failure fails no run; the prove job
carries a comment naming the stood-down checks, the
umbrella itself reading the declaration at run time
and carrying a stood-down check's failure apart from
its tally. The checks' own verdicts read the same
declaration on every other surface (the standalone
commands, the baselines read), so the generated form
and the local form are one configuration read two ways,
and standing a gate back up is the declaration's flip:
the next regeneration wires the blocking form again.

A tree may declare a baseline base per baseline check in
its prove ruleset (issue #828: `baseline-base` on the
docs-size / file-cap / script-cap entries — the checks
that take --baseline-base, issue #472). The generator
emits the flag where a job runs such a check directly:
the file-cap and script-cap plain jobs carry their
check's declared ref, and — because a ref must resolve in
the job's checkout on pull requests and on pushes alike,
where no merge base stands of its own — those jobs check
out the full history when a base is declared, so the
declared ref (origin/main, say) resolves on every event
the job runs on; on a default-branch push the ref names
the pushed tree itself, so the base judgement stands
vacuously and the cap itself still runs. docs-size has
no job of its own: its declaration rides the prove job,
whose umbrella reads the ruleset's per-check declaration
itself — and where every baseline check present declares
one common ref, the prove job carries that ref as its
own --baseline-base flag as well, so the wiring stands
visible in the workflow.

The coupled form also stands each job on the install that
must run it (issue #826): a coupled install carries
exactly the toolsets the coupling declaration names, so a
surface whose check an unconsumed toolset registers earns
no job — the job would run a command its own install does
not carry, red from its first run without saying anything
about the tree, the deps shape (issue #361) on the toolset
axis. The surface is still detected and reported, and a
comment stands in the workflow where its job would have
stood; the published form, whose install carries every
toolset, wires every surface as it always has.

The classify form (issue #1734) scopes the checks
workflow's one suite-running job. Where the affected-tests
job stands, the workflow carries a `changes` job ahead of
it — the classify job of the harness's own hand-written
ci.yml (issue #1399), adopted into the generator: it diffs
the pull request against its base, classifies the changed
paths, and the affected-tests job's steps stand down
inside it when the change stands entirely in the
no-tests class (words and generated surfaces — the
affected derivation's declared default, mirrored in the
classify script the way the hand workflow mirrors it, so
a stale mirror can only over-run). The classification is
fail-safe by construction: a non-pull-request event, an
underivable or empty change set, or a change touching
the gating's own inputs stands every output true and the
full run stands — pushes to the default branch run
everything, the standing backstop. No trigger `paths:`
filter stands anywhere in the form: a workflow that
never starts starves its required checks, so the scoping
lives inside the run. And the gated job always runs
(issue #1416): a skipped job never satisfies a required
check, so the classification gates the job's steps, never
the job — a stood-down job's closing step reports the
sentence as its pass. The other jobs stand outside the
classification, each for its stated reason: the plain
jobs are the cheap gates and run always, the prove
umbrella is itself a selection, and the
generated-surfaces job's read is diff-scoped by its own
form (issue #1399, inside that job).
"""
from __future__ import annotations

from .ciform import GUARD_TOOL_REL, CiForm, CoupledForm, HomeForm, guard_name
from .ciprove import _prove_fallback_step
from .ciprovision import Provisioning, provisioning_head, provisioning_steps
from .cisteps import (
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

# Surface keys in job order, in the workflow and the report.
SURFACE_ORDER = (
    "changelog", "roadmap", "registry", "code-map", "showcase",
    "baselines",
    "contracts", "load-graph", "routes", "claims", "decisions",
    "gates", "tasks", "file-cap", "floor-check", "script-cap", "deps", "prove",
    "affected-tests", "workflows", "pr-sweep", "claims-sweep", "issue-sort",
)

# Surfaces detected and reported but deliberately given no job.
# deps (issue #361): `prove deps` proves a machine is set up for
# the tools, and a stock runner never is that machine, so a job
# would be red from its first run without saying anything about
# the tree. registry (issue #732): the registry surfaces are
# derived content, regenerated at landing by the landing
# machinery — a PR-time job taxing a change for the committed
# copies' freshness is the gate tax the landing regeneration
# abolishes. showcase (issue #736): the site is derived content,
# and a PR-time job judging the committed copy's freshness would
# tax every change for a render the landing regenerates anyway —
# freshness is the generated-surfaces job's read (issue
# 1307), not a job of its own.
# workflows (issue #738): the generated workflows are derived
# from the checks the tree carries, and a PR-time job judging
# their freshness would tax every check-set change for output
# the landing regenerates from the change's inputs. Each
# decision is named wherever it lands — in cisetup's report
# (DEPS_NOTE, SHOWCASE_NOTE) and in the generated workflow where
# the job would have stood (NO_JOB_COMMENTS).
# pr-sweep (issue #838): the sweep is not a check on this
# tree's changes at all — it is a scheduled actor over the
# repo's open PRs, and it stands in its own generated
# workflow (.github/workflows/gameright-pr-sweep.yml,
# rendered by cisetup beside this one), so no job for it
# stands here either.
# claims-sweep (issue #837): the same shape on the claims
# board — the sweep and its event handler are actors over
# the repo's issues, not checks on a change, and they
# stand in their own generated workflow
# (.github/workflows/gameright-claims-sweep.yml), so no
# job for them stands here either.
# issue-sort (issue #841): the same shape on the
# organization the rows check verifies — the sorter, its
# event handler and the router are actors over the repo's
# issues, not checks on a change, and they stand in their
# own generated workflow
# (.github/workflows/gameright-issue-sort.yml), so no
# job for them stands here either.
# baselines (issue #873): the prove size baselines are
# derived global state — each is a pure function of the
# landed tree's measurements and its recorded claims — so
# they are re-derived at commit time by the pre-commit
# hook, and
# PR-time checks judge a change against the base's
# baselines plus the change's own claims (the checks'
# --change-base form), never against a branch-banked copy.
# A PR-time job taxing a change for its branch copy's
# freshness would tax every landing's movement on every
# open branch — the churn this surface exists to end.
NO_JOB_SURFACES = ("deps", "registry", "showcase", "baselines", "workflows", "pr-sweep", "claims-sweep", "issue-sort")

# The comment the generated workflow carries where the deps
# job would have stood (the scoping, named in place).
DEPS_WORKFLOW_COMMENT = [
    "  # No deps job, deliberately (issue #361): `gameright prove deps`",
    "  # proves a machine is set up for the tools — the declared",
    "  # external programs actually installed, this tree's own",
    "  # deps.toml included (judged merged with the toolsets'",
    "  # declarations) — and a stock CI runner is never that",
    "  # machine, so the job would be red from its first run without",
    "  # saying anything about this tree. Run it on a set-up",
    "  # machine instead.",
]

# The comment the generated workflow carries where a registry
# job would have stood (the scoping, named in place).
REGISTRY_WORKFLOW_COMMENT = [
    "  # No registry job of its own (issue #732): the registry",
    "  # surfaces are derived from the command registry —",
    "  # generated/catalog.md committed, generated/mcp_tools.json an",
    "  # unversioned instance (issue #1747) materialized wherever it",
    "  # is read. They are regenerated at commit time by the",
    "  # pre-commit hook (`gameright setup hooks`), and their",
    "  # freshness is the generated-surfaces job's read (issue",
    "  # #1307): the one verify-only read renders every declared surface",
    "  # and fails a stale committed copy by name, so no second job",
    "  # stands here.",
]

# The comment the generated workflow carries where a showcase
# job would have stood (issue #736): no job of its own judges
# the site, because its freshness is the generated-surfaces
# job's read (issue #1307).
SHOWCASE_WORKFLOW_COMMENT = [
    "  # No showcase job of its own (issue #736): the site in site/ is",
    "  # generated by the tree's own tools/showcase.py from the registry",
    "  # catalog — an unversioned instance (issue #1747), materialized",
    "  # wherever it is read and regenerated by the pages workflow at",
    "  # deploy. The generated-surfaces job's read (issue #1307)",
    "  # renders it in a scratch tree and judges the render's settle,",
    "  # there being no committed copy to stale, so no second job",
    "  # stands here.",
]

# The comment the generated workflow carries where a
# workflows job would have stood (issue #738): no job of its
# own judges the generated workflows' freshness, because
# their committed copies are the generated-surfaces job's
# read (issue #1307) and a check-set change carries the
# generator's inputs, not its output.
WORKFLOWS_WORKFLOW_COMMENT = [
    "  # No workflows job of its own (issue #738): the generated",
    "  # workflows (.github/workflows/gameright.yml and the sweep",
    "  # workflows beside it) are derived from the checks this tree",
    "  # carries. They are regenerated at commit time by the",
    "  # pre-commit hook (`gameright setup hooks`), and their",
    "  # committed copies' freshness is the generated-surfaces job's",
    "  # read (issue #1307): the one verify-only read renders every",
    "  # declared surface and fails a stale copy by name, so no",
    "  # second job stands here; `gameright setup ci --check` is",
    "  # the drift read for the checks workflow itself.",
]

# The comment the generated workflow carries where a
# pr-sweep job would have stood (issue #838): no job
# sweeps here, because the sweep is a scheduled actor
# over the repo's open PRs, not a check on a change —
# it stands in its own generated workflow beside this
# one, on a schedule no commit message can suppress.
PR_SWEEP_WORKFLOW_COMMENT = [
    "  # No pr-sweep job, deliberately (issue #838): the PR-verification",
    "  # sweep (`gameright status pr-sweep`) is a scheduled actor over",
    "  # this repo's open pull requests, not a check on a change, so it",
    "  # stands in its own generated workflow",
    "  # (.github/workflows/gameright-pr-sweep.yml) on an hourly schedule",
    "  # and manual dispatch — triggers no commit message can suppress.",
]

# The comment the generated workflow carries where a
# claims-sweep job would have stood (issue #837): no job
# sweeps here, because the sweep and its event handler
# are actors over the repo's issues, not checks on a
# change — they stand in their own generated workflow
# beside this one.
CLAIMS_SWEEP_WORKFLOW_COMMENT = [
    "  # No claims-sweep job, deliberately (issue #837): the claims",
    "  # sweep (`gameright status claims-sweep`, with its event handler",
    "  # `gameright status claims-event`) is an actor over this repo's",
    "  # issues — it reconciles the claim board to the claims ledger —",
    "  # not a check on a change, so it stands in its own generated",
    "  # workflow (.github/workflows/gameright-claims-sweep.yml), on",
    "  # claim events and an hourly schedule.",
]

# The comment the generated workflow carries where an
# issue-sort job would have stood (issue #841): no job
# sorts here, because the sorter and its event handler
# are actors over the repo's issues, not checks on a
# change — they stand in their own generated workflow
# beside this one.
ISSUE_SORT_WORKFLOW_COMMENT = [
    "  # No issue-sort job, deliberately (issue #841): the issue",
    "  # sorter (`gameright status issue-sort`, with its event handler",
    "  # `gameright status issue-event`) is an actor over this repo's",
    "  # issues — it reconciles the row: label cache to the derivation",
    "  # records the rows check reads — not a check on a change, so it",
    "  # stands in its own generated workflow",
    "  # (.github/workflows/gameright-issue-sort.yml), on issue events",
    "  # and an hourly schedule.",
]

# The comment the generated workflow carries where a
# baselines job would have stood (issue #873): no job of
# its own judges the baselines' freshness, because PR-time
# checks judge the change against the base's copies and
# the committed copies are the generated-surfaces job's
# read (issue #1307).
BASELINES_WORKFLOW_COMMENT = [
    "  # No baselines job of its own (issue #873): a prove size",
    "  # baseline's decisions stand as append-only records under",
    "  # design/baseline-records/ and its JSON file is their generated",
    "  # fold (issue #1747) — unversioned, materialized wherever a",
    "  # reader stands — so no PR-time job taxes a change for a branch",
    "  # copy's freshness and no merge ever meets in the fold: the",
    "  # change is judged against the base's records plus its own",
    "  # claims (the checks' --change-base form). The baselines are",
    "  # re-derived at commit time by the pre-commit hook (`gameright",
    "  # setup hooks`), and the generated-surfaces job's read (issue",
    "  # #1307) renders the fold in a scratch tree and judges its",
    "  # settle.",
]

# Where each no-job surface's comment stands in the workflow.
NO_JOB_COMMENTS = {
    "deps": DEPS_WORKFLOW_COMMENT,
    "registry": REGISTRY_WORKFLOW_COMMENT,
    "showcase": SHOWCASE_WORKFLOW_COMMENT,
    "baselines": BASELINES_WORKFLOW_COMMENT,
    "workflows": WORKFLOWS_WORKFLOW_COMMENT,
    "pr-sweep": PR_SWEEP_WORKFLOW_COMMENT,
    "claims-sweep": CLAIMS_SWEEP_WORKFLOW_COMMENT,
    "issue-sort": ISSUE_SORT_WORKFLOW_COMMENT,
}


def _gate_off_comment(check: str) -> list[str]:
    """The comment a gate-off job carries (issue #1751):
    the scoping named in place, in the no-job comments'
    shape — the tree's declaration stands the check's
    gate down, the check still runs and reports, and the
    step's continue-on-error is the wiring of that
    declaration, so a reader of the workflow sees the
    configuration, not a job that mysteriously passes."""
    return [
        f"  # The {check} gate stands down by configuration (issue",
        "  # #1751): the tree's prove ruleset declares gate: off for",
        f"  # {check} (design/prove_rules.yaml), so the check below",
        "  # runs and reports in full — its measurement is the",
        "  # record — and its step is continue-on-error: its failure",
        "  # fails no run while the declaration stands. The check's",
        "  # own verdict reads the same declaration. Standing the",
        "  # gate back up is the declaration's flip (gate: on, or",
        "  # the entry removed); the next regeneration then wires",
        "  # the blocking form again.",
    ]


def _prove_gate_off_comment(checks: list[str]) -> list[str]:
    """The comment the prove job carries when the tree
    stands size gates down (issue #1751): the umbrella
    reads the declaration itself at run time — no flag
    rides its command — so the comment is the wiring's
    record in the workflow: which checks stand down, and
    what their failures mean while they do."""
    named = ", ".join(checks)
    return [
        "  # Size gates stood down by configuration (issue #1751):",
        "  # the tree's prove ruleset declares gate: off for",
        f"  # {named} (design/prove_rules.yaml). The umbrella",
        "  # below reads the declaration itself: a stood-down",
        "  # check still runs and reports in full, and its failure",
        "  # is carried apart from the run's tally — measured, not",
        "  # blocking — while the declaration stands. Standing a",
        "  # gate back up is the declaration's flip; the next",
        "  # regeneration then drops this comment.",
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


def _gated_job(
    job: str,
    step_name: str,
    command: str,
    form: CiForm,
    *,
    board_read: bool = False,
    full_history: bool = False,
    platform: str | None = None,
    gate_off: bool = False,
) -> list[str]:
    """A plain job under the tree's guard gate (issue #806).

    The job carries no event guard (issue #1010: the
    trigger admits only pull requests, default-branch
    pushes and dispatch, and every admitted event stands
    the job up); inside it the gate decides: the checkout
    stands at depth 2 for the gate's diff, the gate step
    reads the guard tool's verdict, the not-touched step
    reports the skip, and every later step (the setup
    prefix, the check) carries the gate's condition. A job
    whose check reads the board through `gh` (``board_read``)
    also carries issues: read and hands its verdict and
    check steps the run's token.
    """
    guard = guard_name(job)
    display = step_name.removeprefix("Check the ").removeprefix("Check ")
    lines = []
    if gate_off:
        lines += _gate_off_comment(job)
    lines += [
        f"  {job}:",
        *_runner_lines(platform),
    ]
    if board_read:
        lines += [
            "    # The check reads the board through `gh` — the",
            "    # cited issues' live states — so this job carries",
            "    # issues: read and hands its steps the run's token.",
            "    # checks: write is for the skip verdict's companion",
            "    # check run; a job-level block replaces the",
            "    # workflow's permissions, so contents: read is",
            "    # restated.",
            "    permissions:",
            "      contents: read",
            "      issues: read",
            "      checks: write",
        ]
    else:
        lines += [
            "    # checks: write is for the skip verdict's companion",
            "    # check run; a job-level block replaces the workflow's",
            "    # permissions, so contents: read is restated.",
            "    permissions:",
            "      contents: read",
            "      checks: write",
        ]
    lines += [
        "    steps:",
        *(
            [
                "      # Full history on purpose: this job's check",
                "      # judges its standing baseline against a declared",
                "      # baseline base (issue #828), so the ref must",
                "      # resolve in this checkout (the gate's three-dot",
                "      # diff stands on it as well).",
            ]
            if full_history
            else [
                "      # Depth 2 on purpose: the checks read the tree; the",
                "      # gate's three-dot diff needs the merge commit and",
                "      # its first parent, which depth 2 carries.",
            ]
        ),
        *_checkout_step(0 if full_history else 2),
        "      - id: gate",
        "        name: Is this surface touched by this change?",
        *_run_lines(_gate_script(guard)),
        "      - name: Surface not touched by this change",
        "        if: steps.gate.outputs.run == 'false'",
        "        env:",
        "          GH_TOKEN: ${{ github.token }}",
        *_run_lines(_skip_script(job, guard, display)),
        *_post_gate_steps(form),
    ]
    # The published form's carry probe (issue #902), under
    # the gate like every post-gate step: a job whose command
    # is a prove subcommand asks the installed build whether
    # it carries that subcommand, and the check below stands
    # only when the gate and the probe both release it. The
    # coupled form's install is the tree itself, which
    # carries the command by construction — no probe.
    subcommand = _prove_subcommand(command) if form is None else None
    if subcommand is not None:
        probe = _carry_step(job, subcommand)
        lines += [probe[0], GATE_IF, *probe[1:]]
    lines.append(f"      - name: {step_name}")
    if subcommand is not None:
        lines.append(
            "        if: steps.gate.outputs.run == 'true' && "
            f"steps.{_carry_step_id(subcommand)}.outputs.carried == 'true'"
        )
    else:
        lines.append(GATE_IF)
    if gate_off:
        lines.append("        continue-on-error: true")
    if board_read:
        lines += [
            "        env:",
            "          GH_TOKEN: ${{ github.token }}",
        ]
    lines += _run_lines(command)
    return lines


def _merge_base_loop(ref: str, spec_var: str) -> list[str]:
    # The deepen loop (issue #337): deepen the ref's fetch
    # and the head together, doubling, until the merge base
    # between the ref and HEAD is present and unchanged —
    # the loop, not a number, is the guarantee. `ref` is the
    # shell word naming the ref ($base for the PR's base
    # branch, a literal origin/<branch> for an extra branch
    # the fetch carries); `spec_var` names the shell variable
    # holding its refspec.
    return [
        "depth=32",
        'prev=""',
        "while true; do",
        f'  mb="$(git merge-base "{ref}" HEAD || true)"',
        '  if [ -n "$mb" ] && [ "$mb" = "$prev" ]; then',
        "    break",
        "  fi",
        '  if [ -z "$mb" ] && [ "$(git rev-parse --is-shallow-repository)" != "true" ]; then',
        f'    echo "No merge base between {ref} and HEAD even with full history." >&2',
        "    exit 1",
        "  fi",
        '  prev="$mb"',
        '  if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then',
        "    depth=$((depth * 2))",
        f'    git fetch --no-tags --deepen=$depth origin "${spec_var}"',
        '    git fetch --no-tags --deepen=$depth origin "+$HEAD_REF:refs/remotes/origin/pr-head"',
        "  fi",
        "done",
        f'echo "merge-base {ref}...HEAD = $prev"',
    ]


def _named_ref_branches(*refs: str | None) -> list[str]:
    """The branches a job's own ref arguments name, in
    argument order, deduplicated: a ref of the form
    origin/<branch> names a branch the job's fetch must
    carry alongside the base branch (issue #977). A ref of
    any other form names nothing a branch refspec can
    carry, and stands as it is."""
    branches: list[str] = []
    for ref in refs:
        if ref and ref.startswith("origin/"):
            branch = ref[len("origin/"):]
            if branch and branch not in branches:
                branches.append(branch)
    return branches


def _fetch_base_step(
    with_tags: bool, extra_branches: tuple[str, ...] = ()
) -> list[str]:
    # The diff-driven jobs' fetch (issue #337): the checkout is
    # shallow, so the step fetches the PR base branch at depth
    # 32 and deepens both sides, doubling, until the merge base
    # is present and unchanged — the loop, not a number, is the
    # guarantee. The changelog job also fetches the v* tags.
    #
    # The extra branches (issue #977): a job whose own command
    # names a further ref — the prove job's --change-base
    # origin/main is the standing case — fetches that branch
    # the same way, under its own deepen loop, so the ref the
    # command names resolves on every PR the job runs on.
    # Before this cure the fetch honoured only the base
    # branch, so on a stacked PR (a base that is not main)
    # origin/main was never fetched and the prove job failed
    # on the missing ref, not on the change it judged. The
    # extra fetch stands down when the PR's base is that
    # branch: the base fetch already carries it.
    script = [
        'base="origin/$BASE_BRANCH"',
        'spec="+refs/heads/$BASE_BRANCH:refs/remotes/origin/$BASE_BRANCH"',
        'git fetch --no-tags --depth=32 origin "$spec"',
    ]
    if with_tags:
        script.append(
            'git fetch --no-tags --depth=1 origin "+refs/tags/v*:refs/tags/v*"'
        )
    script += _merge_base_loop("$base", "spec")
    for branch in extra_branches:
        ref = f"origin/{branch}"
        script += [
            f'if [ "$base" != "{ref}" ]; then',
            f'  cspec="+refs/heads/{branch}:refs/remotes/origin/{branch}"',
            '  git fetch --no-tags --depth=32 origin "$cspec"',
            *("  " + line for line in _merge_base_loop(ref, "cspec")),
            "fi",
        ]
    return [
        "      - name: Fetch the base ref for the diff",
        "        env:",
        "          BASE_BRANCH: ${{ github.base_ref || github.event.repository.default_branch }}",
        "          HEAD_REF: ${{ github.ref }}",
        *_run_lines("\n".join(script)),
    ]


def _changelog_job(
    form: CiForm = None, platform: str | None = None
) -> list[str]:
    # The changelog-pr pattern, generalized: the check reads
    # the change set's diff against the fetched base ref.
    # The gate admits workflow_dispatch beside pull_request:
    # the watcher's re-trigger (issue #689) dispatches this
    # workflow against a reconciled head, and a job that
    # skips under dispatch leaves its required context
    # without a success the head can merge on. Under a
    # dispatch there is no base_ref; the base falls back to
    # the default branch, the base a reconciled head is
    # reconciled against.
    #
    # The coupled form (issue #806) takes the consumer's
    # standing shape instead: the full checkout (the check
    # is a genuine read of git history), the base ref read
    # directly from the PR, pull requests only — the coupled
    # consumer's carry judges correspondence on its own
    # terms, and no dispatch re-trigger stands in its form.
    if isinstance(form, CoupledForm):
        return [
            "  changelog:",
            "    if: github.event_name == 'pull_request'",
            "    # Full history on purpose: the check below is a",
            "    # three-dot diff against origin/<base ref> — a",
            "    # genuine read of git history, so this job keeps",
            "    # the full checkout.",
            *_job_setup_steps(form, full_history=True, platform=platform),
            "      - name: Check the change set's changelog entry",
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref }}",
            *_run_lines(
                'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
                'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
                '--base-ref "$BASE_REF"'
            ),
        ]
    return [
        "  changelog:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        *_job_setup_steps(form, platform=platform),
        *_fetch_base_step(with_tags=True),
        "      - name: Check the change set's changelog entry",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(
            'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
            '--base-ref "$BASE_REF"'
        ),
    ]


def _prove_job(
    form: CiForm = None,
    baseline_base: str | None = None,
    change_base: str | None = None,
    platform: str | None = None,
) -> list[str]:
    # The changelog job's shape: the umbrella is diff-driven,
    # so it reads the range against the fetched base ref. The
    # published prove step is continue-on-error with its
    # outcome named, so the registry-divergence fallback
    # (ciprove, issue #502) can sit as second judge when the
    # published build cannot judge the change set — the
    # failure itself stands on the run either way.
    #
    # The coupled form (issue #806) takes the consumer's
    # standing shape, like the changelog job's — and carries
    # no fallback: the fallback's premise is a published
    # judge that cannot judge the change set, and the
    # coupled form's judge is the coupled tree itself, with
    # no published-copy route for a second judge to take.
    # The home form (issue #902) keeps the published shape's
    # plumbing — the fetch, dispatch beside pull requests —
    # and carries no fallback either, for the same reason:
    # its judge is the checkout's own build, so there is no
    # published judge to fall back from, and its prove step
    # stands on its own verdict.
    if isinstance(form, CoupledForm):
        return [
            "  prove:",
            "    if: github.event_name == 'pull_request'",
            "    # Full history on purpose: the umbrella reads the",
            "    # change set as a three-dot range against",
            "    # origin/<base ref> — a genuine read of git",
            "    # history, so this job keeps the full checkout.",
            "    # No guard gate: the umbrella is itself the",
            "    # selection.",
            *_job_setup_steps(form, full_history=True, platform=platform),
            "      - name: Prove the change set under the tree's ruleset",
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref }}",
            *_run_lines(
                "gameright prove prove --root . "
                '--range "$BASE_REF...HEAD"'
                + (
                    f" --baseline-base {baseline_base}"
                    if baseline_base
                    else ""
                )
                + (f" --change-base {change_base}" if change_base else "")
            ),
        ]
    command = (
        "gameright prove prove --root . "
        '--range "$BASE_REF...HEAD"'
        + (f" --baseline-base {baseline_base}" if baseline_base else "")
        + (f" --change-base {change_base}" if change_base else "")
    )
    # The fetch carries the branches the prove command's own
    # ref arguments name (issue #977): the change base, and
    # the baseline base where one stands, are read by the
    # run, so the fetch makes them present beside the base
    # branch — on a stacked PR the base fetch alone leaves
    # them unfetched and the run fails on the missing ref.
    fetch = _fetch_base_step(
        with_tags=False,
        extra_branches=tuple(
            _named_ref_branches(change_base, baseline_base)
        ),
    )
    if isinstance(form, HomeForm):
        return [
            "  prove:",
            "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
            *_job_setup_steps(form, platform=platform),
            *fetch,
            "      - name: Prove the change set under the tree's ruleset",
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
            *_run_lines(command),
        ]
    return [
        "  prove:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        *_job_setup_steps(platform=platform),
        *fetch,
        "      - name: Prove the change set under the tree's ruleset",
        "        id: published_prove",
        "        continue-on-error: true",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(command),
        *_prove_fallback_step(platform),
    ]


def _prove_subcommand(command: str) -> str | None:
    """The prove subcommand a job's command invokes, or
    None: the generator derives a published-form job's
    carry probe from the job's own command (issue #902),
    so the probe a job carries is a function of the command
    it runs, never a per-job wiring. Only the command's
    head matters — its tree arguments (and a declared
    baseline base appended to them) ride after the
    subcommand.
    """
    words = command.split()
    if len(words) >= 3 and words[0] == "gameright" and words[1] == "prove":
        return words[2]
    return None


def _carry_step_id(subcommand: str) -> str:
    """The carry probe step's id for a subcommand: the
    output the job's later steps stand down on."""
    return f"{subcommand.replace('-', '_')}_carry"


def _carried_if(subcommand: str) -> str:
    """The condition a step carries when it stands only
    when the carry probe found the job's subcommand in the
    installed build."""
    return (
        f"        if: steps.{_carry_step_id(subcommand)}"
        ".outputs.carried == 'true'"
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


# The classify script the changes job runs (issue #1734):
# the harness's own ci.yml classifier (issue #1399),
# generalized to the one class the generated set gates —
# the derivation's declared defaults (its full triggers
# and its no-tests classes) mirrored as data, the hand
# workflow's own discipline: a change to a tree's
# declaration of them is itself a full trigger, so a
# stale mirror can only over-run, never under-run.
_CLASSIFY_SCRIPT = r"""import fnmatch
import os
import subprocess
import sys


def emit(name, value):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
        fh.write(f"{name}={value}\n")


def summarize(lines):
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


def all_on(reason):
    emit("tests", "true")
    summarize([
        "## Change set: the full run stands",
        "",
        reason,
        "",
        "The gated job runs in full (issue #1734: the "
        "classification scopes pull requests only; the "
        "push-to-default-branch full run is the standing "
        "backstop).",
    ])
    print(reason)


event = os.environ.get("EVENT_NAME", "")
base_ref = os.environ.get("BASE_REF", "")
if event != "pull_request" or not base_ref:
    all_on(
        f"The event is {event or 'unnamed'}, not a pull "
        "request: there is no base to scope against."
    )
    sys.exit(0)

proc = subprocess.run(
    ["git", "diff", "--name-only", f"origin/{base_ref}...HEAD"],
    capture_output=True, text=True,
)
changed = [line for line in proc.stdout.splitlines() if line]
if proc.returncode != 0 or not changed:
    all_on(
        "The change set could not be derived, or names "
        "nothing: the run stands full rather than scoped "
        "on a guess."
    )
    sys.exit(0)

# A change to the gating's own inputs — the workflows
# themselves, the build declarations the derivation
# reads, the derivation's own declaration — forces
# everything on: the derivation cannot judge its own
# change, so the full run stands. The lists mirror the
# derivation's declared defaults (gameright prove
# affected-tests' full triggers and no-tests classes,
# read through its matching: a trailing slash is a
# prefix, a star is a glob, anything else is exact).
FULL_TRIGGERS = (
    ".github/workflows/", "pyproject.toml", "setup.cfg",
    "design/affected.yaml",
)
NO_TESTS = ("docs/", "*.md", "changelog/", ".gitignore", "LICENSE", "design/baseline-records/", "design/*-baseline.json", "generated/")


def matches(path, pattern):
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if "*" in pattern:
        return fnmatch.fnmatch(path, pattern)
    return path == pattern


full = any(
    matches(p, pattern) for p in changed for pattern in FULL_TRIGGERS
)
tests = full or not all(
    any(matches(p, pattern) for pattern in NO_TESTS) for p in changed
)
emit("tests", "true" if tests else "false")

lines = [
    "## Change set: classification (issue #1734)",
    "",
    f"{len(changed)} changed path(s) against "
    f"`origin/{base_ref}`"
    + ("; a full trigger stands among them." if full else "."),
    "",
    "- affected-tests: **"
    + ("runs" if tests else "STOOD DOWN")
    + "** — it runs the suites the change's selection "
    "names; the change "
    + (
        "carries paths outside the no-tests class (words "
        "and generated surfaces), so the selection runs."
        if tests
        else "stands entirely in the no-tests class "
        "(words and generated surfaces: docs, markdown, "
        "the changelog pool, repo meta), so no suite "
        "judges it and the job's steps stand down "
        "inside it."
    ),
    "",
    "A stood-down job still runs and reports: its steps "
    "stand down inside it and its closing step reports "
    "the stood-down sentence as its pass, so a required "
    "context is never left skipped (issue #1416).",
]
summarize(lines)
print("\n".join(lines))"""


# The header lines a workflow carrying the classify form
# carries: the form, stated in place.
CLASSIFY_HEADER = [
    "#",
    "# This workflow carries the classify form (issue #1734):",
    "# a `changes` job diffs each pull request against its",
    "# base and classifies the changed paths, and the",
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


def _changes_job(platform: str | None = None) -> list[str]:
    """The changes job (issue #1734): the classifier the
    class-gated job needs. It installs nothing and judges
    nothing — it reads the pull request's diff with the
    runner's own Python, the hand workflow's shape — so
    its steps stand outside the setup-prefix chain the
    check jobs carry. Its one output is the tests class:
    the affected-tests job's steps stand down inside it
    when the class is false.
    """
    return [
        "  changes:",
        "    name: Classify the change set",
        *_runner_lines(platform),
        "    outputs:",
        "      tests: ${{ steps.classify.outputs.tests }}",
        "    steps:",
        *_checkout_step(0),
        "      - name: Classify the changed paths",
        "        id: classify",
        "        env:",
        "          EVENT_NAME: ${{ github.event_name }}",
        "          BASE_REF: ${{ github.base_ref }}",
        *_run_lines(f"python3 - <<'PYEOF'\n{_CLASSIFY_SCRIPT}\nPYEOF"),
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


def _affected_tests_job(
    form: CiForm = None,
    provisioning: Provisioning | None = None,
    platform: str | None = None,
) -> list[str]:
    # The prove job's shape, for the selection command
    # (issues #844, #868): the selection is diff-driven, so
    # the job reads the change set against the base ref and
    # runs the tests the selection names. The command takes
    # the base as a single ref — its own read diffs
    # {base}...HEAD — so the step names the fetched base
    # the prove job's shape already stands on. No second
    # step past the run: the registry-divergence fallback's
    # premise is the umbrella's published judge, and this
    # job's verdict is the test run itself.
    #
    # The provisioning (issue #907, ciprovision): the
    # caller derives it from the tree's deps aggregate and
    # hands it in; the steps stand between the version
    # report and the run — the head (the apt cache's key
    # step) ahead of the fetch, the installs between the
    # fetch and the run, in the step-ordering discipline's
    # duration order. No provisioning derived — a tree
    # whose declarations name nothing a stock runner lacks
    # — and the job stands exactly as it stood before.
    #
    # The coupled form (issue #806) takes the consumer's
    # standing shape, like the prove job's: the full
    # checkout (the selection's diff is a genuine read of
    # git history), the base ref read directly, pull
    # requests only.
    provision = provisioning is not None and provisioning.steps_stand
    if isinstance(form, CoupledForm):
        return [
            "  affected-tests:",
            "    if: github.event_name == 'pull_request'",
            "    # Full history on purpose: the selection reads",
            "    # the change set as a three-dot diff against",
            "    # origin/<base ref> — a genuine read of git",
            "    # history, so this job keeps the full checkout.",
            "    # No guard gate: the selection is itself the",
            "    # selection. The classify gate (issue #1734)",
            "    # stands on the job's steps instead: the job",
            "    # always runs, and its steps stand down inside",
            "    # it when the changes job's class is false.",
            "    needs: changes",
            *_classified_setup_steps(
                form, full_history=True, platform=platform
            ),
            *(provisioning_head(provisioning, CLASSIFY_IF) if provision else []),
            *(provisioning_steps(provisioning, CLASSIFY_IF) if provision else []),
            "      - name: Run the affected tests",
            CLASSIFY_IF,
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref }}",
            *_run_lines(
                "gameright prove affected-tests --root . "
                '--base "$BASE_REF" --pr --run'
            ),
            *_classified_down_step(),
        ]
    if isinstance(form, HomeForm):
        # The home form (issue #902): the published shape's
        # plumbing, and no carry probe — the checkout's own
        # build carries the selection command by
        # construction. The classify gate (issue #1734) is
        # the one condition its steps carry: the job always
        # runs, and the fetch and the run stand down inside
        # it on the changes job's verdict.
        fetch = _fetch_base_step(with_tags=False)
        fetch = [fetch[0], CLASSIFY_IF, *fetch[1:]]
        return [
            "  affected-tests:",
            "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
            "    needs: changes",
            *_classified_setup_steps(form, platform=platform),
            *(provisioning_head(provisioning, CLASSIFY_IF) if provision else []),
            *fetch,
            *(provisioning_steps(provisioning, CLASSIFY_IF) if provision else []),
            "      - name: Run the affected tests",
            CLASSIFY_IF,
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
            *_run_lines(
                "gameright prove affected-tests --root . "
                '--base "$BASE_REF" --pr --run'
            ),
            *_classified_down_step(),
        ]
    # The published form carries the generated carry probe
    # (issue #902, _carry_step): the fetch and the run stand
    # down on its verdict, so a build without the command
    # ends the job at the probe's named stand-down instead
    # of at the run's argument parsing. The coupled form
    # above needs no probe: its install is the tree itself,
    # which carries the command by construction. The
    # provisioning steps stand down on the probe with the
    # fetch: no provisioning for a run that will not happen.
    # The classify gate (issue #1734) stands over the whole
    # job beside the probe: every step after the header
    # carries the class condition, the post-probe steps
    # carry both, and the closing step reports the
    # classification's stand-down when the class is false —
    # on a stood-down class the probe never runs, so the
    # report is the class's alone.
    carried = _carried_if("affected-tests")
    fetch = _fetch_base_step(with_tags=False)
    fetch = [fetch[0], _CLASSIFY_CARRIED_IF, *fetch[1:]]
    setup = _classified_setup_steps(platform=platform)
    probe = _carry_step("affected-tests", "affected-tests")
    probe = [probe[0], CLASSIFY_IF, *probe[1:]]
    return [
        "  affected-tests:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        "    needs: changes",
        *setup,
        *probe,
        *(provisioning_head(provisioning, _CLASSIFY_CARRIED_IF) if provision else []),
        *fetch,
        *(provisioning_steps(provisioning, _CLASSIFY_CARRIED_IF) if provision else []),
        "      - name: Run the affected tests",
        _CLASSIFY_CARRIED_IF,
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(
            "gameright prove affected-tests --root . "
            '--base "$BASE_REF" --pr --run'
        ),
        *_classified_down_step(),
    ]


# The plain jobs: surface key -> (job, step name, command,
# board read). A board-read job's check reads the board
# through `gh` — the roadmap check, whose derivation reads
# the cited issues' live states — which matters only in the
# gated shape, where the job carries its own permissions
# and token; the plain shape's stored-basis read needs
# neither, and stands as it always has.
_PLAIN_JOBS = {
    "roadmap": (
        "roadmap", "Check the roadmap",
        "gameright doc roadmap check --root .", True,
    ),
    "code-map": (
        "code-map", "Check the code map",
        "gameright doc code-map check --root .", False,
    ),
    "contracts": (
        "contracts", "Check the CLI contracts",
        "gameright prove contracts", False,
    ),
    "load-graph": (
        "load-graph", "Check the routing graph",
        "gameright prove load-graph --root .", False,
    ),
    "routes": (
        "routes", "Check the route files against their declaration",
        "gameright setup starter --check --root .", False,
    ),
    "claims": (
        "claims", "Check the claims",
        "gameright status claims-check --root .", False,
    ),
    "decisions": (
        "decisions", "Check the decisions register",
        "gameright status decisions-check --root .", False,
    ),
    "gates": (
        "gates", "Check the gates registry",
        "gameright status gates-check --root .", False,
    ),
    "tasks": (
        "tasks", "Check the task files",
        "gameright doc task check --root .", False,
    ),
    "file-cap": (
        "file-cap", "Check the file caps",
        "gameright prove file-cap --root .", False,
    ),
    "floor-check": (
        "floor-check", "Check the language-version floors",
        "gameright prove floor-check --root .", False,
    ),
    "script-cap": (
        "script-cap", "Check the script caps",
        "gameright prove script-cap --root .", False,
    ),
}


# The package whose registry carries each job surface's
# check command — the toolset a coupled consumer's install
# must carry for the surface's job to run its command at
# all (issue #826). Core's own surfaces stand on
# gameright-core, the partner's core dist; the doc, prove
# and godot toolsets are optional consumptions, and a
# coupling declaration names exactly the ones the tree
# takes. The map binds only the coupled form's wiring: the
# published form's install carries every toolset.
SURFACE_TOOLSETS = {
    "changelog": "gameright-core",
    "roadmap": "gameright-doc",
    "code-map": "gameright-doc",
    "contracts": "gameright-prove",
    "load-graph": "gameright-prove",
    "routes": "gameright-core",
    "claims": "gameright-core",
    "decisions": "gameright-core",
    "gates": "gameright-core",
    "tasks": "gameright-doc",
    "file-cap": "gameright-prove",
    "floor-check": "gameright-prove",
    "script-cap": "gameright-godot",
    "prove": "gameright-prove",
    "affected-tests": "gameright-prove",
}


def surface_command(key: str) -> str:
    """The command a job surface's job runs, without its
    tree arguments — the stated form the generation-time
    words name. The plain jobs carry theirs in _PLAIN_JOBS;
    the diff-driven jobs name theirs here."""
    if key in _PLAIN_JOBS:
        return _PLAIN_JOBS[key][2].partition(" --")[0]
    if key == "changelog":
        return "gameright doc changelog check"
    if key == "affected-tests":
        return "gameright prove affected-tests"
    return "gameright prove prove"


def unwired_surfaces(
    surfaces: list[str], form: CiForm
) -> list[str]:
    """The job surfaces among ``surfaces`` the coupled form
    does not wire, in workflow order (issue #826).

    A coupled consumer's install carries exactly the
    toolsets its coupling declaration names, so a job whose
    check an unconsumed toolset registers would run a
    command its own install does not carry — red from its
    first run, saying nothing about the tree (the deps
    shape, issue #361, on the toolset axis). Such a surface
    is detected and reported, and a comment stands in the
    workflow where its job would have stood, but no job is
    wired. The published and home forms wire every surface:
    their installs carry every toolset.
    """
    if not isinstance(form, CoupledForm):
        return []
    return [
        key
        for key in SURFACE_ORDER
        if key in surfaces
        and key in SURFACE_TOOLSETS
        and SURFACE_TOOLSETS[key] not in form.packages
    ]


def _unwired_comment(key: str) -> list[str]:
    """The comment the generated workflow carries where an
    unwired surface's job would have stood (issue #826):
    the scoping, named in place, in the no-job comments'
    shape."""
    package = SURFACE_TOOLSETS[key]
    return [
        f"  # No {key} job, deliberately (issue #826): the tree carries",
        f"  # the {key} surface, but its check (`{surface_command(key)}`)",
        f"  # is registered by the {package} toolset, which this tree's",
        "  # coupling declaration does not consume — the job's own",
        "  # install would not carry the command, so the job would be",
        "  # red from its first run without saying anything about this",
        "  # tree. The job is wired when the declaration consumes",
        f"  # {package}.",
    ]


def gated_surfaces(
    surfaces: list[str],
    guards: frozenset[str],
    form: CiForm = None,
) -> list[str]:
    """The plain surfaces among ``surfaces`` the guard
    registry gates, in workflow order: a surface is gated
    when it is a plain job and the registry names its guard.
    The diff-driven jobs and the jobless surfaces are never
    gated (the module docstring tells why). An unwired
    surface (issue #826) has no job to gate, so it never
    stands here.
    """
    unwired = unwired_surfaces(surfaces, form)
    return [
        key
        for key in SURFACE_ORDER
        if key in surfaces
        and key in _PLAIN_JOBS
        and key not in unwired
        and guard_name(key) in guards
    ]


# The header lines the harness's own tree's workflow
# carries: the form, stated in place, on the coupled
# header's terms.
HOME_HEADER = [
    "#",
    "# This tree is the harness's own (it carries the harness",
    "# source in packages/): every job installs gameright from",
    "# the checkout itself, so the checks judge the tree with",
    "# the tree's own build — new commands exist the moment they",
    "# are built, and the rules applied are the tree's rules",
    "# (issue #902). No job installs a published copy: the",
    "# published package is proved at release time and by the",
    "# release benchmarks, not by pull-request self-judgement.",
    "# The version each job reports is the checkout's, with",
    "# its head.",
]

# The header lines a coupled consumer's workflow carries:
# the form, stated in place, so the render names the
# decisions it carries instead of reverting them silently.
COUPLED_HEADER = [
    "#",
    "# This tree is a coupled consumer (coupling.toml): every job",
    "# checks the declared partner out beside the tree and installs",
    "# its toolsets editable from that checkout, so the checks judge",
    "# with the partner's live main — the same tree a coupled",
    "# workstation judges with — and no job installs a published",
    "# copy (issue #806). The version each job reports is the",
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


def render_workflow(
    surfaces: list[str],
    version: str,
    form: CiForm = None,
    guards: frozenset[str] = frozenset(),
    baseline_bases: dict[str, str] | None = None,
    change_bases: dict[str, str] | None = None,
    provisioning: Provisioning | None = None,
    platform: str | None = None,
    default_branch: str = "main",
    verify: bool = False,
    gate_offs: frozenset[str] | None = None,
) -> str:
    """The workflow text for a surface set, as `version` generates it.

    The version names the generator in the header comment only:
    the jobs the workflow runs install the latest published
    gameright at run time (issue #392), never this version —
    or, in a coupled consumer's form (issue #806), the coupled
    tree the tree's coupling declaration names, whose version
    the jobs report from its core dist — or, in the home form
    (issue #902), the checkout's own build, whose version and
    head the jobs report. The provisioning is the caller's
    derivation from the tree's deps aggregate (issue #907),
    handed in like the baseline bases: it shapes only the
    affected-tests job, the one job that runs the tree's
    own suites. The platform is the tree's recorded platform
    (issue #946), handed in the same way: every job's runner
    stated form follows it, and a tree recording none
    generates the Linux form it generated before the fact
    existed. The default branch is the caller's discovery
    for the tree (issue #1010, cisetup's
    ``discover_default_branch``), handed in the same way:
    the push trigger names it, and a caller handing none in
    generates the standing ``main`` form. ``verify`` is the
    caller's word that the tree carries a surface with a
    render (issue #1307): the generated-surfaces job, the
    one verify-only read over every declared surface,
    stands after the per-surface jobs. ``gate_offs`` is
    the caller's read of the tree's gate declarations
    (issue #1751, cisetup's read_gate_offs): the size
    checks the tree's prove ruleset stands down as gates.
    A stood-down check's plain job carries its step as
    continue-on-error under the declaration's comment,
    and the prove job carries a comment naming the
    stood-down checks the umbrella will carry apart —
    the umbrella reads the declaration itself at run
    time, so no flag rides its command.
    """
    gated = gated_surfaces(surfaces, guards, form)
    unwired = unwired_surfaces(surfaces, form)
    # The classify form (issue #1734) stands where the
    # suite-running job stands: a tree whose affected-tests
    # surface earns no job (unwired in the coupled form)
    # has nothing for the classification to gate, and no
    # changes job stands.
    classified = (
        "affected-tests" in surfaces and "affected-tests" not in unwired
    )
    lines = [
        f"# Generated by `gameright setup ci` (gameright {version}): the checks",
        "# this tree carries, wired for GitHub Actions. Generated once, owned",
        "# thereafter — edit freely. `gameright setup ci --check` reports the",
        "# drift from a fresh generation; `--force` regenerates it.",
    ]
    if isinstance(form, CoupledForm):
        lines += COUPLED_HEADER
    if isinstance(form, HomeForm):
        lines += HOME_HEADER
    if gated:
        lines += GUARDED_HEADER
    if classified:
        lines += CLASSIFY_HEADER
    lines += [
        "#",
        "# Trigger discipline (issue #1010): the pull_request",
        "# trigger names no branch filter, so a stacked pull",
        "# request (one based on another pull request's branch)",
        "# draws the full run set by design; the push trigger",
        f"# names this tree's default branch ({default_branch}),",
        "# discovered when this file was generated, so a push",
        "# to any other branch draws no run here and a pull",
        "# request head draws exactly one run set. Regenerate",
        "# (`gameright setup ci --force`) if the default branch",
        "# is renamed.",
        "name: GameRight checks",
        "",
        # One trigger discipline (issue #1010): the trigger
        # alone decides which events draw runs — pull
        # requests unfiltered, push filtered to the default
        # branch the caller discovered — and no job carries
        # an event guard, so no admitted event manufactures
        # a duplicate or an all-skipped twin run.
        "on:",
        "  pull_request:",
        "  push:",
        f"    branches: [{default_branch}]",
        "  workflow_dispatch:",
        "",
    ]
    if gated:
        lines += CONCURRENCY_BLOCK
    lines += [
        "permissions:",
        "  contents: read",
        "",
        "jobs:",
    ]
    if classified:
        # The changes job stands ahead of the jobs it
        # gates (issue #1734): the classification is the
        # workflow's first act, and the gated job names it
        # in its needs.
        lines += _changes_job(platform)
        lines.append("")
    for key in SURFACE_ORDER:
        if key not in surfaces:
            continue
        if key in NO_JOB_SURFACES:
            lines += NO_JOB_COMMENTS[key]
        elif key in unwired:
            lines += _unwired_comment(key)
        elif key == "changelog":
            lines += _changelog_job(form, platform)
        elif key == "prove":
            off_here = [
                check
                for check in BASELINE_BASE_CHECKS
                if check in (gate_offs or frozenset())
            ]
            if off_here:
                lines += _prove_gate_off_comment(off_here)
            lines += _prove_job(
                form,
                _common_baseline_base(baseline_bases, surfaces),
                _common_change_base(change_bases, surfaces),
                platform,
            )
        elif key == "affected-tests":
            lines += _affected_tests_job(form, provisioning, platform)
        else:
            job, step_name, command, board_read = _PLAIN_JOBS[key]
            base = (
                (baseline_bases or {}).get(key)
                if key in _PLAIN_BASELINE_CHECKS
                else None
            )
            change = (
                (change_bases or {}).get(key)
                if key in _PLAIN_BASELINE_CHECKS
                else None
            )
            if base:
                command = f"{command} --baseline-base {base}"
            if change:
                command = f"{command} --change-base {change}"
            lines += _plain_job(
                job,
                step_name,
                command,
                form,
                guards,
                board_read=board_read,
                full_history=bool(base or change),
                platform=platform,
                gate_off=key in (gate_offs or frozenset()),
            )
        lines.append("")
    if verify:
        # The generated-surfaces job stands after the
        # per-surface jobs (issue #1307): the one
        # verify-only read over every declared surface, in
        # place of a job per generated surface — the
        # NO_JOB comments above name it.
        lines += _generated_job(form, platform=platform)
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"
