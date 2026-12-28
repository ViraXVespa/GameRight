## `gameright setup ci`: the classify form and the declared forms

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
