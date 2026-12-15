"""The checks-workflow text ``gameright setup ci`` generates.

The rendering half of :mod:`gameright.core.cisetup`: the detected
surfaces in, the checks workflow's text out. Detection, the write
discipline, and the auto-render pair live in cisetup; what a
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

Every run step is emitted as a literal block scalar
(``run: |``), never a plain scalar (issue #272): a plain scalar
is read under YAML's comment rule — a ` #` starts a comment and
silently truncates the value — so a step citing an issue would
reach the runner cut in half (the failure DepthDriver's issue
#906 found). The block-scalar discipline removes the shape.
The test suite pins the round-trip, including a step whose
text cites an issue.

The workflow fires on pull_request, push, and manual dispatch
(issue #334): a direct push to the default branch would
otherwise land with no checks at all — the hole the audit
found in this repo's own hand-written CI. The jobs sort by
guard: the diff-driven jobs (changelog, prove) need a PR base
ref, so they run on pull_request only; the plain tree checks
carry the auto-render workflow's default-branch guard, so a
default-branch push runs them while a PR-branch push —
already covered by the pull_request runs — does not pay twice.

The prove job alone carries a second step past its check
(issue #502): the registry-divergence fallback emitted by
:mod:`gameright.core.ciprove`. It is a dependent step, not an
independent one — it sits only when the published prove step
failed — and it is duration-classified in the step tests like
every other work step. The module docstring there carries
the design: what the fallback preserves of issue #392, and
the named registry states it reports.
"""
from __future__ import annotations

from .ciprove import _prove_fallback_step
from .cisteps import _job_setup_steps, _run_lines

# Surface keys in job order, in the workflow and the report.
SURFACE_ORDER = (
    "changelog", "roadmap", "registry", "code-map", "showcase",
    "benchmark-summaries",
    "contracts", "load-graph", "routes", "claims", "decisions",
    "gates", "tasks", "file-cap", "script-cap", "deps", "prove",
    "workflows",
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
# freshness is the auto-render's office, not a check's.
# benchmark-summaries (issue #739): the summaries are derived
# from the benchmark rows, and a PR-time job judging their
# freshness would tax every measurement batch for a render the
# landing regenerates anyway — batch PRs carry rows only.
# workflows (issue #738): the generated workflows are derived
# from the checks the tree carries, and a PR-time job judging
# their freshness would tax every check-set change for output
# the landing regenerates from the change's inputs. Each
# decision is named wherever it lands — in cisetup's report
# (DEPS_NOTE, SHOWCASE_NOTE) and in the generated workflow where
# the job would have stood (NO_JOB_COMMENTS).
NO_JOB_SURFACES = ("deps", "registry", "showcase", "benchmark-summaries", "workflows")

# The comment the generated workflow carries where the deps
# job would have stood (the scoping, named in place).
DEPS_WORKFLOW_COMMENT = [
    "  # No deps job, deliberately (issue #361): `gameright prove deps`",
    "  # proves a machine is set up for the tools — the declared external",
    "  # programs actually installed — and a stock CI runner is never that",
    "  # machine, so the job would be red from its first run without saying",
    "  # anything about this tree. Run it on a set-up machine instead.",
]

# The comment the generated workflow carries where a registry
# job would have stood (the scoping, named in place).
REGISTRY_WORKFLOW_COMMENT = [
    "  # No registry job, deliberately (issue #732): the registry",
    "  # surfaces (generated/catalog.md, generated/mcp_tools.json) are",
    "  # derived from the command registry, so no PR-time job taxes a",
    "  # change for the committed copies' freshness. The landing",
    "  # machinery regenerates them from the landed tree's own code",
    "  # (the auto-render, the watcher's reconcile act) and verifies",
    "  # the regeneration clean on the landed tree.",
]

# The comment the generated workflow carries where a showcase
# job would have stood (issue #736): no job judges the site,
# because no PR-time read should tax a change for the freshness
# of a copy the landing regenerates.
SHOWCASE_WORKFLOW_COMMENT = [
    "  # No showcase job, deliberately (issue #736): the site in site/ is",
    "  # generated by the tree's own tools/showcase.py from the registry",
    "  # catalog, and its freshness is the landing regeneration's office —",
    "  # the auto-render re-renders it on the default branch, and the",
    "  # deploy verifies the regeneration — so no PR-time job taxes a",
    "  # change for the committed copy's freshness.",
]

# The comment the generated workflow carries where a
# benchmark-summaries job would have stood (issue #739): no
# job judges the summaries, because no PR-time read should
# tax a measurement batch for the freshness of a copy the
# landing regenerates from the landed rows.
BENCHMARK_SUMMARIES_WORKFLOW_COMMENT = [
    "  # No benchmark-summaries job, deliberately (issue #739): the",
    "  # summaries in benchmarks/results/ are derived from the rows",
    "  # files beside them by the tree's own benchmark recorders, so",
    "  # no PR-time job taxes a measurement batch for the committed",
    "  # copies' freshness — batch PRs carry rows only. The landing",
    "  # machinery regenerates the summaries from the landed rows",
    "  # (the auto-render, the watcher's reconcile act) and verifies",
    "  # the regeneration clean on the landed tree.",
]

# The comment the generated workflow carries where a
# workflows job would have stood (issue #738): no job judges
# the generated pair's freshness, because no PR-time read
# should tax a check-set change for output the landing
# regenerates from the change's inputs.
WORKFLOWS_WORKFLOW_COMMENT = [
    "  # No workflows job, deliberately (issue #738): the generated",
    "  # workflows (.github/workflows/gameright.yml and the auto-render",
    "  # workflow beside it) are derived from the checks this tree",
    "  # carries, so no PR-time job taxes a change for the committed",
    "  # copies' freshness — a check-set change carries the generator's",
    "  # inputs, not its output. The landing machinery regenerates",
    "  # the pair from the landed tree's own generator (the auto-render,",
    "  # the watcher's reconcile act) and verifies the regeneration",
    "  # clean on the landed tree; `gameright setup ci --check` is",
    "  # the drift read there.",
]

# Where each no-job surface's comment stands in the workflow.
NO_JOB_COMMENTS = {
    "deps": DEPS_WORKFLOW_COMMENT,
    "registry": REGISTRY_WORKFLOW_COMMENT,
    "showcase": SHOWCASE_WORKFLOW_COMMENT,
    "benchmark-summaries": BENCHMARK_SUMMARIES_WORKFLOW_COMMENT,
    "workflows": WORKFLOWS_WORKFLOW_COMMENT,
}


def _plain_job(job: str, step_name: str, command: str) -> list[str]:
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
        *_job_setup_steps(),
        f"      - name: {step_name}",
        *_run_lines(command),
    ]


