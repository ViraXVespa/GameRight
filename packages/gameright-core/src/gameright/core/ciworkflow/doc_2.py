from __future__ import annotations
from .doc_0 import DOC_0
from .doc_1 import DOC_1


DOC_2 = """The coupled form also stands each job on the install that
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


DOC = DOC_0 + DOC_1 + DOC_2


# Surface keys in job order, in the workflow and the report.
SURFACE_ORDER = (
    "changelog", "roadmap", "registry", "protocol", "code-map", "showcase",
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
# protocol (GR #2493): the protocol docs are renders of
# the packaged templates — derived state that renders at
# the Pages publish under the decoupling's settled form
# (GR #2027), standing unversioned in the tree, so no
# PR-time job judges a copy that does not stand; a
# materialized render's drift is the load-graph's
# boot-ownership read, over the renders that stand.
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
NO_JOB_SURFACES = ("deps", "registry", "protocol", "showcase", "baselines", "workflows", "pr-sweep", "claims-sweep", "issue-sort")


# The comment the generated workflow carries where the deps
# job would have stood (the scoping, named in place).
DEPS_WORKFLOW_COMMENT = [
    "  # No deps job, deliberately (issue #361): `gameright prove deps`",
    "  # proves a machine is set up for the tools — the declared",
    "  # external programs actually installed, this tree's own",
    "  # the carried declaration included (judged merged with the toolsets'",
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
