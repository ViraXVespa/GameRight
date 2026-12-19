"""``gameright setup ci``: generate the GitHub Actions workflow for a tree's checks.

Every gate GameRight ships is a headless CLI call with an exit code
and a RESULT line — CI-ready by construction. What adopters did not
have was the wiring: docs/adopting.md prescribed copying the pattern
of GameRight's own ``changelog-pr`` workflow by hand. This command
is that wiring, generated: it looks at the tree, finds the check
surfaces the tree actually carries, and writes
``.github/workflows/gameright.yml`` with a job per wired surface.
Each job installs the latest published gameright at run time
(issue #392) and reports the version it resolved before its
check runs — provenance replaces the pin. The harness's own
tree is the exception (issue #902): its jobs install the
checkout's own build and report its version and head, the
home form (:mod:`gameright.core.ciform`).

The surfaces, and how each is detected — each mirrors how the check
itself decides applicability, so a check that would only INFO-skip
on the tree never gets a job:

- **changelog** — the tree carries the changelog scheme:
  ``CHANGELOG.md``, or pending entries under
  ``changelog/unreleased/``. The job is the ``changelog-pr``
  pattern generalized: a shallow checkout plus the base-ref
  fetch, the change set diffed against the PR base,
  ``doc changelog check`` over it.
- **roadmap** — ``design/roadmap.yaml`` exists (``doc roadmap
  check`` checks nothing without a source).
- **code-map** — ``design/code-map.md`` exists (``doc code-map
  check`` degrades to an INFO over a missing map).
- **contracts** — the tree declares doors in
  ``design/routes.yaml`` (``prove contracts`` validates the
  registry those routes route through).
- **load-graph** — the same doors declaration (``prove
  load-graph`` checks the routing graph itself). Wired beside
  contracts since the starter (issue #139) made the routing
  check a CI citizen: the demo's graph checker had no automated
  trigger at all, and its rot was invisible until someone
  remembered to run it (issue #141). The doors section is the
  trigger, not the file (issue #339): routes.yaml is also the
  one place the caps layer reads ``code_roots`` / ``file_types``
  from, and a tree that declares the file for the caps alone
  has not adopted routing — wiring the routing jobs on the
  file's mere presence hands it a load-graph job it cannot
  pass without the full doors adoption it may have declined
  on the record. An empty or misshapen doors section declares
  no doors, the same reading ``prove load-graph`` itself
  gives the section.
- **claims / decisions / gates** — the tree serves the
  shared scenario profile (recorded in ``SETUP_NOTES.md``'s
  scenario block, issue #556) AND declares its coordination
  config in ``design/status.yaml``. The three checks read
  that config — the requester's repo pool, the registers'
  paths — and over a tree without it each fails in plain
  words (no repos configured; a register it cannot read is
  unverified), so the profile alone earns no job: the
  declaration is the trigger, the same rule as every other
  surface. A shared tree that has not yet declared the
  config still carries the three in ``setup proof``'s
  closing set, run by the session; CI wires them when the
  declaration lands.
- **tasks** — ``design/tasks/`` exists (``doc task check``
  lints the task files' format; it fails over a missing folder,
  so the folder's presence is the surface).
- **file-cap** — the tree's effective code roots hold at least
  one file of a configured file type (``prove file-cap`` INFOs
  over an empty universe — issue #64's no-vacuous-PASS rule).
- **script-cap** — the tree carries at least one ``.gd`` file
  (``prove script-cap`` checks nothing on a scriptless tree;
  wiring it there would be a vacuous green). Added with the
  dogfood pass (issue #283): a Godot tree's scripts are as much
  a CI citizen as its Python files. Its check is the godot
  toolset's, though, so in the coupled form the surface earns
  a job only where the coupling declaration consumes that
  toolset (issue #826, below).
- **deps** — the tree carries its own ``deps.toml`` at the root.
  Detected and reported, but deliberately given no job (issue
  #361): ``prove deps`` proves a machine is set up for the tools,
  and a stock CI runner never is that machine, so its job would
  be red from its first run without saying anything about the
  tree. The full reasoning stands at ``NO_JOB_SURFACES`` in
  ciworkflow; the report's words are ``DEPS_NOTE`` below.
- **prove** — the tree declares its prove ruleset in
  ``design/prove_rules.yaml`` (issue #283). The job is the
  changelog job's shape — pull-request only, the same
  base-ref fetch — because the umbrella is diff-driven: it selects
  the checks the change set needs from the tree's own ruleset
  and runs them under one verdict. A tree without a ruleset
  gets no prove job: the umbrella's built-in default selection
  is a local convenience, not a CI declaration the tree has
  made. docs-size deliberately gets no job of its own:
  standalone it is the flat INFO sweep, which cannot fail, so
  a job for it would be a vacuous green — its tier judgement
  rides this surface, where the ruleset drives it.
- **affected-tests** — the tree carries at least one
  ``test_*.py`` file (issues #844, #868). The job is the
  prove job's shape — pull-request only, the same base-ref
  fetch — running the selection the change set earns
  (``prove affected-tests --pr --run``): the tests a change
  touches, derived from the tree's own import graph, run
  under one verdict. A testless tree gets no job: the
  selection would select nothing on every change, a
  vacuous green. The published form's job carries a carry
  probe (issue #902): the command stands in the tree ahead
  of the release that carries it, and the job installs the
  latest published build, so until that release publishes
  the probe stands the job down with the reason named on
  its face instead of letting the run die on argument
  parsing; the first run whose installed release carries
  the command runs the selection with no further change.
  The probe is not this job's craft: the generator derives
  one for every published-form job whose command is a
  prove subcommand, from the job's own command — the
  plain jobs' checks carry theirs on the same terms.
  The job also carries the provisioning (issue #907):
  it is the one generated job that runs the tree's own
  suites, so the generator derives provisioning steps
  from the tree's deps aggregate (ciprovision) — the
  declared external programs a stock runner lacks, stood
  up before the selection runs — where every other job
  judges with the gameright install alone.

A routes.yaml that is present but unreadable, or a code_roots /
file_types declaration the readers refuse, is a problem in plain
words and the command fails without writing: a broken declaration
is reported, never silently defaulted past — the same rule the
checks themselves keep.

Write discipline, in the house style: the generated file is plain
YAML, generated once and owned thereafter. An existing workflow
that differs from a fresh generation is a plain-words refusal
(nothing written) unless ``--force`` overwrites it deliberately;
an identical one is a PASS ("already set up"). ``--check`` is the
drift read: PASS while the installed file is what the current
tree and this gameright version would generate, FAIL in plain
words when it is stale or missing, and it never writes. The YAML
is emitted as text — core is stdlib-only, and generation needs
no YAML parser. Other CI systems get no generator: docs/setup.md
lists the raw commands the workflow runs, so GitLab/Jenkins
users wire the same checks by hand.

The drift read judges against the render *as deviated*
(issue #846): a tree may record its deviations from the
generated workflows in ``design/ci-deviations.toml`` —
jobs removed from, or added to, a generated file, each
with its reason — and ``--check`` then judges the pair
against the declared state, naming the declarations in
effect on a passing read. A declaration that stops
matching its record (the render no longer emits the
removed job; the added job now comes from the generator;
the deviation is not in effect in the file) is itself a
named finding, and a declaration file that cannot be
read refuses the read in plain words. The declaration,
its judgement and the workflow-text block machinery live
in :mod:`gameright.core.cideviations`; generation still
renders the undeviated pair, and the write paths here
are unchanged.

``--auto-render`` generates a second, separate workflow beside
the checks (issue #127): the checks only *detect* stale generated
surfaces, so a tree's generated files (ROADMAP.md, the README
roadmap block, roadmap-badge.json) can sit stale on the default
branch between a source-only merge and the next render — and
stale generated files are merge-conflict bait, including the
variant where a conflicting PR silently gets no CI runs at all.
``.github/workflows/gameright-autorender.yml`` is the prevention:
on every push to the default branch it runs this module as a
script (``python3 -m gameright.core.cisetup autorender``), which
re-renders the surfaces and commits the result back — by direct
push where the branch allows it, and, since #1012, as a
landing-cure pull request from the standing cure branch where
branch protection refuses the push. Since #733
the run renders twice and commits only when the second pass
changes nothing further — the regeneration is verified
idempotent on the landed tree, so a render that cannot settle
fails the run instead of being committed. The renders are
gameright commands, except the showcase (issue #736): a tree
carrying ``tools/showcase.py`` and its committed ``site/`` earns
that surface, whose render is the tree's own script — the
generator runs where no toolset is installed, so it was never a
CLI command — invoked with the running interpreter under the
same idempotence law. It is a
separate file on purpose: the checks workflow stays read-only,
and the one workflow that writes is small, carries
``contents: write`` and ``pull-requests: write``, and can be
deleted without touching the checks. No ``workflows`` scope
stands in the block: that key is not one the block accepts
(issue #1193 removed the declaration issue #1185 added — the
file did not compile, and no job ever started). The GH013
refusal is answered in the runner instead (issue #1185,
re-derived on the issue's face): a run never pushes a
workflow file — its push set excludes ``.github/workflows/**``,
a render carrying workflow files lands everything else and
names the held files in its output, and the workflow files
move by seat-carried regeneration pull requests, the form
every consumer tree already runs on; a push that still
meets the refusal names it as its own class beside the
protection refusal. The
commit-back decision — is the tree dirty after rendering,
and which files moved — lives in
:func:`auto_render_run` here, not in YAML shell, so the test
suite pins it against fixture git repos. Loop safety is
structural twice over: pushes made with the workflow's own
token do not re-trigger workflows, and even with a token that
does, the second run renders a fresh tree and no-ops.

One render is unlike the others (issue #732): the registry
surfaces (the generated catalog and the generated MCP tool list),
carried only by the registry's own source tree, derive from the
running code's registry — so the runner regenerates them from
the tree's own code (``generate.run_tree_generate``) and
verifies the regeneration clean before anything commits,
instead of dispatching through the installed CLI the way the
roadmap render does. That is regeneration at landing for the
registry surfaces: derived content pays no gate tax (issue
#731), and no PR-time check taxes a change for the committed
copies' freshness.

The benchmark summaries (issue #739) are the same shape at one
more remove: a tree carrying benchmark recorders (the scripts
under ``benchmarks/runner``) and the summaries they render
(under ``benchmarks/results``) earns the surface, whose render
is the recorders themselves — the tree's own scripts, each run
with the running interpreter under the same idempotence law —
so a measurement batch PR carries rows only and the summaries
are regenerated at landing from the landed rows. Detection
needs both halves, as the showcase's does: recorders alone
render nothing anyone committed, and summaries without their
recorders cannot be re-derived.

The CI workflows themselves (issue #738) are the same shape
turned on the generator: a tree carrying the auto-render
workflow earns the workflows surface, whose render
regenerates the pair — the checks workflow and the
auto-render workflow — from the landed tree's own
generator, so a check-set change carries the generator's
inputs (the surface declarations, the job shapes) and
never its output. The regeneration runs the tree's own
code where the tree carries the generator's source, the
registry render's dispatch shape, and the running code
where it does not: an adopter tree carries the generated
pair, never the generator, and there the installed tool
is the generator of record. No job judges the pair's
freshness on a PR; the drift read is ``--check`` on the
landed tree, and the landing verification is the same
double-render idempotence every surface here answers to.

The tree's declared form (issue #806) varies the
generation, read by :mod:`gameright.core.ciform` from the
declarations the tree commits: a coupled consumer — a
tree whose coupling declaration names a gameright partner
it consumes — gets the coupling installs in place of the
published install, in the checks workflow and the
auto-render workflow alike, and a tree that declares its
guards gets the guard-gated job shape for the surfaces
its registry names. Detection stands on the declarations
the way it stands on the surfaces': a declaration that
stands but cannot be read joins the problems, and the
command fails without writing.

The coupled form stands each surface on the install that
must run it (issue #826): a coupled install carries
exactly the toolsets the coupling declaration names, so a
surface the tree's files earn whose check an unconsumed
toolset registers — script-cap is the godot toolset's;
the doc and prove toolsets own theirs — gets no job,
because the job's own install would not carry the
command: red from its first run, saying nothing about the
tree, the deps shape on the toolset axis. The surface is
detected and reported, a comment stands in the workflow
where the job would have stood, and the auto-render
skips a render on the same terms. The published form's
install carries every toolset, so its wiring stands as
it always has.

The workflow text itself — what a job looks like, the step
ordering inside it (the CI direction, issue #259), and the
literal-block-scalar discipline for run steps (issue #272) —
lives in :mod:`gameright.core.ciworkflow`, the rendering half
of this command; this module keeps detection, the write
discipline, and the auto-render runner.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from . import __version__, contract
from .cideviations import (
    DECLARATIONS_REL,
    judge_workflow,
    read_deviations,
    unchecked_deviations,
)
from .ciform import CiForm, CoupledForm, HomeForm, detect_ci_form
from .ciworkflow import (
    NO_JOB_SURFACES,
    SURFACE_ORDER,
    SURFACE_TOOLSETS,
    _job_setup_steps,
    _plain_job,  # re-exported: the test suite pins its step shape
    _run_lines,
    BASELINE_BASE_CHECKS,
    gated_surfaces,
    render_workflow,
    surface_command,
    unwired_surfaces,
)
from . import generate, platformfact, scenarioprofile
from .agentroutes import RouteError
from .ciprovision import (
    provisioning_field,
    provisioning_note,
    read_provisioning,
)
from .found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .routedecl import declared_routes

WORKFLOW_REL = ".github/workflows/gameright.yml"
AUTORENDER_WORKFLOW_REL = ".github/workflows/gameright-autorender.yml"
SWEEP_WORKFLOW_REL = ".github/workflows/gameright-pr-sweep.yml"
SWEEP_CONFIG_REL = ".github/pr-sweep.yml"
CLAIMS_SWEEP_WORKFLOW_REL = ".github/workflows/gameright-claims-sweep.yml"
CLAIMS_SWEEP_CONFIG_REL = ".github/claims-sweep.yml"
ISSUE_SORT_WORKFLOW_REL = ".github/workflows/gameright-issue-sort.yml"
ISSUE_SORT_CONFIG_REL = ".github/issue-sort.yml"

# The workflow files the CI generator manages — the set a
# posture stand-down names as left standing when files of
# the family already stand in a tree (issue #1124).
CI_WORKFLOW_RELS = (
    WORKFLOW_REL,
    AUTORENDER_WORKFLOW_REL,
    SWEEP_WORKFLOW_REL,
    CLAIMS_SWEEP_WORKFLOW_REL,
    ISSUE_SORT_WORKFLOW_REL,
)

# The CI setup's stand-down stated form (issue #944): the
# plain-words statement of what the local-git and none
# postures disable, held in one place so the ``setup ci``
# handler and the starter's generation phase (issue #1124)
# speak the same sentence.
CI_STAND_DOWN_DISABLES = (
    "the generated GitHub Actions workflows — this tree's "
    "board does not live on GitHub, so there is no GitHub "
    "CI to set up; the headless commands the workflows "
    "would run still run by hand (docs/setup.md names the "
    "CI-host axis)"
)

CHANGELOG_REL = "CHANGELOG.md"
UNRELEASED_REL = "changelog/unreleased"
ROADMAP_REL = "design/roadmap.yaml"
CODE_MAP_REL = "design/code-map.md"
SHOWCASE_SCRIPT_REL = "tools/showcase.py"
SHOWCASE_SITE_REL = "site"
BENCHMARK_RUNNER_REL = "benchmarks/runner"
BENCHMARK_RESULTS_REL = "benchmarks/results"
ROUTES_REL = "design/routes.yaml"
TASKS_REL = "design/tasks"
DEPS_REL = "deps.toml"
PROVE_RULES_REL = "design/prove_rules.yaml"
STATUS_CONFIG_REL = "design/status.yaml"

# The prove size baselines (issue #873): the paths the prove
# package states for its three baseline checks,
# restated here because core stands below prove in the
# stack — the same reason read_baseline_bases re-reads the
# ruleset by subset parse. A tree carrying any one of them
# carries the baselines surface: derived state the landing
# re-derives, never a branch-banked copy a check taxes.
BASELINE_RELS = (
    "design/file-cap-baseline.json",
    "design/docs-baseline.json",
    "design/script-cap-baseline.json",
)


def read_baseline_bases(root: Path) -> tuple[dict[str, str], list[str]]:
    """(baseline bases, problems) for a tree: the per-check
    `baseline-base` refs its prove ruleset declares (issue
    #828), keyed by check name, for the checks that take the
    flag (BASELINE_BASE_CHECKS). The generator reads the
    declaration the prove package's ruleset reader validates
    — core stands below prove in the stack, so the read here
    is the subset parse of the same file, and a declaration
    in a shape that parse cannot carry (a baseline-base on a
    check that takes no such flag, a value that is not one
    ref) stands as a problem in plain words, never silently
    dropped from the generated workflow: a dropped flag
    would read as a wired judgement that is not wired.
    A tree with no ruleset file declares no bases."""
    path = root / PROVE_RULES_REL
    if not path.is_file():
        return {}, []
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return {}, [f"{PROVE_RULES_REL} cannot be read: {exc}"]
    problem = _subset_scan_problem(text, "prove-rules", lambda line: line[:80])
    if problem:
        return {}, [f"{PROVE_RULES_REL} is not readable prove rules: {problem}"]
    checks = parse_routes(text).get("checks")
    if not isinstance(checks, dict):
        return {}, []
    bases: dict[str, str] = {}
    problems: list[str] = []
    for name, spec in checks.items():
        if not isinstance(spec, dict) or "baseline-base" not in spec:
            continue
        raw = spec["baseline-base"]
        if name not in BASELINE_BASE_CHECKS:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} declares a "
                "baseline-base, but only docs-size, file-cap and "
                "script-cap take --baseline-base"
            )
        elif not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} sets "
                f"baseline-base to {raw!r} — write one git ref"
            )
        else:
            bases[name] = raw.strip()
    return bases, problems


def read_change_bases(root: Path) -> tuple[dict[str, str], list[str]]:
    """(change bases, problems) for a tree: the per-check
    `change-base` refs its prove ruleset declares (issue
    #873), keyed by check name — read_baseline_bases' read
    for the change judgement, on the same terms: the subset
    parse of the same file, and a declaration in a shape
    that parse cannot carry stands as a problem in plain
    words, never silently dropped from the generated
    workflow. A tree with no ruleset file declares no
    change bases."""
    path = root / PROVE_RULES_REL
    if not path.is_file():
        return {}, []
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return {}, [f"{PROVE_RULES_REL} cannot be read: {exc}"]
    problem = _subset_scan_problem(text, "prove-rules", lambda line: line[:80])
    if problem:
        return {}, [f"{PROVE_RULES_REL} is not readable prove rules: {problem}"]
    checks = parse_routes(text).get("checks")
    if not isinstance(checks, dict):
        return {}, []
    bases: dict[str, str] = {}
    problems: list[str] = []
    for name, spec in checks.items():
        if not isinstance(spec, dict) or "change-base" not in spec:
            continue
        raw = spec["change-base"]
        if name not in BASELINE_BASE_CHECKS:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} declares a "
                "change-base, but only docs-size, file-cap and "
                "script-cap take --change-base"
            )
        elif not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} sets "
                f"change-base to {raw!r} — write one git ref"
            )
        else:
            bases[name] = raw.strip()
    return bases, problems


# What each surface's job is called, for the report lines.
SURFACE_TITLES = {
    "changelog": "changelog entry check (doc changelog check)",
    "roadmap": "roadmap check (doc roadmap check)",
    "code-map": "code-map check (doc code-map check)",
    "contracts": "CLI contracts check (prove contracts)",
    "load-graph": "routing check (prove load-graph)",
    "routes": "route drift check (setup starter --check)",
    "claims": "claims check (status claims-check)",
    "decisions": "decisions register check (status decisions-check)",
    "gates": "gates registry check (status gates-check)",
    "tasks": "task check (doc task check)",
    "file-cap": "file cap check (prove file-cap)",
    "floor-check": "language-version floor check (prove floor-check)",
    "script-cap": "script cap check (prove script-cap)",
    "prove": "diff-driven prove (prove prove)",
    "affected-tests": "affected-test selection (prove affected-tests)",
    "registry": "registry surfaces (regenerated at landing, no check)",
    "benchmark-summaries": "benchmark summaries (regenerated at landing, no check)",
    "baselines": "size baselines (re-derived at landing, no check)",
    "workflows": "CI workflows (regenerated at landing, no check)",
    "pr-sweep": "PR-verification sweep (its own scheduled workflow, no check job)",
    "claims-sweep": "claims sweep (its own event + scheduled workflow, no check job)",
    "issue-sort": "issue sort (its own event + scheduled workflow, no check job)",
}

DEPS_NOTE = (
    "deps: the tree carries deps.toml, and no job was wired for "
    "it (issue #361) — `gameright prove deps` proves a machine "
    "is set up for the tools (the declared external programs "
    "actually installed — this tree's own deps.toml included, "
    "judged merged with the toolsets' declarations), and a "
    "stock CI runner is never that machine, so the job would "
    "be red from its first run without saying anything about "
    "this tree. Run it on a set-up machine instead."
)

SHOWCASE_NOTE = (
    "showcase: the tree carries a generated site (tools/showcase.py "
    "and the site/ it renders), and no job was wired for it "
    "(issue #736) — the site is derived content, so no PR-time "
    "job judges the committed copy's freshness; the auto-render "
    "regenerates it at landing, and the deploy verifies the "
    "regeneration instead."
)

BENCHMARK_SUMMARIES_NOTE = (
    "benchmark-summaries: the tree carries benchmark recorders "
    "(benchmarks/runner/) and the summaries they render "
    "(benchmarks/results/), and no job was wired for them "
    "(issue #739) — the summaries are derived from the rows "
    "files, so no PR-time job judges the committed copies' "
    "freshness; the auto-render and the watcher's reconcile "
    "act regenerate them at landing from the landed rows, so "
    "a measurement batch PR carries rows only."
)

BASELINES_NOTE = (
    "baselines: the tree carries prove size baselines "
    "(design/file-cap-baseline.json, design/docs-baseline.json, "
    "design/script-cap-baseline.json), and no job was wired "
    "for them (issue #873) — the baselines are derived from "
    "the tree's measurements and its recorded claims, so no "
    "PR-time job judges a branch copy's freshness; the "
    "checks judge the change against the base's baselines "
    "plus the change's own claims (their --change-base form), "
    "and the auto-render re-derives the baselines at landing "
    "from the landed tree, so a branch's freshness no longer "
    "depends on when it was cut."
)

WORKFLOWS_NOTE = (
    "workflows: the tree carries the generated CI workflows "
    "(.github/workflows/gameright.yml and the auto-render "
    "workflow beside it), and no job was wired for them "
    "(issue #738) — the workflows are derived from the checks "
    "the tree carries, so no PR-time job judges the committed "
    "copies' freshness; the auto-render and the watcher's "
    "reconcile act regenerate them at landing from the "
    "landed tree's own generator, so a check-set change "
    "carries the generator's inputs, not its output, and "
    "`gameright setup ci --check` is the drift read on the "
    "landed tree."
)

PR_SWEEP_NOTE = (
    "pr-sweep: the tree carries the PR sweep's settings "
    "(.github/pr-sweep.yml), and the sweep stands in its "
    "own generated workflow "
    "(.github/workflows/gameright-pr-sweep.yml), not in the "
    "checks workflow (issue #838) — `gameright status "
    "pr-sweep` is a scheduled actor over the repo's open "
    "pull requests, not a check on a change: hourly and on "
    "manual dispatch it names the PRs that cannot verify "
    "themselves (a head at zero check runs past its grace, "
    "a head commit message carrying a suppression "
    "directive) and the stalled branches that stand "
    "cure-ready, and lifts its namings as heads clear."
)

CLAIMS_SWEEP_NOTE = (
    "claims-sweep: the tree carries the claims sweep's settings "
    "(.github/claims-sweep.yml), and the sweep stands in its "
    "own generated workflow "
    "(.github/workflows/gameright-claims-sweep.yml), not in the "
    "checks workflow (issue #837) — `gameright status "
    "claims-sweep` and `gameright status claims-event` are "
    "actors over the repo's issues, not checks on a change: "
    "per event and hourly they reconcile the board to the "
    "claims ledger's read — the claimed and active labels "
    "following the live claims, a lapsed claim's pool return "
    "named, a collision named with both claimants and lifted "
    "as it clears."
)

ISSUE_SORT_NOTE = (
    "issue-sort: the tree carries the issue sorter's settings "
    "(.github/issue-sort.yml), and the sorter stands in its "
    "own generated workflow "
    "(.github/workflows/gameright-issue-sort.yml), not in the "
    "checks workflow (issue #841) — `gameright status "
    "issue-sort` and `gameright status issue-event` are "
    "actors over the repo's issues, not checks on a change: "
    "per event and hourly they reconcile the board to the "
    "rows check's read — the row: label cache following the "
    "derivation records, the settings' default desk applied "
    "where no desk stands, each act and the suggested row "
    "named on its issue."
)

COUPLED_NOTE = (
    "coupled form: the tree's coupling declaration "
    "(coupling.toml) names a gameright partner it consumes, "
    "so the generated jobs check the partner out beside the "
    "tree and install its toolsets editable from that "
    "checkout through the tree's own coupling tool — CI "
    "judges with the partner's live main, the same tree a "
    "coupled workstation judges with, and no job installs "
    "a published copy (issue #806)."
)

HOME_NOTE = (
    "home form: the tree carries the harness source "
    "(packages/gameright-*), so it is the harness's own "
    "tree and the generated jobs install gameright from "
    "the checkout itself — the judge and the judged are "
    "the same product, so the judge's source is the "
    "checkout, and the version report names the checkout's "
    "version and head. No job installs a published copy "
    "(issue #902)."
)


def _form_name(form: CiForm) -> str:
    """A form's name in a run's fields: coupled, home, or
    published (the absence of a form object)."""
    if isinstance(form, CoupledForm):
        return "coupled"
    if isinstance(form, HomeForm):
        return "home"
    return "published"


def _guarded_note(gated: list[str]) -> str:
    """The report line for a guard-declaring tree: which
    surfaces the gate stands on, named — a gate nobody can
    see in the report is a gate nobody can check against
    the tree's registry.
    """
    return (
        "guard gate: the tree declares its guards (the "
        "guard registry in tools/affected_tests.py), and "
        "the generated jobs for "
        + ", ".join(gated)
        + " are gated on the change touching their inputs; "
        "a not-touched job reports a skip verdict instead of "
        "running its check (issue #806)."
)


def _form_notes(form: CiForm, gated: list[str]) -> list[str]:
    """The report lines a tree's form earns."""
    notes: list[str] = []
    if isinstance(form, CoupledForm):
        notes.append(COUPLED_NOTE)
    if isinstance(form, HomeForm):
        notes.append(HOME_NOTE)
    if gated:
        notes.append(_guarded_note(gated))
    return notes


def _unwired_note(key: str) -> str:
    """The report line for a surface the coupled form does
    not wire (issue #826): the surface stands on the tree,
    its check stands on a toolset the tree does not consume,
    and the word stands where the deps note stands for its
    own unwired surface — a generation-time word, not a red
    job."""
    package = SURFACE_TOOLSETS[key]
    return (
        f"{key}: the tree carries the surface, and no job was "
        f"wired for it (issue #826) — its check "
        f"(`{surface_command(key)}`) is registered by the "
        f"{package} toolset, which the tree's coupling "
        "declaration does not consume, so the job's own "
        "install would not carry the command and the job "
        "would be red from its first run without saying "
        "anything about this tree. Consume "
        f"{package} in coupling.toml to wire the job."
    )


def _unwired_notes(surfaces: list[str], form: CiForm) -> list[str]:
    """The report lines for every surface the coupled form
    leaves unwired, in workflow order."""
    return [_unwired_note(key) for key in unwired_surfaces(surfaces, form)]

# The surfaces whose generated files an auto-render can keep fresh:
# surface key -> the render command, as CLI argv words. A surface
# joins only when its regeneration is a mechanical re-derivation
# with no decision left in it; a future render joins by adding its
# surface here, and generation + the runner follow. The code map
# joins under issue #734: its sync reconciles the ticks
# mechanically and leaves standing, named, what only a decision
# can settle — and INFO (standing items remain) exits 0, so the
# render never fails on the authored remainder it cannot take.
RENDER_COMMANDS = {
    "roadmap": ("doc", "roadmap", "render"),
    "code-map": ("doc", "code-map", "sync"),
    # The baselines surface (issue #873): the render is the
    # baselines protocol's landing derivation — every standing
    # baseline re-derived from the landed tree's measurements
    # against its recorded claims, the landed tree (HEAD) as
    # its own incoming side. Beyond-claim growth refuses, the
    # render fails, and the auto-render commits nothing and
    # names the refusal: a raise still takes its recorded,
    # deliberate act, never a silent banking.
    "baselines": ("prove", "baselines", "--save", "--landing-with", "HEAD"),
}

# The toolset registering a CLI render's command, for the
# renders whose surface wires no job — SURFACE_TOOLSETS is
# the job surfaces' map, and the baselines surface stands
# in it nowhere (issue #873): its render runs
# `prove baselines`, registered by gameright-prove. The
# auto-render's coupled skip reads this map beside
# SURFACE_TOOLSETS.
RENDER_TOOLSETS = {
    "baselines": "gameright-prove",
}


def render_toolset(key: str) -> str | None:
    """The toolset whose registry carries a CLI render's
    command, or None where no toolset stands under it."""
    return SURFACE_TOOLSETS.get(key) or RENDER_TOOLSETS.get(key)

# The renderable surfaces whose render runs the TREE's own code
# rather than the installed CLI's (issue #732): today the registry
# surfaces. Their input is the running code's registry itself, so
# an installed gameright — the auto-render workflow's
# latest-published install — rendering them would render its own
# registry, not the landed tree's, and stamp its own fingerprint.
# The runner dispatches these through generate.run_tree_generate,
# which regenerates from the tree's own code and verifies the
# regeneration clean before anything commits. Detection is the
# registry's own source marker (see the surface detection): only the
# registry's source tree carries the surfaces and their generator
# together, so no adopter tree ever renders them.
TREE_RENDER_SURFACES = ("registry",)

# The renderable surfaces whose render is the tree's own script,
# not a gameright command: surface key -> the script's path in
# the tree. The showcase joins under issue #736: its generator
# (tools/showcase.py) is the tree's own stdlib-only tool — it
# runs where no toolset is installed, which is exactly why it is
# not a CLI command — and the runner invokes it with the running
# interpreter, the same double-render idempotence law applying.
SCRIPT_RENDER_COMMANDS = {
    "showcase": SHOWCASE_SCRIPT_REL,
}

# The renderable surface whose render is a SET of the tree's
# own scripts (issue #739): the benchmark summaries. The
# recorders under benchmarks/runner are the tree's own tools —
# each renders one summary from its rows file, each locates
# its results from its own path, and none is a CLI command —
# so the surface's render runs every recorder the tree
# carries, in name order, with the running interpreter, the
# same double-render idempotence law applying to the set.
BENCHMARK_RENDER_SURFACES = ("benchmark-summaries",)

# The renderable surface whose render is the generator's
# own output (issue #738): the CI workflows pair. Detection
# is the auto-render workflow's presence — the pair's
# landing regeneration exists only where the landing
# machinery stands, and that file's presence is the tree's
# opt-in to the machinery, the reading the drift check
# already gives the file. The regeneration itself is
# run_tree_workflows below.
WORKFLOWS_RENDER_SURFACES = ("workflows",)


def benchmark_render_scripts(root: Path) -> list[str]:
    """The tree's benchmark recorder scripts, as root-relative
    paths in render order — or [] when the tree carries no
    benchmark-summaries surface. The surface stands only where
    both halves stand together: the recorders (the scripts
    under benchmarks/runner whose names end in ``record.py``)
    and at least one committed summary under
    benchmarks/results for them to keep fresh. Recorders
    alone render nothing anyone committed; summaries without
    their recorders cannot be re-derived — either half alone
    earns nothing, the showcase's detection shape."""
    runner = root / BENCHMARK_RUNNER_REL
    results = root / BENCHMARK_RESULTS_REL
    if not runner.is_dir() or not results.is_dir():
        return []
    if not any(
        path.name.endswith("SUMMARY.md") for path in results.glob("*.md")
    ):
        return []
    return sorted(
        f"{BENCHMARK_RUNNER_REL}/{path.name}"
        for path in runner.glob("*record.py")
        if path.is_file()
    )


def run_benchmark_renders(root: Path) -> tuple[int, str]:
    """One benchmark-summaries render pass over a tree: run
    each recorder's render with the running interpreter, in
    census order. (exit code, the recorders' combined
    output): the first failing recorder stops the pass and
    lends its exit code, so the failure names the recorder
    that could not render. The recorders locate their
    results from their own paths, so no argument carries
    the root — the pass runs at the root all the same, the
    working directory a hand run would use."""
    outputs: list[str] = []
    for rel in benchmark_render_scripts(root):
        proc = subprocess.run(
            [sys.executable, str(root / rel), "render"],
            cwd=root,
            capture_output=True,
            text=True,
        )
        outputs.append(proc.stdout + proc.stderr)
        if proc.returncode != 0:
            return proc.returncode, "\n".join(outputs)
    return 0, "\n".join(outputs)


def render_display(key: str) -> str:
    """One renderable surface's render command, for the report
    lines that name the renders: a CLI render by its argv words
    (the report's context already names the tool), a script
    render by the command a person would type, a tree render by
    the tree's own generator that runs it."""
    if key in TREE_RENDER_SURFACES:
        return "gameright.core.generate (the tree's own code)"
    if key in SCRIPT_RENDER_COMMANDS:
        return f"python3 {SCRIPT_RENDER_COMMANDS[key]}"
    if key in BENCHMARK_RENDER_SURFACES:
        return "the tree's benchmark recorders (benchmarks/runner/*record.py render)"
    if key in WORKFLOWS_RENDER_SURFACES:
        return "gameright.core.cisetup (the tree's own generator)"
    return " ".join(RENDER_COMMANDS[key])


def render_invocation(key: str) -> str:
    """One renderable surface's render command as invoked, for
    the auto-render runner's lines: the full command, the
    ``gameright`` word included for a CLI render; a script or
    tree render names itself, as no CLI invocation runs it."""
    if (
        key in TREE_RENDER_SURFACES
        or key in SCRIPT_RENDER_COMMANDS
        or key in BENCHMARK_RENDER_SURFACES
        or key in WORKFLOWS_RENDER_SURFACES
    ):
        return render_display(key)
    return f"gameright {render_display(key)}"


def regenerate_workflows(root: Path) -> Found:
    """Regenerate a tree's generated CI workflows, and verify
    the regeneration clean.

    The landing regeneration for the workflows surface
    (issue #738): the checks workflow is rewritten from the
    tree's detected surfaces with this generator, and the
    auto-render workflow beside it whenever one stands —
    its presence is the tree's opt-in, and creating one is
    the setup command's office, never the regeneration's.
    The verification is the property the landing checks:
    after the write, the standing files are read back
    against a fresh generation, so a PASS says the pair is
    clean (the committed copies equal a fresh generation)
    and settled (a further generation would change
    nothing). A tree whose declarations cannot be read
    regenerates nothing, in plain words."""
    if not root.is_dir():
        return _missing_root(root, "a tree to regenerate CI workflows for")
    surfaces, problems = detect_surfaces(root)
    form, guards, form_problems = detect_ci_form(root)
    for problem in form_problems:
        if problem not in problems:
            problems.append(problem)
    baseline_bases, base_problems = read_baseline_bases(root)
    for problem in base_problems:
        if problem not in problems:
            problems.append(problem)
    change_bases, change_problems = read_change_bases(root)
    for problem in change_problems:
        if problem not in problems:
            problems.append(problem)
    provisioning, provisioning_problems = read_provisioning(root)
    for problem in provisioning_problems:
        if problem not in problems:
            problems.append(problem)
    # The tree's recorded platform (issue #946): the runner
    # form follows it, and a platform with no
    # stated runner form refuses generation here, in
    # the same plain words, before anything is written.
    platform = platformfact.recorded_platform(root)
    try:
        platformfact.runner_form(platform)
    except ValueError as exc:
        problems.append(str(exc))
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so no "
            "workflow was regenerated:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was written.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "surfaces": 0},
        )
    # The tree's default branch (issue #1010): the generated
    # push triggers name it, so it is discovered here and
    # handed in like the platform.
    default_branch = discover_default_branch(root)
    expected = [
        (WORKFLOW_REL, render_workflow(surfaces, __version__, form, guards, baseline_bases, change_bases, provisioning, platform, default_branch)),
    ]
    if (root / AUTORENDER_WORKFLOW_REL).is_file():
        expected.append(
            (
                AUTORENDER_WORKFLOW_REL,
                render_autorender_workflow(__version__, form, platform, default_branch),
            )
        )
    if (root / SWEEP_WORKFLOW_REL).is_file():
        # The sweep's workflow (issue #838) rides the
        # regeneration on the same terms as the
        # auto-render's: its presence is the tree's
        # standing sweep setup, and creating it is the
        # setup command's office, never the
        # regeneration's.
        expected.append(
            (
                SWEEP_WORKFLOW_REL,
                render_sweep_workflow(__version__, form, platform),
            )
        )
    fields = {
        "workflow": WORKFLOW_REL,
        "autorender_workflow": AUTORENDER_WORKFLOW_REL,
        "sweep_workflow": SWEEP_WORKFLOW_REL,
        "surfaces": ",".join(surfaces),
        "form": _form_name(form),
        "gated": ",".join(gated_surfaces(surfaces, guards, form)),
        "unwired": ",".join(unwired_surfaces(surfaces, form)),
        "baseline_bases": ",".join(
            f"{key}={baseline_bases[key]}" for key in sorted(baseline_bases)
        ),
        "change_bases": ",".join(
            f"{key}={change_bases[key]}" for key in sorted(change_bases)
        ),
        "provisioning": provisioning_field(provisioning),
        "version": __version__,
        "changed": 0,
    }
    lines: list[str] = []
    changed = 0
    for rel, text in expected:
        if _read_existing(root / rel) == text:
            lines.append(
                f"{rel} is already what this tree and gameright "
                f"{__version__} generate — no drift."
            )
            continue
        try:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        except OSError as exc:
            return Found(
                lines=[
                    f"The workflow could not be written to {root / rel}: "
                    f"{exc.strerror or exc}. The regeneration stopped "
                    "partway; re-run to complete it."
                ],
                status="FAIL",
                fields={**fields, "error": "write-failed", "changed": changed},
            )
        changed += 1
        lines.append(
            f"Regenerated {rel} from this tree's check surfaces "
            f"(gameright {__version__})."
        )
    for rel, text in expected:
        if _read_existing(root / rel) != text:
            lines.append(
                f"{rel} still differs from a fresh generation after "
                "regeneration, so the regeneration did not settle."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={**fields, "error": "regeneration-not-clean", "changed": changed},
            )
    lines.append(
        "Verified clean: the standing workflows are a fresh "
        "generation of this tree's check surfaces."
    )
    return Found(lines=lines, status="PASS", fields={**fields, "changed": changed})


def run_tree_workflows(root: Path) -> tuple[bool, list[str]]:
    """Regenerate the CI workflows from a tree's own
    generator, the landing machinery's dispatch (issue
    #738).

    Where the tree carries the generator's source, the
    regeneration runs the tree's own code as a subprocess
    with the tree's source dirs on PYTHONPATH — the
    registry render's invocation shape — so the workflows
    a landing produces are the landed tree's generator's,
    stamped with its version: an installed gameright
    generating them would stamp its own version in the
    header and render its own job shapes. Where the tree
    carries no generator source — an adopter tree carries
    the generated pair, never the generator — the running
    code is the generator of record and the regeneration
    runs in process. Returns (True, the runs' output
    lines) on success; (False, plain-words problem lines)
    when the regeneration fails or does not verify
    clean."""
    source_dirs = [
        path
        for path in generate.tree_source_paths(root)
        if (path / "gameright" / "core" / "cisetup.py").is_file()
    ]
    if not source_dirs:
        found = regenerate_workflows(root)
        return found.status == "PASS", list(found.lines)
    env = dict(os.environ)
    paths = [str(path) for path in source_dirs]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    proc = subprocess.run(
        [
            sys.executable, "-m", "gameright.core.cisetup",
            "workflows", "--root", str(root),
        ],
        capture_output=True, text=True, env=env, cwd=root,
    )
    lines = [
        line
        for line in (proc.stdout + proc.stderr).splitlines()
        if line.strip()
    ]
    return proc.returncode == 0, lines


# The auto-render commit, in plain words, and the identity it is
# made under: the commit is the tool's, whoever's CI runs it.
COMMIT_MESSAGE = "Regenerate surfaces (gameright setup ci)"
COMMIT_NAME = "gameright setup ci"
COMMIT_EMAIL = "setup-ci@localhost"
CURE_BRANCH = "autorender/landing-cure"
CURE_PR_TITLE = "Landing cure: regenerated surfaces (gameright auto-render)"
CURE_PR_BODY = (
    "The auto-render found this tree off its generated-surface "
    "fixed point after a landing, and the default branch is "
    "protected, so the regenerated surfaces stand here as a "
    "landing-cure pull request instead of a direct push. "
    "Merging restores the fixed point; the next landing's "
    "render refreshes this branch if it is still open."
)


def detect_surfaces(root: Path) -> tuple[list[str], list[str]]:
    """(surfaces, problems) for a tree: the check surfaces it carries.

    Surfaces come back in SURFACE_ORDER. A present-but-unreadable
    declaration (routes.yaml, code_roots, file_types) is a problem,
    not a missing surface: the checks stand on those declarations,
    so the generation stands on them too.
    """
    surfaces: set[str] = set()
    problems: list[str] = []

    if (root / CHANGELOG_REL).is_file() or (root / UNRELEASED_REL).is_dir():
        surfaces.add("changelog")
    if (root / ROADMAP_REL).is_file():
        surfaces.add("roadmap")
    if (root / CODE_MAP_REL).is_file():
        surfaces.add("code-map")
    if (root / SHOWCASE_SCRIPT_REL).is_file() and (root / SHOWCASE_SITE_REL).is_dir():
        # The showcase surface (issue #736): the tree carries
        # both the generator and the committed site it renders.
        # The script alone earns nothing — a tree that never
        # committed a site carries no derived copy to keep fresh.
        surfaces.add("showcase")
    if benchmark_render_scripts(root):
        # The benchmark-summaries surface (issue #739): the
        # tree carries both the recorders and at least one
        # committed summary for them to keep fresh — the
        # census in benchmark_render_scripts is the detection,
        # so detection and the render never disagree about
        # which scripts the surface runs.
        surfaces.add("benchmark-summaries")
    if any((root / rel).is_file() for rel in BASELINE_RELS):
        # The baselines surface (issue #873): the tree
        # carries at least one prove size baseline — derived
        # state the landing re-derives from the landed tree,
        # so its place in the checks workflow is the no-job
        # comment and its freshness is the auto-render's
        # office, never a branch's banking.
        surfaces.add("baselines")
    if (root / AUTORENDER_WORKFLOW_REL).is_file():
        # The workflows surface (issue #738): the tree
        # carries the landing machinery — the auto-render
        # workflow's presence is the tree's opt-in to it,
        # the reading the drift check gives the file — so
        # the generated pair is the machinery's to keep
        # fresh at landing.
        surfaces.add("workflows")
    if (root / TASKS_REL).is_dir():
        surfaces.add("tasks")
    if (root / DEPS_REL).is_file():
        surfaces.add("deps")

    routes_path = root / ROUTES_REL
    if routes_path.exists():
        data, problem = read_routes(routes_path)
        if problem:
            problems.append(problem)
        else:
            if _declares_doors(data):
                surfaces.add("contracts")
                surfaces.add("load-graph")
            if _declares_routes(data):
                surfaces.add("routes")

    roots, roots_problem = code_roots(root)
    if roots_problem and roots_problem not in problems:
        problems.append(roots_problem)
    types, types_problem = file_types(root)
    if types_problem and types_problem not in problems:
        problems.append(types_problem)
    if not roots_problem and not types_problem:
        extensions = tuple(ext for entry in types for ext in entry.extensions)
        if _has_typed_files(root, roots, extensions):
            surfaces.add("file-cap")

    if any(
        name.endswith(".gd")
        for _dirpath, filenames in _walk(root)
        for name in filenames
    ):
        surfaces.add("script-cap")
    if _declares_floor(root):
        # The floor-check surface (issue #843): the tree
        # declares a language-version floor — a pyproject
        # requires-python naming a >= floor, or a
        # project.godot — the declaration the check itself
        # reads, so detection and the check agree on what
        # earns the job.
        surfaces.add("floor-check")
    if (root / PROVE_RULES_REL).is_file():
        surfaces.add("prove")
    if (root / SWEEP_CONFIG_REL).is_file():
        # The pr-sweep surface (issue #838): the tree
        # carries the sweep's settings file — the tree's
        # opt-in to the sweep, the declaration the sweep
        # command itself reads — so the generation stands
        # the sweep's scheduled workflow beside the checks
        # workflow. No job stands in the checks workflow:
        # the sweep is an actor over open PRs, not a check.
        surfaces.add("pr-sweep")
    if (root / CLAIMS_SWEEP_CONFIG_REL).is_file():
        # The claims-sweep surface (issue #837): the tree
        # carries the sweep's settings file — the tree's
        # opt-in to the claims sweep, the declaration the
        # sweep commands themselves read — so the
        # generation stands the sweep's workflow beside
        # the checks workflow. No job stands in the checks
        # workflow: the sweep is an actor over the repo's
        # issues, not a check.
        surfaces.add("claims-sweep")
    if (root / ISSUE_SORT_CONFIG_REL).is_file():
        # The issue-sort surface (issue #841): the tree
        # carries the sorter's settings file — the tree's
        # opt-in to the sorter, the declaration the sort
        # commands themselves read — so the generation
        # stands the sorter's workflow beside the checks
        # workflow. No job stands in the checks workflow:
        # the sorter is an actor over the repo's issues,
        # not a check.
        surfaces.add("issue-sort")
    if any(
        name.startswith("test_") and name.endswith(".py")
        for _dirpath, filenames in _walk(root)
        for name in filenames
    ):
        # The affected-tests surface (issues #844, #868):
        # the tree carries tests for the selection to
        # select among. A testless tree earns no job — the
        # selection would select nothing on every change,
        # a vacuous green.
        surfaces.add("affected-tests")

    # The coordination checks (issue #556): the shared
    # scenario profile's surfaces, earned by the profile AND
    # the coordination declaration the checks themselves
    # read (design/status.yaml) — over a tree without the
    # declaration each of the three fails in plain words, so
    # the profile alone wires no job. A scenario block naming
    # no profile is a problem, like every broken declaration.
    scenario_name, scenario_problem = scenarioprofile.recorded_scenario(root)
    if scenario_problem:
        problems.append(scenario_problem)
    elif scenario_name == "shared" and (root / STATUS_CONFIG_REL).is_file():
        surfaces.update(("claims", "decisions", "gates"))

    # The registry surfaces (issue #732): detected only in the
    # registry's own source tree — the tree that carries both
    # the committed surfaces and their generator. No adopter
    # tree carries the pair, so the surface, its (jobless)
    # place in the checks workflow, and its landing render
    # exist only where the surfaces are this generator's
    # to keep.
    if (
        (root / "generated" / generate.CATALOG_FILE).is_file()
        and (root / "generated" / generate.MCP_FILE).is_file()
        and (root / generate.SOURCE_MODULE_REL).is_file()
    ):
        surfaces.add("registry")

    return [key for key in SURFACE_ORDER if key in surfaces], problems


def _declares_routes(data: dict | None) -> bool:
    """Whether a parsed routes mapping declares agent routes
    or profiles under its boot section (issue #557): the route
    drift check's surface, earned by the declaration the check
    itself reads. A boot section whose declaration the reader
    refuses earns no surface here and adds no problem — the
    plain-words refusal is the drift check's and ``doc
    routes``' to give when they run; CI generation stands on
    the doors and caps declarations, as it did before the
    route set joined it."""
    if not isinstance(data, dict):
        return False
    try:
        declared, profiles = declared_routes(data)
    except RouteError:
        return False
    return bool(declared or profiles)


def _declares_doors(data: dict | None) -> bool:
    """Whether a parsed routes mapping declares any doors.

    The routing surfaces (contracts, load-graph) are earned by
    the doors section alone (issue #339): a routes file carried
    only for the caps layer's declarations declares no doors
    and earns neither surface. An empty section declares no
    doors either, and a misshapen one (a list, a scalar) is no
    doors — the reading ``prove load-graph`` itself gives the
    section, so detection and the check agree on the shape.
    """
    if not isinstance(data, dict):
        return False
    doors = data.get("doors")
    return isinstance(doors, dict) and bool(doors)


def renderable_surfaces(surfaces: list[str]) -> list[str]:
    """The surfaces among ``surfaces`` an auto-render can re-render."""
    return [
        key
        for key in SURFACE_ORDER
        if key in surfaces
        and (
            key in RENDER_COMMANDS
            or key in TREE_RENDER_SURFACES
            or key in SCRIPT_RENDER_COMMANDS
            or key in BENCHMARK_RENDER_SURFACES
            or key in WORKFLOWS_RENDER_SURFACES
        )
    ]


def job_surfaces(
    surfaces: list[str], form: CiForm = None
) -> list[str]:
    """The surfaces among ``surfaces`` that get a job in the workflow.

    In the coupled form a surface whose check an unconsumed
    toolset registers gets no job (issue #826): the surface
    is detected and reported, not wired.
    """
    unwired = unwired_surfaces(surfaces, form)
    return [
        key
        for key in surfaces
        if key not in NO_JOB_SURFACES and key not in unwired
    ]


def _declares_floor(root: Path) -> bool:
    """Whether the tree declares a language-version floor
    (issue #843): any project.godot (its feature version
    is a declaration by standing), or any pyproject.toml
    whose requires-python names a ``>=`` floor. The scan
    is textual — the check itself parses the declarations
    properly when it runs; detection only answers whether
    the declaration stands."""
    import re as _re

    for dirpath, filenames in _walk(root):
        if "project.godot" in filenames:
            return True
        if "pyproject.toml" in filenames:
            try:
                text = (dirpath / "pyproject.toml").read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if _re.search(r"requires-python\s*=\s*\"[^\"]*>=\s*\d+\.\d+", text):
                return True
    return False


def _has_typed_files(root: Path, roots: list[str], extensions: tuple[str, ...]) -> bool:
    """Whether any file of the configured types sits under the code roots.

    The only caller tests truthiness, so the walk stops at the first
    match instead of counting every typed file in the tree.
    """
    for rel in roots:
        base = root / rel
        if not base.is_dir():
            continue
        for dirpath, filenames in _walk(base):
            if any(name.lower().endswith(extensions) for name in filenames):
                return True
    return False


def _read_existing(target: Path) -> str | None:
    """The file's text, "" when unreadable, None when absent."""
    if not target.is_file():
        return None
    try:
        return target.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return ""  # unreadable counts as differing, never as matching


def _git_line(root: Path, *args: str) -> str | None:
    """One line of git output for the tree, or None where
    git cannot answer (no repo, no such ref, no git at
    all): the discovery below treats every silence alike."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def discover_default_branch(root: Path) -> str:
    """The tree's default branch name, discovered for
    generation (issue #1010).

    The generated workflows' push triggers name the default
    branch, so the name is discovered, never presumed — the
    changelog base discovery's discipline (changelog.py):
    the remote's own pointer first
    (``refs/remotes/origin/HEAD``), then the standing
    ``origin/main`` ref, then the checkout's own branch,
    and ``main`` where nothing stands to read. The name is
    stated in each generated file's header beside the
    trigger that carries it, and every generation
    re-discovers it, so a renamed default branch is a
    regeneration away, never a silent drift.
    """
    target = _git_line(
        root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"
    )
    if target:
        prefix = "refs/remotes/origin/"
        if target.startswith(prefix) and len(target) > len(prefix):
            return target[len(prefix):]
    if (
        _git_line(
            root, "rev-parse", "--verify", "--quiet",
            "refs/remotes/origin/main",
        )
        is not None
    ):
        return "main"
    own = _git_line(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if own:
        return own
    return "main"


def build_ci(
    root: Path, *, check: bool = False, force: bool = False, auto_render: bool = False,
    first_recording: bool = False,
) -> Found:
    """Generate (or, with ``check``, drift-read) a tree's CI workflow.

    With ``auto_render``, the auto-render workflow is generated
    beside the checks workflow when the tree carries a surface
    with a render, and the pair is written — or refused — as one:
    a differing file blocks both writes unless ``force``. Without
    the flag the auto-render file is never written and never
    blocks; in ``check`` mode an installed one is still read for
    drift, because its presence is the tree's opt-in.

    With ``first_recording`` — the starter's block-keeping act
    recorded the tree's platform in this same run (issue #946) —
    a differing file that matches the render under the
    previously-effective, unrecorded stated form is this
    generator's own earlier form: it is rewritten under the
    recorded stated form and named, instead of refusing the
    run as hand-maintained.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to set up CI for")
    surfaces, problems = detect_surfaces(root)
    form, guards, form_problems = detect_ci_form(root)
    for problem in form_problems:
        if problem not in problems:
            problems.append(problem)
    baseline_bases, base_problems = read_baseline_bases(root)
    for problem in base_problems:
        if problem not in problems:
            problems.append(problem)
    change_bases, change_problems = read_change_bases(root)
    for problem in change_problems:
        if problem not in problems:
            problems.append(problem)
    provisioning, provisioning_problems = read_provisioning(root)
    for problem in provisioning_problems:
        if problem not in problems:
            problems.append(problem)
    # The tree's recorded platform (issue #946): the runner
    # form follows it, and a platform with no
    # stated runner form refuses generation here, in
    # the same plain words, before anything is written.
    platform = platformfact.recorded_platform(root)
    try:
        platformfact.runner_form(platform)
    except ValueError as exc:
        problems.append(str(exc))
    # The tree's default branch (issue #1010): the generated
    # push triggers name it, so it is discovered here and
    # handed to every render below like the platform.
    default_branch = discover_default_branch(root)
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so no workflow "
            "was generated from them:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append(
            "Fix the declaration named above, then run "
            "`gameright setup ci` again. Nothing was written."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "surfaces": 0},
        )
    if not job_surfaces(surfaces, form):
        unwired = unwired_surfaces(surfaces, form)
        if unwired:
            lines = [
                "The tree's check surfaces stand, but in the "
                "tree's coupled form none of them wires a job: "
                "each surface's check is registered by a "
                "toolset the coupling declaration does not "
                "consume."
            ]
            lines += [_unwired_note(key) for key in unwired]
            lines.append(
                "Consume the toolsets named above in "
                "coupling.toml, then run `gameright setup ci` "
                "again. Nothing was written."
            )
        elif "deps" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's {DEPS_REL}.",
                DEPS_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "showcase" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's showcase site ({SHOWCASE_SCRIPT_REL} and "
                f"the {SHOWCASE_SITE_REL}/ it generates).",
                SHOWCASE_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "benchmark-summaries" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's benchmark summaries ({BENCHMARK_RUNNER_REL}/ "
                f"and the summaries under {BENCHMARK_RESULTS_REL}/).",
                BENCHMARK_SUMMARIES_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "workflows" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's generated CI workflows ({WORKFLOW_REL} and "
                f"{AUTORENDER_WORKFLOW_REL}).",
                WORKFLOWS_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        elif "baselines" in surfaces:
            lines = [
                f"The only check surface found under {root} is the "
                f"tree's prove size baselines "
                f"({', '.join(BASELINE_RELS)}).",
                BASELINES_NOTE,
                "There is nothing else to wire into CI yet. Adopt "
                "another surface (docs/adopting.md walks through "
                "them), then run `gameright setup ci` again. "
                "Nothing was written.",
            ]
        else:
            lines = [
                f"No GameRight check surfaces found under {root}: no "
                f"{CHANGELOG_REL} or {UNRELEASED_REL}/ (the changelog scheme), "
                f"no {ROADMAP_REL}, no {CODE_MAP_REL}, no {ROUTES_REL}, no "
                f"{TASKS_REL}/, no {DEPS_REL}, no {PROVE_RULES_REL}, no .gd "
                "files, and no code files under the tree's code roots.",
                "There is nothing to wire into CI yet. Adopt a surface first "
                "(docs/adopting.md walks through them), then run "
                "`gameright setup ci` again. Nothing was written.",
            ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "no-surfaces", "surfaces": len(surfaces)},
        )

    if (
        auto_render
        and not check
        and renderable_surfaces(surfaces)
        and "workflows" not in surfaces
    ):
        # Generating the pair establishes the landing
        # machinery the workflows surface states
        # (issue #738): the checks workflow this run writes
        # is born carrying the surface, so the generation
        # agrees with the drift read from the tree's first
        # landing — the generator's own output owes no
        # settle commit for its scoping comment.
        surfaces = [
            key for key in SURFACE_ORDER if key in surfaces or key == "workflows"
        ]

    renderable = renderable_surfaces(surfaces)
    gated = gated_surfaces(surfaces, guards, form)
    fields = {
        "workflow": WORKFLOW_REL,
        "autorender_workflow": AUTORENDER_WORKFLOW_REL,
        "sweep_workflow": SWEEP_WORKFLOW_REL,
        "surfaces": ",".join(surfaces),
        "form": _form_name(form),
        "gated": ",".join(gated),
        "unwired": ",".join(unwired_surfaces(surfaces, form)),
        "baseline_bases": ",".join(
            f"{key}={baseline_bases[key]}" for key in sorted(baseline_bases)
        ),
        "change_bases": ",".join(
            f"{key}={change_bases[key]}" for key in sorted(change_bases)
        ),
        "provisioning": provisioning_field(provisioning),
        "jobs": len(job_surfaces(surfaces, form)),
        "version": __version__,
        "changed": 0,
    }

    # (rel, fresh text, existing text) for each file this run manages.
    # The construction is a closure over the run's other inputs so
    # the differs classification below can render the same surfaces
    # under the previously-effective stated form (issue #946).
    def _managed(render_platform: str | None) -> list[tuple[str, str, str | None]]:
        prov = (
            provisioning
            if render_platform == platform
            else provisioning._replace(platform=render_platform or "linux")
        )
        built: list[tuple[str, str, str | None]] = [
            (WORKFLOW_REL, render_workflow(surfaces, __version__, form, guards, baseline_bases, change_bases, prov, render_platform, default_branch), _read_existing(root / WORKFLOW_REL))
        ]
        if auto_render and renderable:
            built.append(
                (
                    AUTORENDER_WORKFLOW_REL,
                    render_autorender_workflow(__version__, form, render_platform, default_branch),
                    _read_existing(root / AUTORENDER_WORKFLOW_REL),
                )
            )
        if "pr-sweep" in surfaces:
            # The sweep's workflow (issue #838) is managed
            # whenever the tree carries the sweep's settings —
            # no flag gates it: the settings file is the opt-in,
            # and the generation the file earns stands or drifts
            # with the checks workflow's own discipline.
            built.append(
                (
                    SWEEP_WORKFLOW_REL,
                    render_sweep_workflow(__version__, form, render_platform),
                    _read_existing(root / SWEEP_WORKFLOW_REL),
                )
            )
        if "claims-sweep" in surfaces:
            # The claims sweep's workflow (issue #837), on
            # the same discipline as the PR sweep's: the
            # settings file is the opt-in, and the generation
            # it earns is managed beside the checks workflow.
            built.append(
                (
                    CLAIMS_SWEEP_WORKFLOW_REL,
                    render_claims_sweep_workflow(__version__, form, render_platform),
                    _read_existing(root / CLAIMS_SWEEP_WORKFLOW_REL),
                )
            )
        if "issue-sort" in surfaces:
            # The issue sorter's workflow (issue #841), on
            # the same discipline: the settings file is the
            # opt-in, and the generation it earns is managed
            # beside the checks workflow.
            built.append(
                (
                    ISSUE_SORT_WORKFLOW_REL,
                    render_issue_sort_workflow(__version__, form, render_platform),
                    _read_existing(root / ISSUE_SORT_WORKFLOW_REL),
                )
            )
        return built

    managed = _managed(platform)

    if check:
        return _check_ci(root, managed, auto_render, renderable, fields, form, provisioning, platform, default_branch)

    differing = [rel for rel, text, existing in managed if existing is not None and existing != text]
    rewritten: list[str] = []
    if differing and first_recording and platform is not None and not force:
        # The run that records the platform for the first time
        # (the starter's block-keeping act, issue #946) changes
        # the stated form the standing files were generated
        # under: they were this generator's own form under the
        # previously-effective, unrecorded stated form. A file
        # matching that render is the generator's own earlier
        # form — it is rewritten under the recorded stated form
        # below and named in the lines — while a file matching
        # neither render is hand-maintained and still refuses.
        previous = {rel: text for rel, text, _e in _managed(None)}
        rewritten = [
            rel
            for rel, _text, existing in managed
            if rel in differing and existing is not None and previous.get(rel) == existing
        ]
        differing = [rel for rel in differing if rel not in rewritten]
    if differing and not force:
        lines = [
            f"{rel} already exists and differs from what this tree "
            "would generate, so it was left exactly as it is."
            for rel in differing
        ]
        lines.append(
            "If it is hand-maintained, keep it — nothing needs "
            "to change. To replace it with a fresh generation, "
            "run `gameright setup ci --force`. Nothing was written."
        )
        error = (
            "workflow-differs"
            if differing[0] == WORKFLOW_REL
            else "sweep-differs"
            if differing[0] == SWEEP_WORKFLOW_REL
            else "issue-sort-differs"
            if differing[0] == ISSUE_SORT_WORKFLOW_REL
            else "autorender-differs"
        )
        return Found(lines=lines, status="FAIL", fields={**fields, "error": error})
    if all(existing == text for _rel, text, existing in managed):
        lines = [
            f"{WORKFLOW_REL} is already the workflow this tree "
            f"and gameright {__version__} generate — already set up."
        ]
        if len(managed) > 1 and any(
            rel == AUTORENDER_WORKFLOW_REL for rel, _text, _existing in managed
        ):
            lines.append(
                f"{AUTORENDER_WORKFLOW_REL} is likewise current — "
                "the auto-render is set up too."
            )
        if any(rel == SWEEP_WORKFLOW_REL for rel, _text, _existing in managed):
            lines.append(
                f"{SWEEP_WORKFLOW_REL} is likewise current — "
                "the PR sweep is set up too."
            )
        if any(rel == CLAIMS_SWEEP_WORKFLOW_REL for rel, _text, _existing in managed):
            lines.append(
                f"{CLAIMS_SWEEP_WORKFLOW_REL} is likewise current — "
                "the claims sweep is set up too."
            )
        if any(rel == ISSUE_SORT_WORKFLOW_REL for rel, _text, _existing in managed):
            lines.append(
                f"{ISSUE_SORT_WORKFLOW_REL} is likewise current — "
                "the issue sorter is set up too."
            )
        if "deps" in surfaces:
            lines.append(DEPS_NOTE)
        if "showcase" in surfaces:
            lines.append(SHOWCASE_NOTE)
        if "benchmark-summaries" in surfaces:
            lines.append(BENCHMARK_SUMMARIES_NOTE)
        if "baselines" in surfaces:
            lines.append(BASELINES_NOTE)
        if "workflows" in surfaces:
            lines.append(WORKFLOWS_NOTE)
        if "pr-sweep" in surfaces:
            lines.append(PR_SWEEP_NOTE)
        if "affected-tests" in surfaces:
            note = provisioning_note(provisioning)
            if note:
                lines.append(note)
        lines += _unwired_notes(surfaces, form)
        lines += _form_notes(form, gated)
        return Found(lines=lines, status="PASS", fields=fields)

    written: list[tuple[str, bool]] = []  # (rel, overwrote an existing file)
    for rel, text, existing in managed:
        if existing == text:
            continue
        try:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        except OSError as exc:
            return Found(
                lines=[
                    f"The workflow could not be written to {root / rel}: "
                    f"{exc.strerror or exc}. The generation stopped "
                    "partway; re-run to complete it."
                ],
                status="FAIL",
                fields={**fields, "error": "write-failed", "changed": len(written)},
            )
        written.append((rel, existing is not None))

    lines = []
    for rel, overwrote in written:
        verb = "Regenerated" if overwrote else "Wrote"
        if rel == WORKFLOW_REL:
            if isinstance(form, CoupledForm):
                lines.append(
                    f"{verb} {WORKFLOW_REL}: one job per check surface below "
                    "(each job installs the coupled tree's toolsets and "
                    "reports the version they carry):"
                )
            elif isinstance(form, HomeForm):
                lines.append(
                    f"{verb} {WORKFLOW_REL}: one job per check surface below "
                    "(each job installs this checkout's own build and "
                    "reports its version and head):"
                )
            else:
                lines.append(
                    f"{verb} {WORKFLOW_REL}: one job per check surface below "
                    "(each job installs the latest published gameright and "
                    "reports the version it resolved):"
                )
            lines += [
                f"  {key}: {SURFACE_TITLES[key]}"
                for key in job_surfaces(surfaces, form)
            ]
            if "deps" in surfaces:
                lines.append(DEPS_NOTE)
            if "showcase" in surfaces:
                lines.append(SHOWCASE_NOTE)
            if "benchmark-summaries" in surfaces:
                lines.append(BENCHMARK_SUMMARIES_NOTE)
            if "baselines" in surfaces:
                lines.append(BASELINES_NOTE)
            if "workflows" in surfaces:
                lines.append(WORKFLOWS_NOTE)
            if "affected-tests" in surfaces:
                note = provisioning_note(provisioning)
                if note:
                    lines.append(note)
            lines += _unwired_notes(surfaces, form)
            lines += _form_notes(form, gated)
        elif rel == SWEEP_WORKFLOW_REL:
            lines.append(
                f"{verb} {SWEEP_WORKFLOW_REL}: on an hourly schedule "
                "and on manual dispatch it sweeps the repo's open "
                "pull requests with `gameright status pr-sweep`, "
                "naming the ones that cannot verify themselves and "
                "the stalled branches that stand cure-ready "
                "(settings: .github/pr-sweep.yml):"
            )
            lines.append(f"  pr-sweep: {SURFACE_TITLES['pr-sweep']}")
            lines.append(PR_SWEEP_NOTE)
        elif rel == CLAIMS_SWEEP_WORKFLOW_REL:
            lines.append(
                f"{verb} {CLAIMS_SWEEP_WORKFLOW_REL}: on claim "
                "events and on an hourly schedule it reconciles "
                "the repo's claim board to the claims ledger "
                "with `gameright status claims-event` and "
                "`gameright status claims-sweep` — the claimed "
                "and active labels following the live claims, "
                "lapses and collisions named on their issues "
                "(settings: .github/claims-sweep.yml):"
            )
            lines.append(f"  claims-sweep: {SURFACE_TITLES['claims-sweep']}")
            lines.append(CLAIMS_SWEEP_NOTE)
        elif rel == ISSUE_SORT_WORKFLOW_REL:
            lines.append(
                f"{verb} {ISSUE_SORT_WORKFLOW_REL}: on issue "
                "events and on an hourly schedule it sorts the "
                "repo's open issues with `gameright status "
                "issue-event` and `gameright status issue-sort` "
                "— the row: label cache following the derivation "
                "records, the default desk applied where no "
                "desk stands, each act named on its issue "
                "(settings: .github/issue-sort.yml):"
            )
            lines.append(f"  issue-sort: {SURFACE_TITLES['issue-sort']}")
            lines.append(ISSUE_SORT_NOTE)
        else:
            lines.append(
                f"{verb} {AUTORENDER_WORKFLOW_REL}: on every push to the "
                "default branch it re-renders the tree's generated "
                "surfaces and commits any changes back, so they never "
                "sit stale on the default branch:"
            )
            lines += [
                f"  {key}: {render_display(key)}" for key in renderable
            ]
        if overwrote:
            lines.append("The previous file was overwritten (--force).")
    for rel in rewritten:
        lines.append(
            f"{rel}: re-stated — the standing file was this "
            "generator's own form under the previously-effective, "
            "unrecorded stated form, and this run records the "
            f"tree's platform ({platform}) for the first time, so "
            "the file is rewritten under the recorded stated form."
        )
    if auto_render and not renderable:
        lines.append(
            "Auto-render: this tree carries no surface with a render "
            "to keep fresh (the roadmap render, the code-map sync, "
            "the showcase script, the benchmark recorders and the "
            "CI workflows' regeneration are the ones today, and "
            "the registry render in the registry's own source "
            "tree), "
            f"so no {AUTORENDER_WORKFLOW_REL} was generated."
        )
    lines.append(
        "The files are yours from here: edit them freely, and run "
        "`gameright setup ci --check` any time to see the drift "
        "from a fresh generation."
    )
    return Found(
        lines=lines, status="PASS", fields={**fields, "changed": len(written)}
    )