def _fetch_base_step(with_tags: bool) -> list[str]:
    # The diff-driven jobs' fetch (issue #337): the checkout is
    # shallow, so the step fetches the PR base branch at depth
    # 32 and deepens both sides, doubling, until the merge base
    # is present and unchanged — the loop, not a number, is the
    # guarantee. The changelog job also fetches the v* tags.
    script = [
        'base="origin/$BASE_BRANCH"',
        'spec="+refs/heads/$BASE_BRANCH:refs/remotes/origin/$BASE_BRANCH"',
        'git fetch --no-tags --depth=32 origin "$spec"',
    ]
    if with_tags:
        script.append(
            'git fetch --no-tags --depth=1 origin "+refs/tags/v*:refs/tags/v*"'
        )
    script += [
        "depth=32",
        'prev=""',
        "while true; do",
        '  mb="$(git merge-base "$base" HEAD || true)"',
        '  if [ -n "$mb" ] && [ "$mb" = "$prev" ]; then',
        "    break",
        "  fi",
        '  if [ -z "$mb" ] && [ "$(git rev-parse --is-shallow-repository)" != "true" ]; then',
        '    echo "No merge base between $base and HEAD even with full history." >&2',
        "    exit 1",
        "  fi",
        '  prev="$mb"',
        '  if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then',
        "    depth=$((depth * 2))",
        '    git fetch --no-tags --deepen=$depth origin "$spec"',
        '    git fetch --no-tags --deepen=$depth origin "+$HEAD_REF:refs/remotes/origin/pr-head"',
        "  fi",
        "done",
        'echo "merge-base $base...HEAD = $prev"',
    ]
    return [
        "      - name: Fetch the base ref for the diff",
        "        env:",
        "          BASE_BRANCH: ${{ github.base_ref || github.event.repository.default_branch }}",
        "          HEAD_REF: ${{ github.ref }}",
        *_run_lines("\n".join(script)),
    ]


def _changelog_job() -> list[str]:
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
    return [
        "  changelog:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        *_job_setup_steps(),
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


def _prove_job() -> list[str]:
    # The changelog job's shape: the umbrella is diff-driven,
    # so it reads the range against the fetched base ref. The
    # published prove step is continue-on-error with its
    # outcome named, so the registry-divergence fallback
    # (ciprove, issue #502) can sit as second judge when the
    # published build cannot judge the change set — the
    # failure itself stands on the run either way.
    return [
        "  prove:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        *_job_setup_steps(),
        *_fetch_base_step(with_tags=False),
        "      - name: Prove the change set under the tree's ruleset",
        "        id: published_prove",
        "        continue-on-error: true",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(
            'gameright prove prove --root . --range "$BASE_REF...HEAD"'
        ),
        *_prove_fallback_step(),
    ]


_JOB_BUILDERS = {
    "roadmap": lambda: _plain_job(
        "roadmap", "Check the roadmap", "gameright doc roadmap check --root ."
    ),
    "code-map": lambda: _plain_job(
        "code-map", "Check the code map", "gameright doc code-map check --root ."
    ),
    "contracts": lambda: _plain_job(
        "contracts", "Check the CLI contracts", "gameright prove contracts"
    ),
    "load-graph": lambda: _plain_job(
        "load-graph", "Check the routing graph", "gameright prove load-graph --root ."
    ),
    "routes": lambda: _plain_job(
        "routes", "Check the route files against their declaration",
        "gameright setup starter --check --root .",
    ),
    "claims": lambda: _plain_job(
        "claims", "Check the claims",
        "gameright status claims-check --root .",
    ),
    "decisions": lambda: _plain_job(
        "decisions", "Check the decisions register",
        "gameright status decisions-check --root .",
    ),
    "gates": lambda: _plain_job(
        "gates", "Check the gates registry",
        "gameright status gates-check --root .",
    ),
    "tasks": lambda: _plain_job(
        "tasks", "Check the task files", "gameright doc task check --root ."
    ),
    "file-cap": lambda: _plain_job(
        "file-cap", "Check the file caps", "gameright prove file-cap --root ."
    ),
    "script-cap": lambda: _plain_job(
        "script-cap", "Check the script caps", "gameright prove script-cap --root ."
    ),
}


def render_workflow(surfaces: list[str], version: str) -> str:
    """The workflow text for a surface set, as `version` generates it.

    The version names the generator in the header comment only:
    the jobs the workflow runs install the latest published
    gameright at run time (issue #392), never this version.
    """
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
            lines += NO_JOB_COMMENTS[key]
        elif key == "changelog":
            lines += _changelog_job()
        elif key == "prove":
            lines += _prove_job()
        else:
            lines += _JOB_BUILDERS[key]()
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"
