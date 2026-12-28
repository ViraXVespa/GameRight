## `gameright setup ci`: the tree's checks, wired into GitHub Actions

The checks are CI-ready — headless commands with exit codes — and
this command writes the wiring. It reads the tree, finds the check
surfaces the tree actually carries, and generates
`.github/workflows/gameright.yml` — one job per wired surface.
Every job installs the latest published gameright at run time
(issue #392: no generated file pins a consumer to the version
that generated it) and reports the version it resolved, in its
log and step summary, before its check runs:

- the **changelog scheme** (`CHANGELOG.md`, or entries under
  `changelog/unreleased/`) → a pull-request job running
  `doc changelog check` over the change set diffed against the PR
  base — the pattern GameRight's own `changelog-pr` workflow uses;
- `design/roadmap.yaml` → `doc roadmap check`;
- `design/code-map.md` → `doc code-map check`;
- `design/routes.yaml` → `prove contracts`, and the routing check
  itself, `prove load-graph` — the pair the starter's lay-down
  relies on, so the routing graph is CI-checked from day one
  (issue #141);
- `design/tasks/` → `doc task check`;
- code files under the tree's code roots → `prove file-cap`;
- any `.gd` file in the tree → `prove script-cap`;
- `design/prove_rules.yaml` → the diff-driven umbrella itself,
  `prove prove` over the PR range, in the changelog job's
  shape (pull-request only, shallow checkout, ref
  deepened to merge base): the tree declared its ruleset,
  so CI runs its selection. docs-size gets no job of its
  own — it is the flat INFO sweep, which cannot fail, so a
  job for it would be a
  vacuous green; its tier judgement rides the prove job, where
  the ruleset drives it. A carried deps declaration gets none either:
  `prove deps` proves a machine is set up for the tools (the
  declared external programs actually installed), and a stock
  CI runner is never that machine, so its job would be red from
  its first run without saying anything about the tree (issue
  #361) — the workflow says so in a comment where the job would
  have stood, and the check's home is a set-up machine.

The workflow fires on pull requests, on pushes to the default
branch, and on manual dispatch — one trigger discipline
(issue #1010). The push trigger names the tree's default
branch, discovered when the file is generated and stated
in its header, so a direct push to the default branch runs the
checks — the untested-landing hole (issue #334) stays closed —
while a push to any other branch draws no run at all: a pull
request head draws exactly one run set, never a second,
all-skipped twin beside its pull-request runs. The
pull-request trigger names no branch filter, so a stacked
pull request — one based on another pull request's branch —
draws the full run set by design, a state the generated header
names in the open. No job carries an event guard; the two
diff-driven jobs (changelog, prove) stay pull-request-only,
because the range they judge only exists on a pull request.

Each surface mirrors how its check decides applicability, so a
check that would only skip itself on the tree never gets a job; a
tree with no surfaces gets a plain-words refusal, not an empty
workflow. The file is generated once and owned thereafter: an
existing workflow that differs from a fresh generation is refused
rather than overwritten (unless `--force`), and `--check` is the
drift read — PASS while the installed file is what the current
tree and version would generate, FAIL when it is stale or
missing, never a write.

The drift read judges against the render *as deviated*
(issue #846). A tree whose copy of a generated workflow
deliberately differs — a generated job removed because the
check runs in the tree's own workflow, a job of the tree's own
added beside the generated ones — records the deviation in
`design/ci-deviations.toml`, one `[[deviation]]` entry per
job: its `job` key, its `action` (`removed` or `added`), its
`reason` in the tree's own words, and optionally the `file`
it stands in (the checks workflow by default). `--check` then
judges the file against the declared state — drift is what
differs from the render as deviated, not from the undeviated
render — and names the declarations in effect, with their
reasons, on a passing read. A declaration that stops matching
its record is itself a named finding and fails the read: the
render no longer emits the removed job, the generator now
emits the added one, or the deviation is not in effect in the
file. An entry without its reason is not a declaration, and a
declaration file that cannot be read refuses the read in
plain words — an unnamed deviation is the silent loss the
mechanism exists to end, so there is no blanket form of it.

The same file carries the tree's **remainder records**
(issue #1734): one `[[remainder]]` entry per hand-owned
workflow that stands outside the generated set and
interacts with it — its `file`, its `kind` (the
remainder's class in the tree's own words: a hand-owned
exception, a nightly form, a push- or closed-event
trigger class), and its `reason`. The drift read judges
them beside the deviations: each named file must stand in
the tree, the records in effect are named on a passing
read, and a record whose file has gone is a named stale
finding — the register and the tree's workflow files
agree, or the read says where they do not. A remainder
never enters the render; it is the register's account of
the hand-owned remainder, so a workflow carrying an
exception in its own header — an install pinned to a
partner's main line until a release carries its surface —
stands named in the register too, not only in the header.
Whether every hand-owned workflow in a tree carries its
record is a judgement the read cannot make; the record
stands for the workflows the tree has declared, and
declaring them is the tree's act.

Where the tree's affected-tests surface earns its job, the
generated workflow carries the **classify form**
(issue #1734), adopted from the harness repo's own
hand-written CI (issue #1399): a `changes` job stands
ahead of the jobs, diffs each pull request against its
base, and classifies the changed paths; the suite-running
job's steps stand down inside it when the change stands
entirely in the no-tests class (docs, markdown, the
changelog pool, repo meta files). The classification is
fail-safe — a non-pull-request event, an underivable or
empty change set, or a change to the gating's own inputs
(the workflow files, the manifests, the derivation's
declaration) stands the full run, and a push to the
default branch runs everything, as the standing backstop.
No trigger `paths:` filter stands anywhere: the scoping
lives inside the run, and the gated job always runs — its
closing step reports the stood-down sentence as its pass —
so a required context is never starved by a workflow that
never starts or a job that never runs (issue #1416). The
jobs the classification does not gate are named in the
generated header with their reasons: the prove umbrella
selects from the diff itself, the generated-surfaces read
is diff-scoped by its own form, and the remaining jobs are
the cheap gates, which run always.

A tree's declared form varies the generation (issue #806). A
**coupled consumer** — its `coupling.toml` names a gameright
partner it consumes — gets the coupling's CI form instead of
the published install: every job checks the partner out beside
the tree and installs its toolsets editable from that checkout
through the tree's own `tools/coupling.py`, so CI judges with
the partner's live main, exactly as a coupled workstation
does, and the version report names the partner's core dist.
The declaration's optional `[ci]` table names the interpreter
version the jobs run. A tree that **declares its guards** —
a guard registry in its `tools/affected_tests.py` — gets the
guard-gated shape for the plain jobs the registry names: a
gate step asks the guard tool whether the change touches the
surface's inputs, and a not-touched job reports a skip
verdict (a summary section, a warning, and a companion check
run) instead of running its check, so its green reads as a
skip, not a pass. Either declaration standing unreadable is a
plain-words refusal, like any broken declaration the command
stands on. [setup.md](../setup.md) gives the full account.

A tree carrying a surface with a render also gets the
generated-surfaces job: `gameright setup verify` (below) —
the one verify-only read over every declared surface —
stands in the checks workflow after the per-surface jobs,
so CI checks that committed generated files match their
sources and authors nothing. (The freshness half this
replaced — the auto-render workflow, which re-rendered the
surfaces on every push to the default branch and committed
the result back, by push or as a landing-cure pull request —
is retired, issue #1308: generation rides commits now,
through the pre-commit hook below. A standing
`.github/workflows/gameright-autorender.yml` is the
retirement's leftover, and `--check` names it as such.)
[setup.md](../setup.md) walks through the division.

```
gameright setup ci                  # generate .github/workflows/gameright.yml
gameright setup ci --check          # drift read only
```

Other CI systems get no generator: [setup.md](../setup.md) lists the
raw commands the workflow runs, so GitLab/Jenkins users wire the
same checks by hand.