def _check_ci(
    root: Path,
    managed: list[tuple[str, str, str | None]],
    auto_render: bool,
    renderable: list[str],
    fields: dict,
    form: CiForm = None,
    provisioning=None,
    platform: str | None = None,
    default_branch: str = "main",
) -> Found:
    """The drift read for ``build_ci``: every managed file, reported."""
    checks = list(managed)
    if len(checks) == 1:
        # The auto-render file is not a managed expectation on
        # this run (no flag, or a flag on a tree with nothing to
        # render): an installed one still joins the read — its
        # presence is the tree's opt-in — but a missing one is
        # simply not part of this tree's setup.
        existing = _read_existing(root / AUTORENDER_WORKFLOW_REL)
        if existing is not None:
            if renderable:
                checks.append(
                    (AUTORENDER_WORKFLOW_REL, render_autorender_workflow(__version__, form, platform, default_branch), existing)
                )
            else:
                checks.append((AUTORENDER_WORKFLOW_REL, "", existing))

    deviations, deviation_problems = read_deviations(root)
    if deviation_problems:
        lines = [
            f"The tree's declared CI deviations "
            f"({DECLARATIONS_REL}) could not be read, so the "
            "drift read cannot judge against them:"
        ]
        lines += [f"  problem: {problem}" for problem in deviation_problems]
        lines.append(
            "Fix the declaration named above, then run the "
            "check again. Nothing was written."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={**fields, "error": "deviations-unreadable"},
        )
    by_file: dict[str, list] = {}
    for deviation in deviations:
        by_file.setdefault(deviation.file, []).append(deviation)

    lines: list[str] = []
    error: str | None = None
    checked_files: set[str] = set()
    in_effect_all: list = []
    for rel, text, existing in checks:
        if existing is None:
            lines.append(f"No workflow at {rel} under {root}.")
            lines.append(
                "Run `gameright setup ci"
                + (" --auto-render" if rel == AUTORENDER_WORKFLOW_REL else "")
                + "` (without --check) to generate it. Nothing was written."
            )
            error = error or (
                "workflow-missing"
                if rel == WORKFLOW_REL
                else "sweep-missing"
                if rel == SWEEP_WORKFLOW_REL
                else "autorender-missing"
            )
        elif text == "" and existing is not None:
            lines.append(
                f"{rel} is installed, but this tree no longer carries "
                "a surface with a render for it to keep fresh, so a "
                "fresh generation would not produce it."
            )
            lines.append(
                "Delete the file, or restore the surface it served. "
                "Nothing was written."
            )
            error = error or "autorender-stale"
        elif by_file.get(rel):
            judgement = judge_workflow(
                rel, text, existing, by_file[rel], __version__
            )
            lines += judgement.lines
            if judgement.error:
                error = error or judgement.error
            in_effect_all += judgement.in_effect
            checked_files.add(rel)
        elif existing == text:
            lines.append(
                f"{rel} is what this tree and gameright "
                f"{__version__} would generate — no drift."
            )
            checked_files.add(rel)
        else:
            lines.append(
                f"{rel} differs from what this tree and "
                f"gameright {__version__} would generate: the tree's "
                "check surfaces or the generating version have moved "
                "since it was written, or it was edited by hand."
            )
            lines.append(
                "Hand edits are yours to keep — the file is owned "
                "once generated. To regenerate instead, run "
                "`gameright setup ci --force`. Nothing was written."
            )
            error = error or (
                "workflow-stale"
                if rel == WORKFLOW_REL
                else "sweep-stale"
                if rel == SWEEP_WORKFLOW_REL
                else "autorender-stale"
            )
            checked_files.add(rel)
    unchecked = unchecked_deviations(deviations, checked_files)
    if unchecked:
        lines += unchecked
        error = error or "deviation-stale"
    if auto_render and not renderable:
        lines.append(
            "Auto-render: this tree carries no surface with a render "
            "to keep fresh, so no auto-render workflow is expected."
        )
    if "deps" in fields["surfaces"].split(","):
        lines.append(DEPS_NOTE)
    if "showcase" in fields["surfaces"].split(","):
        lines.append(SHOWCASE_NOTE)
    if "benchmark-summaries" in fields["surfaces"].split(","):
        lines.append(BENCHMARK_SUMMARIES_NOTE)
    if "baselines" in fields["surfaces"].split(","):
        lines.append(BASELINES_NOTE)
    if "workflows" in fields["surfaces"].split(","):
        lines.append(WORKFLOWS_NOTE)
    if "pr-sweep" in fields["surfaces"].split(","):
        lines.append(PR_SWEEP_NOTE)
    if "affected-tests" in fields["surfaces"].split(","):
        note = provisioning_note(provisioning)
        if note:
            lines.append(note)
    if "claims-sweep" in fields["surfaces"].split(","):
        lines.append(CLAIMS_SWEEP_NOTE)
    if "issue-sort" in fields["surfaces"].split(","):
        lines.append(ISSUE_SORT_NOTE)
    lines += _unwired_notes(fields["surfaces"].split(","), form)
    gated_field = fields.get("gated", "")
    lines += _form_notes(
        form, gated_field.split(",") if gated_field else []
    )
    if in_effect_all:
        fields = {
            **fields,
            "deviations": ",".join(
                f"{d.file}:{d.job}:{d.action}" for d in in_effect_all
            ),
        }
    if error:
        return Found(lines=lines, status="FAIL", fields={**fields, "error": error})
    return Found(lines=lines, status="PASS", fields=fields)


