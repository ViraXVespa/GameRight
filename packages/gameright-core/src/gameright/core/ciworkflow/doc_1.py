from __future__ import annotations


DOC_1 = """The published form's prove-subcommand jobs carry one more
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

"""
