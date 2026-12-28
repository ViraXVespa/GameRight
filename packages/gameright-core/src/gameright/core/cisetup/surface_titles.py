from __future__ import annotations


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
    "registry": "registry surfaces (regenerated at commit time; freshness read by the generated-surfaces job)",
    "baselines": "size baselines (re-derived at commit time; freshness read by the generated-surfaces job)",
    "workflows": "CI workflows (regenerated at commit time; freshness read by the generated-surfaces job)",
    "pr-sweep": "PR-verification sweep (its own scheduled workflow, no check job)",
    "claims-sweep": "claims sweep (its own event + scheduled workflow, no check job)",
    "issue-sort": "issue sort (its own event + scheduled workflow, no check job)",
}


DEPS_NOTE = (
    "deps: the tree carries a deps declaration, and no job was wired for "
    "it (issue #361) — `gameright prove deps` proves a machine "
    "is set up for the tools (the declared external programs "
    "actually installed — this tree's own declaration included, "
    "judged merged with the toolsets' declarations), and a "
    "stock CI runner is never that machine, so the job would "
    "be red from its first run without saying anything about "
    "this tree. Run it on a set-up machine instead."
)


SHOWCASE_NOTE = (
    "showcase: the tree carries a generated site (tools/showcase.py "
    "and the sources it renders from), and no job of its own was "
    "wired for it (issue #736) — the site is derived content, an "
    "unversioned instance (issue #1747) materialized wherever it "
    "is read: the pages workflow regenerates it at deploy, and "
    "the generated-surfaces job's read (issue #1307) renders it "
    "in a scratch tree and judges the render's settle, there "
    "being no committed copy left to stale."
)


BASELINES_NOTE = (
    "baselines: the tree carries prove size baselines, and no "
    "job of their own was wired for them (issue #873) — a "
    "baseline's decisions stand as append-only records under "
    "state/baseline-records/ and its JSON file is their "
    "generated fold (issue #1747), unversioned and materialized "
    "wherever a reader stands, so no PR-time job judges a "
    "branch copy's freshness on its own and no merge ever "
    "meets in the fold; the checks judge the change against "
    "the base's records plus the change's own claims (their "
    "--change-base form), the pre-commit hook (`gameright "
    "setup hooks`) re-derives the baselines at commit time, "
    "and the generated-surfaces job's read (issue #1307) "
    "renders the fold in a scratch tree and judges its settle."
)


WORKFLOWS_NOTE = (
    "workflows: the tree carries the generated CI workflows "
    "(.github/workflows/gameright.yml and the sweep workflows "
    "beside it), and no job of their own was wired for them "
    "(issue #738) — the workflows are derived from the checks "
    "the tree carries; the pre-commit hook (`gameright setup "
    "hooks`) regenerates them at commit time from the tree's "
    "own generator, so a check-set change carries the "
    "generator's inputs, not its output, and their committed "
    "copies' freshness is the generated-surfaces job's read "
    "(issue #1307): the one verify-only read renders every "
    "declared surface and fails a stale copy by name. "
    "`gameright setup ci --check` is the drift read for the "
    "checks workflow itself."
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