# the auto-render runner: what the generated workflow invokes
# ---------------------------------------------------------------------------

def render_autorender_workflow(
    version: str,
    form: CiForm = None,
    platform: str | None = None,
    default_branch: str = "main",
) -> str:
    """The auto-render workflow text, as `version` generates it.

    The text is the same for every tree of a form: which
    renders run is a runtime decision
    (:func:`auto_render_run` detects the tree's surfaces when
    it runs), so the file only fixes the trigger, the install
    in the tree's form (issue #806: a coupled consumer's
    runner installs from the coupled tree, like its checks),
    and the runner invocation. The trigger is the checks
    workflow's one discipline (issue #1010): the push
    trigger names the tree's default branch, discovered by
    the caller and handed in like the platform, so a push
    to any other branch draws no run — and the job carries
    no ref guard, so no admitted event stands the job up
    only to skip it. The permissions carry the delivery's
    two forms (issue #1012): contents write for the direct
    push, pull-requests write for the landing-cure pull
    request the runner opens when the default branch is
    protected. The render step's env carries the token
    beside the branch (issue #1113): the runner shells out
    to `gh` for that pull request, and `gh` in an Actions
    workflow runs only with GH_TOKEN in its environment —
    the permission alone does not reach the process. The
    header also denominates the workflow files' route
    (issue #1185): a run never pushes one itself, so the
    seat route stands where a consumer reads the form.
    """
    lines = [
        f"# Generated by `gameright setup ci --auto-render` (gameright {version}):",
        "# keep this tree's generated surfaces fresh on the default branch.",
        "#",
        "# On every push to the default branch this workflow re-renders the",
        "# tree's generated surfaces (today: the roadmap's ROADMAP.md, README",
        "# block and roadmap-badge.json, the code map's tick coverage,",
        "# reconciled by `doc code-map sync`, the prove size baselines in",
        "# design/, re-derived from the landed tree by `prove baselines",
        "# --save --landing-with HEAD`, the showcase site in site/,",
        "# regenerated by the tree's own tools/showcase.py, the benchmark",
        "# summaries in benchmarks/results/, regenerated by the tree's own",
        "# benchmarks/runner recorders, the CI workflows themselves",
        "# (.github/workflows/gameright.yml and this file), regenerated",
        "# by the tree's own setup ci generator — and, in the registry's",
        "# own source tree, the registry surfaces generated/catalog.md",
        "# and generated/mcp_tools.json, regenerated from the tree's own",
        "# code)",
        "# and commits any changes back; a run",
        "# that changes nothing no-ops, which is also what stops the",
        "# workflow's own push from looping. Each run renders twice and",
        "# commits only when the second pass changes nothing further — the",
        "# regeneration is verified idempotent on the landed tree. This",
        "# is the one generated",
        "# workflow that writes; the checks workflow stays read-only. To stop",
        "# the auto-render, delete this file. `gameright setup ci --check`",
        "# reports this file's drift from a fresh generation.",
        "#",
        "# Trigger discipline (issue #1010): the push trigger",
        f"# names this tree's default branch ({default_branch}),",
        "# discovered when this file was generated, so a push",
        "# to any other branch draws no run here; a manual",
        "# dispatch runs on the ref it is dispatched against.",
        "# Regenerate (`gameright setup ci --force`) if the",
        "# default branch is renamed.",
        "#",
        "# Delivery form (issue #1012): the commit a run makes",
        "# lands by direct push where the branch allows it; on",
        "# the protected default branch the runner pushes it to",
        "# the standing cure branch (autorender/landing-cure)",
        "# and makes a landing-cure pull request from it stand,",
        "# so the fixed point is restored by a merge, never by",
        "# a push the branch must refuse. The render step's env",
        "# carries GH_TOKEN for that pull request (issue #1113):",
        "# the runner makes it through `gh`, which requires the",
        "# token in its environment.",
        "#",
        "# Workflow files (issue #1185): a run never pushes a",
        "# file under .github/workflows/ itself — the platform",
        "# refuses a workflow-file push from the job's own token",
        "# (GH013: the workflows right is an App permission that",
        "# token can never hold). A render that changes workflow",
        "# files lands everything else and names the held files",
        "# in its output; workflow files move by seat-carried",
        "# regeneration pull requests instead.",
        "name: GameRight auto-render",
        "",
        "on:",
        "  push:",
        f"    branches: [{default_branch}]",
        "  workflow_dispatch:",
        "",
        "permissions:",
        "  contents: write",
        "  pull-requests: write",
        "",
        "# Serialize runs: two pushes in quick succession queue instead of",
        "# racing to push the same branch.",
        "concurrency:",
        "  group: gameright-autorender",
        "  cancel-in-progress: false",
        "",
        "jobs:",
        "  autorender:",
        *_job_setup_steps(form, platform=platform),
        "      - name: Re-render the generated surfaces and commit any changes back",
        "        env:",
        "          BRANCH: ${{ github.ref_name }}",
        "          GH_TOKEN: ${{ github.token }}",
        *_run_lines(
            'python3 -m gameright.core.cisetup autorender --root . --branch "$BRANCH"'
        ),
    ]
    return "\n".join(lines) + "\n"



def render_sweep_workflow(
    version: str, form: CiForm = None, platform: str | None = None
) -> str:
    """The PR-sweep workflow text, as `version` generates it
    (issue #838).

    The sweep's own workflow, standing beside the checks
    workflow for a tree that carries the sweep's settings
    file: the text is the same for every tree of a form —
    what the sweep judges stands in the command and the
    tree's settings (.github/pr-sweep.yml, read from the
    checked-out tree at run time), so the file only fixes
    the triggers (an hourly schedule standing as a
    best-effort floor, and manual dispatch — the chartered
    wake is an external dispatch on the same cadence,
    issue #1128: the platform's schedule delivery is a
    fraction of the stated cadence, measured over the
    harness's own repo, and both triggers are ones no
    commit message can suppress), the least
    permissions the acts need, the install in the tree's
    form, and the invocation. The install is the checks
    jobs' own (issue #392): the latest published gameright
    at run time, its version reported before the sweep
    runs — so the workflow earns its first green at the
    first release that carries the sweep command, and
    every run names the version it swept with.
    """
    lines = [
        f"# Generated by `gameright setup ci` (gameright {version}): the",
        "# PR-verification sweep's workflow. Generated once, owned",
        "# thereafter — edit freely. `gameright setup ci --check` reports",
        "# the drift from a fresh generation; `--force` regenerates it.",
        "#",
        "# The wake (issue #1128): the schedule below is a",
        "# best-effort floor, not the chartered wake. Measured",
        "# over the harness's own repo, the platform delivered",
        "# only a small fraction of every scheduled workflow's",
        "# ticks — the PR sweep, the claims sweep and the watch",
        "# reconcile alike, a run every ~5–7 hours regardless of",
        "# the stated cadence — so a sweep that must speak",
        "# hourly is woken by an external dispatch on the same",
        "# cadence, a caller no commit message can reach",
        "# either. A delivered schedule tick is only extra",
        "# speech: the sweep's marker discipline makes a second",
        "# run read the first's state, never repeat it. A tree",
        "# with no external dispatcher gets the floor alone,",
        "# and states its own watch over the sweep's",
        "# last-run age, so the silence is itself visible.",
        "#",
        "# A pull request that cannot verify itself names itself",
        "# (issue #838): a suppression directive in a head commit's",
        "# message suppresses every workflow run for the push, and the",
        "# suppressed pull request still reads MERGEABLE/CLEAN. So the",
        "# sweep runs on a schedule and on manual dispatch — triggers no",
        "# commit message can reach — and reads the open pull requests",
        "# through the API: a head at zero check runs past its grace",
        "# window, or a head whose message carries a directive, gets a",
        "# named block comment and the block label (settings:",
        "# .github/pr-sweep.yml). The same pass reads head movement: a",
        "# conflicted, unverifiable, or settled-red non-draft head that",
        "# has not moved within the cure window is named cure-ready for",
        "# a cure worker, the owner's activity notwithstanding. The",
        "# sweep uses only the built-in GITHUB_TOKEN, and never checks",
        "# out or runs code from a pull request.",
        "name: GameRight PR sweep",
        "",
        "on:",
        "  schedule:",
        '    - cron: "15 * * * *"',
        "  workflow_dispatch:",
        "    inputs:",
        "      dry_run:",
        '        description: "Only print what the sweep would do (true or false)"',
        '        default: "false"',
        "",
        "permissions: {}",
        "",
        "# Serialize runs: two sweeps never act on the same repo at once.",
        "concurrency:",
        "  group: gameright-pr-sweep",
        "  cancel-in-progress: false",
        "",
        "jobs:",
        "  sweep:",
        "    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'",
        "    permissions:",
        "      contents: read",
        "      issues: write",
        "      pull-requests: read",
        "      checks: read",
        *_job_setup_steps(form, platform=platform),
        "      - name: Sweep the open pull requests",
        "        env:",
        "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
        *_run_lines("gameright status pr-sweep"),
    ]
    return "\n".join(lines) + "\n"


def render_claims_sweep_workflow(
    version: str, form: CiForm = None, platform: str | None = None
) -> str:
    """The claims-sweep workflow text, as `version`
    generates it (issue #837).

    The claims sweep's own workflow, standing beside
    the checks workflow for a tree that carries the
    sweep's settings file: two jobs under one
    concurrency group, so an event handling and a
    scheduled pass never act on the board at once.
    The event job runs `gameright status claims-event`
    on the events that can change claim state — a
    comment created (a claim or release block posted),
    an issue closed — and the sweep job runs
    `gameright status claims-sweep` on an hourly
    schedule and manual dispatch, the pass that sees
    what no event announces: a claim gone stale. What
    the commands judge stands in the commands and the
    tree's settings (.github/claims-sweep.yml, read
    from the checked-out tree at run time), so the
    file only fixes the triggers (the hourly schedule
    standing as a best-effort floor, and manual
    dispatch — the chartered wake is an external
    dispatch on the same cadence, issue #1147: the
    platform's schedule delivery is a fraction of the
    stated cadence, measured over the harness's own
    repo, and both triggers are ones no commit
    message can suppress), the least permissions the
    acts need, the install in the tree's form, and
    the invocations. The install is
    the checks jobs' own (issue #392): the latest
    published gameright at run time in the published
    form, the checkout itself in the home form (issue
    #902) — its version reported before the commands
    run, so every run names the version it acted
    with, and in the published form the workflow
    earns its first green at the first release that
    carries the sweep commands.
    """
    lines = [
        f"# Generated by `gameright setup ci` (gameright {version}): the",
        "# claims sweep's workflow. Generated once, owned thereafter —",
        "# edit freely. `gameright setup ci --check` reports the drift",
        "# from a fresh generation; `--force` regenerates it.",
        "#",
        "# The wake (issue #1147): the schedule below is a",
        "# best-effort floor, not the chartered wake. Measured",
        "# over the harness's own repo, the platform delivered",
        "# only a small fraction of every scheduled workflow's",
        "# ticks — the PR sweep, the claims sweep and the watch",
        "# reconcile alike, a run every ~5–7 hours regardless of",
        "# the stated cadence — so a sweep that must speak",
        "# hourly is woken by an external dispatch on the same",
        "# cadence, a caller no commit message can reach",
        "# either. A delivered schedule tick is only extra",
        "# speech: the sweep's own state discipline makes a",
        "# second run read the first's state, never repeat it.",
        "# A tree with no external dispatcher gets the floor",
        "# alone, and states its own watch over the",
        "# sweep's last-run age, so the silence is itself",
        "# visible.",
        "#",
        "# The claims ledger reads the board; this workflow is the",
        "# board-side half that reconciles it (issue #837): the",
        "# claimed and active labels following the live claims,",
        "# a lapsed claim's pool return named on its issue, a",
        "# collision named with",
        "# both claimants and lifted as it clears. The event job",
        "# handles the events that can change claim state as they",
        "# land; the sweep job walks the board hourly for what no",
        "# event announces — a claim gone stale. The commands judge",
        "# through the claims ledger itself, the same read the",
        "# shipped checks verify. The sweep uses only the built-in",
        "# GITHUB_TOKEN.",
        "name: GameRight claims sweep",
        "",
        "on:",
        "  issue_comment:",
        "    types: [created]",
        "  issues:",
        "    types: [closed]",
        "  schedule:",
        '    - cron: "35 * * * *"',
        "  workflow_dispatch:",
        "    inputs:",
        "      dry_run:",
        '        description: "Only print what the sweep would do (true or false)"',
        '        default: "false"',
        "",
        "permissions: {}",
        "",
        "# Serialize runs: an event handling and a scheduled pass",
        "# never act on the same board at once.",
        "concurrency:",
        "  group: gameright-claims-sweep",
        "  cancel-in-progress: false",
        "",
        "jobs:",
        "  event:",
        "    if: github.event_name == 'issue_comment' || github.event_name == 'issues'",
        "    permissions:",
        "      contents: read",
        "      issues: write",
        *_job_setup_steps(form, platform=platform),
        "      - name: Handle the claim event",
        "        env:",
        "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
        *_run_lines("gameright status claims-event"),
        "  sweep:",
        "    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'",
        "    permissions:",
        "      contents: read",
        "      issues: write",
        *_job_setup_steps(form, platform=platform),
        "      - name: Sweep the claim board",
        "        env:",
        "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
        *_run_lines("gameright status claims-sweep"),
    ]
    return "\n".join(lines) + "\n"


def render_issue_sort_workflow(
    version: str, form: CiForm = None, platform: str | None = None
) -> str:
    """The issue-sort workflow text, as `version`
    generates it (issue #841).

    The sorter's own workflow, standing beside the
    checks workflow for a tree that carries the
    sorter's settings file: two jobs under one
    concurrency group, so an event handling and a
    scheduled pass never act on the board at once.
    The event job runs `gameright status issue-event`
    on the events that can change an issue's sort
    state — an issue opened or edited, a comment
    created (a comment can carry the derivation
    record) — and the sweep job runs `gameright
    status issue-sort` on an hourly schedule and
    manual dispatch, the pass that sees what no
    event announces: a filing the event leg missed.
    What the commands judge stands in the commands
    and the tree's settings (.github/issue-sort.yml,
    read from the checked-out tree at run time), so
    the file only fixes the triggers, the least
    permissions the acts need, the install in the
    tree's form, and the invocations. The install is
    the checks jobs' own (issue #392): the latest
    published gameright at run time in the published
    form, the checkout itself in the home form
    (issue #902) — its version reported before the
    commands run, so every run names the version it
    acted with, and in the published form the
    workflow earns its first green at the first
    release that carries the sort commands.
    """
    lines = [
        f"# Generated by `gameright setup ci` (gameright {version}): the",
        "# issue sorter's workflow. Generated once, owned thereafter —",
        "# edit freely. `gameright setup ci --check` reports the drift",
        "# from a fresh generation; `--force` regenerates it.",
        "#",
        "# The rows check reads the board's row organization; this",
        "# workflow is the board-side half that applies it (issue",
        "# #841): the row: label cache following the derivation",
        "# records, the settings' default desk applied where no desk",
        "# stands, and a sort comment naming each act and the",
        "# suggested row where one derives. The event job handles an",
        "# issue's opening, editing or new comment as it lands; the",
        "# sweep job walks the board hourly for what no event",
        "# announces. The commands judge through the rows check's own",
        "# read, the same read the shipped check verifies. The sorter",
        "# uses only the built-in GITHUB_TOKEN.",
        "name: GameRight issue sort",
        "",
        "on:",
        "  issues:",
        "    types: [opened, edited]",
        "  issue_comment:",
        "    types: [created]",
        "  schedule:",
        '    - cron: "45 * * * *"',
        "  workflow_dispatch:",
        "    inputs:",
        "      dry_run:",
        '        description: "Only print what the sorter would do (true or false)"',
        '        default: "false"',
        "",
        "permissions: {}",
        "",
        "# Serialize runs: an event handling and a scheduled pass",
        "# never act on the same board at once.",
        "concurrency:",
        "  group: gameright-issue-sort",
        "  cancel-in-progress: false",
        "",
        "jobs:",
        "  event:",
        "    if: github.event_name == 'issues' || github.event_name == 'issue_comment'",
        "    permissions:",
        "      contents: read",
        "      issues: write",
        *_job_setup_steps(form, platform=platform),
        "      - name: Handle the sort event",
        "        env:",
        "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
        *_run_lines("gameright status issue-event"),
        "  sweep:",
        "    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'",
        "    permissions:",
        "      contents: read",
        "      issues: write",
        *_job_setup_steps(form, platform=platform),
        "      - name: Sort the issue board",
        "        env:",
        "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
        *_run_lines("gameright status issue-sort"),
    ]
    return "\n".join(lines) + "\n"


def _changed_paths(root: Path) -> list[str] | None:
    """Paths git reports changed (staged, unstaged, untracked).

    None when git cannot say. Rename/copy entries contribute both
    their paths.
    """
    code, out, _err = _git(root, "status", "--porcelain=v1", "-z")
    if code != 0:
        return None
    tokens = out.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if len(token) < 4:
            continue
        status, path = token[:2], token[3:]
        paths.append(path)
        if "R" in status or "C" in status:
            if i < len(tokens) and tokens[i]:
                paths.append(tokens[i])
            i += 1
    return paths


def _file_digest(root: Path, rel: str) -> str:
    """One changed path's content digest, for the idempotence read.

    An absent path digests as its absence, so a render that
    deletes a file and a render that re-creates it read
    differently.
    """
    path = root / rel
    if not path.is_file():
        return "<absent>"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _gh(root: Path, *argv: str, timeout: int = 60) -> tuple[int, str, str]:
    """Run one gh command in ``root``: (exit code, stdout, stderr).

    The GitHub-API sibling of the shared git runner, under the
    same never-raises contract: a spawn failure (no gh on the
    path, a timeout) reads as exit code 1 with the cause in
    stderr, so the caller degrades on the code.
    """
    try:
        proc = subprocess.run(
            ["gh", *argv],
            cwd=root,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", f"gh could not run: {exc}"
    return proc.returncode, proc.stdout, proc.stderr


def _github_slug(root: Path) -> str | None:
    """The ``owner/repo`` slug of the tree's origin, or None.

    Read from the raw remote configuration, never the
    transport-expanded URL, and only for a GitHub origin: the
    protection read and the pull-request delivery speak to
    GitHub through gh, and a tree whose origin lives anywhere
    else keeps the plain direct-push form.
    """
    code, out, _err = _git(root, "config", "--get", "remote.origin.url")
    if code != 0:
        return None
    url = out.strip()
    at = url.find("github.com")
    if at < 0:
        return None
    rest = url[at + len("github.com"):].lstrip(":/")
    if rest.endswith(".git"):
        rest = rest[:-4]
    parts = rest.split("/")
    if len(parts) != 2 or not all(parts):
        return None
    return f"{parts[0]}/{parts[1]}"


def _branch_protected(root: Path, slug: str, branch: str) -> bool | None:
    """Whether ``branch`` carries protection on GitHub.

    True when the protection read answers, False when GitHub
    answers that the branch is not protected, None when the
    read itself could not be made (no gh, no auth, no network)
    — an unknown the caller resolves from a refused push's own
    text instead of guessing.
    """
    code, _out, err = _gh(
        root, "api", f"repos/{slug}/branches/{branch}/protection"
    )
    if code == 0:
        return True
    if "404" in err or "not protected" in err.lower():
        return False
    return None


def _push_refused_for_protection(err: str) -> bool:
    """Whether a push error is GitHub's protection refusal."""
    return "GH006" in err or "protected branch" in err.lower()


WORKFLOW_PATH_PREFIX = ".github/workflows/"


def _is_workflow_path(path: str) -> bool:
    """Whether a changed path is a workflow file (issue #1185).

    The platform guards the files under ``.github/workflows/``
    separately from the rest of the repository: a push that
    creates or updates one is refused unless the pushing
    identity holds the workflows right, and the auto-render
    job's own token can never hold it. The push set is split
    on exactly this prefix — the platform's own line.
    """
    return path.startswith(WORKFLOW_PATH_PREFIX)


def _push_refused_for_workflows(err: str) -> bool:
    """Whether a push error is the workflows-permission refusal.

    GitHub's GH013 refusal (issue #1185), named beside the
    protection refusal (GH006): the words are the platform's
    own — refusing to allow the pushing identity to create
    or update a workflow file without the workflows
    permission. The phrase is unique to this refusal.
    """
    return "create or update workflow" in err


def _held_lines(held: list) -> list:
    """The run-output lines naming a render's held workflow files.

    Empty when nothing was held: no render names a hold it
    did not make. The lines name the seat route — workflow
    files move by seat-carried regeneration pull requests —
    so a reader of the run meets the cure where the hold is
    named, not in a later failure.
    """
    if not held:
        return []
    lines = [
        "Workflow files the render changed are held out of "
        "the delivery (issue #1185): the run's own token "
        "cannot hold the workflows right (GH013), so "
        "workflow files move by seat-carried regeneration "
        "pull requests. They stand changed in the working "
        "tree for that route:"
    ]
    lines += [f"  held: {path}" for path in held]
    return lines


def _workflows_refusal_lines(stage_words: str, err: str) -> list:
    """A GH013 refusal's failure lines: the class and its cure.

    ``stage_words`` names the push that was refused, in the
    caller's own sentence shape. The refusal is stated as
    what it is — the delivery identity lacks the workflows
    right — with the seat route as the cure, instead of the
    bare push-failed the hub first met (issue #1185).
    """
    lines = [
        f"{stage_words} was refused with GitHub's "
        "workflows-permission refusal (GH013): the identity "
        "the delivery pushes under cannot create or update "
        "a workflow file — the workflows right is an App "
        "permission the job's own token can never hold, and "
        "no permissions block can grant it. Workflow files "
        "move by seat-carried regeneration pull requests "
        "(issue #1185); a render's own workflow files are "
        "held out of its push for that route, so a refusal "
        "here means a workflow file reached the push by a "
        "route outside that split — an older generated form, "
        "or a surface this runner does not split."
    ]
    lines += [f"  git: {line}" for line in err.splitlines() if line.strip()]
    return lines


def _cure_pr_body(held: list) -> str:
    """The landing-cure pull request's body, held files named.

    The standing body, plus — only when the render held
    workflow files out of the delivery — a section naming
    them and their route (issue #1185): a pull request that
    lands a partial render says so on its face, and an
    empty section does not print.
    """
    if not held:
        return CURE_PR_BODY
    section = (
        "\n\nHeld out of this delivery (issue #1185): the "
        "render also changed workflow files, which the run's "
        "own token cannot push (GH013 — the workflows right "
        "is an App permission the job's token can never "
        "hold). They move by a seat-carried regeneration "
        "pull request:\n"
        + "\n".join(f"- {path}" for path in held)
    )
    return CURE_PR_BODY + section


def _deliver_via_pr(
    root: Path,
    *,
    branch: str,
    render_words: str,
    rendered: list,
    changed: list,
    skipped_lines: list,
    idempotent_line: str,
    held: list,
) -> Found:
    """Deliver the just-made render commit as a landing-cure PR.

    The commit stands at HEAD. It is pushed — forced, because
    the cure branch exists only to carry the newest cure — to
    the standing cure branch, and a pull request from that
    branch into ``branch`` is made to stand through gh: created
    when none is open for the head, updated by the push when
    one is. A failure at either step is a stated FAIL
    (issue #1012): the cure branch never stands silently
    without its pull request. The render's held workflow
    files (issue #1185) are named in the run's lines and in
    the pull request's body: the commit never carries them,
    and the landing record says what it does not hold.
    """
    code, _out, err = _git(
        root, "push", "--force", "origin", f"HEAD:refs/heads/{CURE_BRANCH}"
    )
    if code != 0:
        if _push_refused_for_workflows(err):
            lines = _workflows_refusal_lines(
                f"The push to the cure branch {CURE_BRANCH}", err
            )
            lines.append(
                "The commit is in the local tree; no "
                "landing-cure pull request stands."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={
                    "error": "push-refused-workflows",
                    "branch": branch,
                    "committed": 1,
                    "cure_branch": CURE_BRANCH,
                    "stage": "cure-push",
                },
            )
        lines = [
            f"The regenerated files were committed locally as "
            f"\"{COMMIT_MESSAGE}\", and {branch} is protected, "
            f"but the push to the cure branch {CURE_BRANCH} did "
            "not succeed, so no landing-cure pull request "
            "stands:"
        ]
        lines += [f"  git: {line}" for line in err.splitlines() if line.strip()]
        lines.append(
            "The commit is in the local tree; push it to "
            f"{CURE_BRANCH} and open the pull request by hand, "
            "or fix the cause and re-run."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "error": "pr-open-failed",
                "branch": branch,
                "committed": 1,
                "cure_branch": CURE_BRANCH,
                "stage": "cure-push",
            },
        )
    pr_ref = None
    code, out, _err = _gh(
        root, "pr", "list", "--head", CURE_BRANCH,
        "--state", "open", "--json", "number,url",
    )
    if code == 0:
        try:
            entries = json.loads(out or "[]")
        except ValueError:
            entries = []
        if entries:
            pr_ref = str(entries[0].get("url") or entries[0].get("number"))
    if pr_ref is None:
        code, out, err = _gh(
            root, "pr", "create", "--base", branch, "--head", CURE_BRANCH,
            "--title", CURE_PR_TITLE, "--body", _cure_pr_body(held),
        )
        if code != 0:
            lines = [
                f"The regenerated files stand on the cure branch "
                f"{CURE_BRANCH}, but the landing-cure pull "
                f"request into {branch} could not be created:"
            ]
            lines += [f"  gh: {line}" for line in err.splitlines() if line.strip()]
            lines.append(
                f"Open the pull request from {CURE_BRANCH} into "
                f"{branch} by hand — the branch state is: pushed, "
                "no pull request standing."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={
                    "error": "pr-open-failed",
                    "branch": branch,
                    "committed": 1,
                    "cure_branch": CURE_BRANCH,
                    "stage": "pr-create",
                },
            )
        pr_ref = out.strip()
    lines = [
        f"Ran {render_words} and committed the regenerated "
        f"files; {branch} is protected, so the commit stands "
        f"as a landing-cure pull request from {CURE_BRANCH} "
        f"({pr_ref}):",
        idempotent_line,
    ]
    lines += skipped_lines
    lines += [f"  regenerated: {path}" for path in changed]
    lines += _held_lines(held)
    fields = {
        "branch": branch,
        "renders": ",".join(rendered),
        "committed": 1,
        "delivery": "pull-request",
        "pr": pr_ref,
        "cure_branch": CURE_BRANCH,
        "files": ",".join(changed),
    }
    if held:
        fields["held"] = ",".join(held)
    return Found(lines=lines, status="PASS", fields=fields)


def auto_render_run(root: Path, *, branch: str | None = None) -> Found:
    """Re-render a tree's generated surfaces; commit and push any change.

    This is the whole of the auto-render workflow's behaviour, kept
    here — not in YAML shell — so it is testable: the generated
    workflow only installs the latest gameright and invokes this
    through ``python3 -m gameright.core.cisetup autorender``.

    The run refuses, in plain words and before changing anything,
    when the tree is not a git working tree with an ``origin`` to
    push to, when no target branch can be named, or when the tree
    already carries uncommitted changes — the commit it makes must
    hold regenerated files and nothing else. After rendering, a
    clean tree is a PASS no-op (that is the loop guard); a dirty
    tree is staged wholesale — the pre-render cleanliness check is
    what makes "wholesale" mean exactly "what the renders
    produced" — committed under the tool's identity, and pushed
    to ``branch``. The delivery has two forms (issue #1012):
    where the branch allows a direct push, the push stands as
    it always has; on the protected default branch of a GitHub
    tree — where branch protection refuses the push by
    construction — the commit is delivered as a landing-cure
    pull request from the standing cure branch instead, so the
    fixed point is restored by a merge. Protection is read
    through gh before the push, and a push refused with
    GitHub's protection text falls back to the same route when
    the read could not be made.

    The push set excludes the workflow files (issue #1185):
    a push that creates or updates a file under
    ``.github/workflows/`` is refused (GH013) unless the
    pushing identity holds the workflows right, and the job's
    own token can never hold it — so the commit the run makes
    holds every regenerated file except the workflow files,
    a render carrying them lands the rest and names the held
    files in its output (and in the landing-cure pull
    request's body, on that route), and the workflow files
    move by seat-carried regeneration pull requests. A push
    that still meets the refusal — a route outside the
    split — fails under its own named class beside the
    protection refusal.

    Since #733 the run renders twice, and since #1257 the two
    passes stand on one board: the roadmap render derives its
    items' states from the live board, so the first pass
    captures the board it read (the render's --board-records-out
    snapshot) and the second pass renders against that same
    board — a board that moves mid-run is the next run's news,
    not a second pass moving settled surfaces. The second
    pass must change nothing the first did not already
    settle — the same changed
    paths, byte for byte — or the run FAILs and commits nothing.
    That is the landing verification the PR-time freshness tax
    used to approximate: the regeneration is proved idempotent on
    the landed tree itself, not taxed per change.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to auto-render")
    down = git_stand_down(
        root, "The auto-render",
        "the render-commit-push cycle — there is no git "
        "history to commit the re-rendered surfaces to",
    )
    if down is not None:
        return down
    code, out, _err = _git(root, "rev-parse", "--is-inside-work-tree")
    if code != 0 or out.strip() != "true":
        return Found(
            lines=[
                f"{root} is not a git working tree, so there is no "
                "branch for an auto-render to commit back to. "
                "Nothing was rendered or committed."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    code, _out, _err = _git(root, "remote", "get-url", "origin")
    if code != 0:
        return Found(
            lines=[
                "This tree's git has no `origin` remote, so a "
                "regenerated surface would have nowhere to push. "
                "Add the remote, then run the auto-render again. "
                "Nothing was rendered or committed."
            ],
            status="FAIL",
            fields={"error": "no-origin"},
        )
    if branch is None:
        code, out, _err = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
        branch = out.strip() if code == 0 else ""
        if not branch or branch == "HEAD":
            return Found(
                lines=[
                    "No branch was named and the checkout is not on "
                    "one (detached HEAD), so the auto-render cannot "
                    "tell where its commit belongs. Pass --branch. "
                    "Nothing was rendered or committed."
                ],
                status="FAIL",
                fields={"error": "no-branch"},
            )

    surfaces, problems = detect_surfaces(root)
    if problems:
        lines = [
            "The tree's check surfaces could not be read, so "
            "nothing was rendered:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was rendered or committed.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "surfaces-unreadable", "branch": branch},
        )
    renderable = renderable_surfaces(surfaces)
    if not renderable:
        return Found(
            lines=[
                "This tree carries no surface with a render to keep "
                "fresh (the roadmap render, the code-map sync, the "
                "size baselines' landing derivation, the "
                "showcase script, the benchmark recorders and the "
                "CI workflows' regeneration are the ones today, "
                "and the registry render in the registry's own "
                "source tree), so the auto-render "
                "has nothing to do here. Nothing was rendered or "
                "committed."
            ],
            status="FAIL",
            fields={"error": "nothing-to-render", "branch": branch},
        )

    # The coupled form's earning rule stands at the renders
    # too (issue #826): a CLI render dispatches through the
    # installed registry, so a render whose command an
    # unconsumed toolset registers cannot run in the coupled
    # install — it is skipped with a word in the run's lines,
    # never failed on as though the tree were broken. The
    # tree renders, the script renders and the workflows
    # render run the tree's own code or the generator
    # itself, so no consumed toolset stands under them.
    form, _form_guards, _form_problems = detect_ci_form(root)
    skipped_renders: list[str] = []
    if isinstance(form, CoupledForm):
        kept: list[str] = []
        for key in renderable:
            if (
                key in RENDER_COMMANDS
                and render_toolset(key) not in form.packages
            ):
                skipped_renders.append(key)
            else:
                kept.append(key)
        renderable = kept
    skipped_lines = [
        f"The {key} render did not run: the tree's coupling "
        f"declaration does not consume {render_toolset(key)}, "
        f"the toolset that registers `{render_invocation(key)}`, "
        "so the coupled install does not carry the command "
        "(issue #826). The surface's committed copy stands "
        "as it was."
        for key in skipped_renders
    ]

    before = _changed_paths(root)
    if before is None:
        return Found(
            lines=[
                "git could not report this tree's state, so the "
                "auto-render cannot promise its commit would hold "
                "only regenerated files. Nothing was rendered or "
                "committed."
            ],
            status="FAIL",
            fields={"error": "git-status-failed", "branch": branch},
        )
    if before:
        lines = [
            "The tree already has uncommitted changes, and an "
            "auto-render commit must hold regenerated files and "
            "nothing else, so nothing was rendered:"
        ]
        lines += [f"  changed: {path}" for path in before]
        lines.append("Commit or stash them first, then run the auto-render again.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "tree-dirty", "branch": branch},
        )

    # The CLI renders dispatch through the CLI itself — the same
    # code path `gameright doc roadmap render` takes — so what CI
    # runs is what a user runs. Imported here: the CLI is resolved
    # when the run happens, never at this module's import time.
    # Four renders take no CLI path. A TREE_RENDER_SURFACES render's
    # input is the running code's registry itself, so it dispatches
    # through the tree's own generator instead
    # (generate.run_tree_generate), which also verifies the
    # regeneration clean — a failed verification is a failed
    # render, and nothing commits. The script renders (the
    # showcase) are the tree's own tools, run with the running
    # interpreter as subprocesses: the tool is the tree's, and it
    # runs where no toolset is installed, so there is no CLI path
    # for it to take. The benchmark-summaries render is a set of
    # the tree's own tools on the same terms — every recorder
    # under benchmarks/runner, run by run_benchmark_renders. The
    # workflows render is the generator's own output: it
    # dispatches through the tree-regeneration entry above,
    # which runs the tree's own generator where the tree
    # carries its source and verifies the pair clean.
    from . import cli

    def run_one_render(
        key: str,
        board_snapshot: Path | None = None,
        board_pass: int = 0,
    ) -> tuple[int, str]:
        """One surface's render: (exit code, its output)."""
        if key in TREE_RENDER_SURFACES:
            ok, out_lines = generate.run_tree_generate(root)
            return (0 if ok else 1), "\n".join(out_lines)
        if key in WORKFLOWS_RENDER_SURFACES:
            ok, out_lines = run_tree_workflows(root)
            return (0 if ok else 1), "\n".join(out_lines)
        if key in BENCHMARK_RENDER_SURFACES:
            return run_benchmark_renders(root)
        if key in SCRIPT_RENDER_COMMANDS:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(root / SCRIPT_RENDER_COMMANDS[key]),
                    "--root",
                    str(root),
                ],
                capture_output=True,
                text=True,
            )
            return proc.returncode, proc.stdout + proc.stderr
        argv = [*RENDER_COMMANDS[key], "--root", str(root)]
        if key == "roadmap" and board_snapshot is not None:
            # One board per run (issue #1257): the roadmap
            # render derives its items' states from the live
            # board, so two passes reading the board minutes
            # apart are two renders of two boards whenever an
            # issue moves in between — the second pass then
            # "moves" surfaces the first had settled, and the
            # run fails render-not-idempotent on the board's
            # movement, not the render's. The first pass
            # captures the board it read; the second renders
            # against that same board.
            if board_pass == 2:
                argv += ["--board-records", str(board_snapshot)]
            else:
                argv += ["--board-records-out", str(board_snapshot)]
        buffer = io.StringIO()
        with tempfile.TemporaryDirectory(
            prefix="gameright-autorender-"
        ) as logs:
            try:
                code = cli.main(argv, stream=buffer, log_root=Path(logs))
            except SystemExit:
                code = 2
        return code, buffer.getvalue()

    def run_renders(
        board_snapshot: Path | None = None, board_pass: int = 0,
    ) -> Found | None:
        """One full render pass; a FAIL Found, or None on success."""
        for key in renderable:
            code, output = run_one_render(key, board_snapshot, board_pass)
            if code != 0:
                tail = [
                    line for line in output.splitlines() if line.strip()
                ]
                lines = [
                    f"`{render_invocation(key)}` did not succeed, so "
                    "nothing was committed. Its output ended:"
                ]
                lines += [f"  {line}" for line in tail[-5:]]
                return Found(
                    lines=lines,
                    status="FAIL",
                    fields={
                        "error": "render-failed",
                        "branch": branch,
                        "surface": key,
                    },
                )
        return None

    # The two passes stand on one board (issue #1257): the
    # roadmap render derives from the live board, so the first
    # pass captures the board it read into a snapshot the
    # second pass renders against — the passes are compared
    # as two renders of the same input, never of two boards.
    with tempfile.TemporaryDirectory(
        prefix="gameright-autorender-board-"
    ) as board_dir:
        board_snapshot = Path(board_dir) / "board-records.json"
        failed = run_renders(board_snapshot, board_pass=1)
        rendered = list(renderable)
        changed = None
        changed_again = None
        unsettled: list[str] = []
        if failed is None:
            changed = _changed_paths(root)
        if failed is None and changed is not None:
            # The idempotence pass (#733): render again over
            # the tree the first pass just produced. A
            # regeneration that cannot settle — a second pass
            # that moves a path the first did not, or moves
            # one further — is not a landing; fail and commit
            # nothing rather than push a surface the next run
            # would move again.
            first_digests = {
                path: _file_digest(root, path) for path in changed
            }
            failed = run_renders(board_snapshot, board_pass=2)
            if failed is None:
                changed_again = _changed_paths(root)
            if changed_again is not None:
                second_digests = {
                    path: _file_digest(root, path)
                    for path in changed_again
                }
                unsettled = sorted(
                    path
                    for path in set(first_digests) | set(second_digests)
                    if first_digests.get(path) != second_digests.get(path)
                )
    if failed is not None:
        return failed
    if changed is None:
        return Found(
            lines=[
                "git could not report this tree's state after "
                "rendering, so nothing was committed — the rendered "
                "files are in the working tree, uncommitted."
            ],
            status="FAIL",
            fields={"error": "git-status-failed", "branch": branch},
        )
    if changed_again is None:
        return Found(
            lines=[
                "git could not report this tree's state after the "
                "second render pass, so nothing was committed — "
                "the rendered files are in the working tree, "
                "uncommitted."
            ],
            status="FAIL",
            fields={"error": "git-status-failed", "branch": branch},
        )
    if unsettled:
        lines = [
            "The regeneration did not settle: a second render pass "
            "over the tree the first pass produced changed files "
            "again, so the surfaces are not idempotent and nothing "
            "was committed:"
        ]
        lines += [f"  unsettled: {path}" for path in unsettled]
        lines.append(
            "The rendered files are in the working tree, "
            "uncommitted. A render that moves its own output is a "
            "defect in the render or its source — fix it, then "
            "run the auto-render again."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "error": "render-not-idempotent",
                "branch": branch,
                "files": ",".join(unsettled),
            },
        )
    idempotent_line = (
        "Idempotence verified: a second render pass over the "
        "landed tree changed nothing further."
    )

    render_words = ", ".join(f"`{render_invocation(key)}`" for key in rendered)
    if not changed:
        lines = []
        if rendered:
            lines.append(
                f"Ran {render_words}: every generated surface was "
                "already fresh, so there is nothing to commit."
            )
        lines += skipped_lines
        lines.append(idempotent_line)
        return Found(
            lines=lines,
            status="PASS",
            fields={"branch": branch, "renders": ",".join(rendered), "committed": 0},
        )

    # The push-set split (issue #1185): the commit holds
    # every regenerated file except the workflow files,
    # which the run's own token can never push (GH013).
    # Idempotence above covered the whole changed set, held
    # files included — a render whose workflow output never
    # settles still fails before anything commits.
    held = sorted(path for path in changed if _is_workflow_path(path))
    pushable = [path for path in changed if not _is_workflow_path(path)]
    if not pushable:
        lines = [
            f"Ran {render_words}: the render changed only "
            "workflow files, which stand outside the run's "
            "own push, so there is nothing for the run to "
            "commit.",
            idempotent_line,
        ]
        lines += skipped_lines
        lines += _held_lines(held)
        return Found(
            lines=lines,
            status="PASS",
            fields={
                "branch": branch,
                "renders": ",".join(rendered),
                "committed": 0,
                "held": ",".join(held),
            },
        )

    code, _out, err = _git(root, "add", "--", *pushable)
    if code == 0:
        code, _out, err = _git(
            root,
            "-c",
            f"user.name={COMMIT_NAME}",
            "-c",
            f"user.email={COMMIT_EMAIL}",
            "commit",
            "-m",
            COMMIT_MESSAGE,
        )
    if code != 0:
        lines = [
            "Rendering changed files, but the commit did not "
            "succeed, so nothing was pushed. The rendered files "
            "are in the working tree."
        ]
        lines += [f"  git: {line}" for line in err.splitlines() if line.strip()]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "commit-failed", "branch": branch},
        )
    # The delivery (issue #1012): a direct push where the
    # branch allows it; on the protected default branch the
    # push is refused by construction, so the commit goes by
    # the landing-cure pull-request route. The protection read
    # runs first so a protected branch never pays the doomed
    # push; a read that could not be made leaves the decision
    # to the push's own refusal text.
    slug = (
        _github_slug(root)
        if branch == discover_default_branch(root)
        else None
    )
    protected = (
        _branch_protected(root, slug, branch) if slug is not None else None
    )
    if protected:
        return _deliver_via_pr(
            root,
            branch=branch,
            render_words=render_words,
            rendered=rendered,
            changed=pushable,
            skipped_lines=skipped_lines,
            idempotent_line=idempotent_line,
            held=held,
        )
    code, _out, err = _git(root, "push", "origin", f"HEAD:refs/heads/{branch}")
    if code != 0:
        if _push_refused_for_workflows(err):
            lines = _workflows_refusal_lines(
                f"The push to {branch}", err
            )
            lines.append(
                "The commit is in the local tree; nothing "
                "was delivered."
            )
            return Found(
                lines=lines,
                status="FAIL",
                fields={
                    "error": "push-refused-workflows",
                    "branch": branch,
                    "committed": 1,
                },
            )
        if slug is not None and _push_refused_for_protection(err):
            return _deliver_via_pr(
                root,
                branch=branch,
                render_words=render_words,
                rendered=rendered,
                changed=pushable,
                skipped_lines=skipped_lines,
                idempotent_line=idempotent_line,
                held=held,
            )
        lines = [
            f"The regenerated files were committed locally as "
            f"\"{COMMIT_MESSAGE}\", but the push to {branch} did "
            "not succeed:"
        ]
        lines += [f"  git: {line}" for line in err.splitlines() if line.strip()]
        lines.append("Push the commit, or fix the cause and re-run.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"error": "push-failed", "branch": branch, "committed": 1},
        )
    lines = [
        f"Ran {render_words} and committed the regenerated "
        f"files back to {branch} (\"{COMMIT_MESSAGE}\"):",
        idempotent_line,
    ]
    lines += skipped_lines
    lines += [f"  regenerated: {path}" for path in pushable]
    lines += _held_lines(held)
    fields = {
        "branch": branch,
        "renders": ",".join(rendered),
        "committed": 1,
        "files": ",".join(pushable),
    }
    if held:
        fields["held"] = ",".join(held)
    return Found(lines=lines, status="PASS", fields=fields)


def ci(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup ci``."""
    down = github_stand_down(
        _root(ctx), "The CI setup", CI_STAND_DOWN_DISABLES,
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = build_ci(
        _root(ctx),
        check=bool(getattr(ctx.args, "check", False)),
        force=bool(getattr(ctx.args, "force", False)),
        auto_render=bool(getattr(ctx.args, "auto_render", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.cisetup``: the module as a script.

    Two subcommands: the auto-render workflow's step, and the
    workflows regeneration the landing machinery dispatches
    into a tree's own generator. The workflow YAML the command
    generates installs the latest gameright and invokes this,
    so everything the workflow does beyond plumbing is
    :func:`auto_render_run`, under the usual RESULT contract.
    """
    parser = argparse.ArgumentParser(
        prog="gameright.core.cisetup",
        description="The scripted half of `gameright setup ci`.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser(
        "autorender",
        help="Re-render the tree's generated surfaces and commit "
        "any changes back (the auto-render workflow's step).",
    )
    run.add_argument("--root", default=".", help="Tree to re-render (default: this directory).")
    run.add_argument(
        "--branch",
        default=None,
        help="Branch to push the commit to (default: the checked-out branch).",
    )
    regen = sub.add_parser(
        "workflows",
        help="Regenerate the tree's generated CI workflows from "
        "its own generator and verify the regeneration clean "
        "(the landing regeneration for the workflows surface).",
    )
    regen.add_argument("--root", default=".", help="Tree to regenerate the workflows for (default: this directory).")
    args = parser.parse_args(argv)

    def body(out: contract.Reporter) -> tuple[str, dict]:
        if args.action == "workflows":
            found = regenerate_workflows(Path(args.root))
        else:
            found = auto_render_run(Path(args.root), branch=args.branch)
        for line in found.lines:
            out.line(line)
        return found.status, dict(found.fields)

    return contract.run(body)


if __name__ == "__main__":
    sys.exit(main())
