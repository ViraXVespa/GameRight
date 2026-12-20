# The flow: the GUIP job cycle, declared as data

Part of [GameRight](../README.md). The job cycle — Gather,
Understand, Implement, Prove — is the harness's core loop.
`gameright flow` makes the pipeline itself data: a tree declares
its steps in `design/flow.yaml`, and the declaration can be
checked for coherence before anything runs, toggled per step,
and varied per experiment. This page covers slices S1–S5 of
the programme (issue #552): the declaration and its check,
the language store the steps' language lives in, the first
runnable step — the gather, under its two core arms — the
Understand/Implement runners that stand on its record, and
the Prove binding that closes the pipeline.

## The declaration

`design/flow.yaml` is written in the routes.yaml subset — block
style, two-space indents, no YAML library involved. One
top-level mapping, `steps:`, in declaration order — that order
is the run order. This is the shipped pipeline, declared
against the bundled language store:

```yaml
steps:
  gather:
    kind: harness          # harness | agent | command
    impl: assembly         # harness only: the registered impl
    language: flow-gather-assembly   # optional for harness
  understand:
    kind: agent
    language: flow-understand        # required for agent
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
    needs: [diff]
    produces: [verdicts]
stops:
  gather:
    failed: retry
  understand:
    failed: retry
  implement:
    failed: retry
  prove:
    fail:
      route: re-enter
      step: implement
    failed:
      route: park
      question: The prove binding itself failed — is the prove setup sound?
      recommendation: Read the failure in the run record before rerunning.
      default: Start a new run once the setup is repaired.
      deadline: Before the next run is scheduled.
    unproved:
      route: park
      question: Prove judged nothing — which case should have judged this change?
      recommendation: Name the missing case, then rerun prove.
      default: The run stands unproved and a new run is started.
      deadline: Before the change is called proved.
```

Each step names:

- **kind** — `harness` (a registered implementation), `agent`
  (an agent session driven by its language), or `command` (a
  declared command line, its `run:`).
- **impl** — harness steps only, and required there: one of the
  registered implementations (`assembly`, `prove-cases`,
  `prove-umbrella` at S1). A harness step is addable only once
  its implementation is registered; agent and command steps are
  addable by declaration alone, and that asymmetry stands on
  the declaration's face.
- **language** — a reference into the language store (a step's
  language is a bundled skill, #543): required for agent steps,
  optional for harness steps. The shipped steps' languages are
  bundled: `flow-gather-assembly` and `flow-gather-agent` (the
  gather step's two arms), `flow-understand`, `flow-implement`,
  `flow-prove` — so the shipped pipeline above resolves against
  a bare tree, no files of the tree's own needed. The store is
  flat (one file per skill, named by its stem), so bundled
  names take the `flow-<step>` form; a tree's own language file
  stands at `design/<ref>.md` under either shape of name and
  wins for its reference. **variant** beside a language selects
  a variant file — `variant: terse` resolves
  `flow-understand-terse`; the un-suffixed file is the shipped
  variant. The bundled variants are `flow-understand-terse` and
  `flow-gather-agent-terse`. An **experiment descriptor** (a
  file naming `variants: {step: variant}`, passed with
  `--experiment`) selects variants per step *without editing
  the declaration* — the benchmark arm's data form; the read
  names every selection it applied. Language is wording only:
  a step's contract lives in the declaration, and no language
  text can move it — which is what makes a variant delta a
  measurement rather than a rewiring. `gameright doc skills`
  lists what the store carries.
- **owner** — `harness` or `project`. A project's own steps
  route into the pipeline beside the harness's as ordinary data
  under the same rules (a project's issue triage, its PR
  closing policies). Undeclared, ownership derives from the
  name: the four shipped steps are the harness's, every other
  name is the project's. The check names each step's owner on
  its line.
- **needs / produces** — the artefact contract with the step's
  neighbours, over a closed vocabulary: `task`, `packet`,
  `approach`, `diff`, `verdicts`, `record`. A harness step
  whose impl carries a default contract (assembly produces the
  packet; the prove implementations take the diff and produce
  the verdicts) may omit the matching half.
- **enabled** — `false` takes the step out of the run, and the
  read says so by name: a skipped step is a recorded fact,
  never a silent absence. **why** is the free-text place its
  reason lives.

Two standing seeds open every run: `task` (the work the run
exists for) and `record` (the kept record). A declaration may
seed more with a top-level `inputs:` list.

## The check

```
gameright flow check [--root TREE] [--config PATH] [--experiment PATH]
gameright flow steps [--root TREE] [--config PATH] [--experiment PATH]
```

`flow check` reads the declaration and judges its coherence
before anything runs. PASS prints the assembled plan: each
step with its owner, kind, language, every need beside its
source (a seed, an earlier step, or a recorded absence), and
its produces. Where a step's language is one the flow
toggles govern (the understand and implement languages),
the plan line also names the text the declaration's
combination serves — `text served: its gather-off form` —
read from the declaration's own toggles, so the served set
is a fact of the declaration, not an inference from the
texts. The named toggle combinations are legal: gather
off (understand's input is the task alone; the plan records
`packet: none (gather off)`), understand off, implement off
(prove over an unchanged tree is a baseline capture), prove
off, and everything off except implement — the no-flow control
arm, declared in the same grammar as every other arm.

An incoherent declaration is refused in plain words, every
defect named: a step needing an artefact no seed or enabled
earlier step produces (a custom step needing `approach` with
understand off and no seeded approach is the canonical case —
the shipped steps carry registered tolerances for their
context artefacts; a project's own steps are held to the
strict rule), an artefact with two producers, a need only a
later step produces, an unknown kind, impl, artefact or
setting, a language that resolves in neither home. The same
refusal judges the declaration's stop half when one stands:
a routing table whose rows drift from the steps, or that
leaves a stop unrouted, is a defect of the declaration (the
stop-routing section below). No
declaration anywhere is *unverified*, never a pass: the check
renders no verdict over a pipeline it did not read.

`flow steps` renders the same read as the pipeline view — the
steps themselves, in order — for a reader who wants the
pipeline rather than a verdict.

## Running the gather

```
gameright flow gather [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--packet FILE]
```


The gather runs (S3) over the checked declaration — a
defective one runs nothing — and the run's task. Each run
writes its record under `flow-runs/<run-id>/`:
`record.json` (the task, the declaration, one entry per
step with its arm, state and artefact digests) and the
artefact files — the gather's is `packet.md`, the packet
the next steps consume. The record stands at the root,
not under `design/`, on purpose: the assembly sweeps the
tree's design documents, so a record kept there would
feed the next run its own prior packet. The arms:

- **assembly** — the step derives its targets from the
  task (the declared areas and routes it names) and
  assembles one `look context` packet per target into the
  artefact. Deterministic: the same tree and task assemble
  a byte-identical packet.
- **agent** — the step's language is the execution
  surface. The first invocation records the assignment
  (task, language text, the artefact's contracted path)
  with the step *awaiting*; the session gathers, and the
  completing invocation deposits its packet
  (`--packet FILE`) to be validated against the contract —
  present, non-empty — and sealed into the record. A
  session that deposits nothing records a failed step.

An experiment descriptor's `arms:` mapping selects the
gather's arm over the declaration's form — the benchmark's
arm-selection form. A disabled gather is recorded as
skipped, with its why; an arm that cannot complete records
a failed step, never a fabricated packet.

## Running understand and implement

```
gameright flow understand [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--approach FILE]
gameright flow implement [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--diff FILE]
```

Understand and Implement are agent steps (S4), and they run
under the same assignment-and-deposit contract as the
gather's agent arm, standing on the run record the gather
writes. `flow understand` consumes the task and the run's
packet and produces the approach artefact
(`flow-runs/<run-id>/approach.md`); `flow implement`
consumes the task and the approach and produces the diff
artefact (`diff.patch`). The first invocation records the
assignment — the task, the step's language text (variant
selection standing), its resolved inputs, the artefact's
contracted path — with the step *awaiting*; the session
works, and the completing invocation deposits its artefact
(`--approach` / `--diff`), validated against the contract —
present at the path, non-empty — and sealed into the record
with its digest. A session that deposits nothing records a
failed step, never a fabricated artefact.

Inputs are resolved from the record, by the plan the check
assembled. A producer standing *done* is consumed from its
sealed path. A producer the declaration disables gives the
recorded absence: with gather off, understand's input is
the task alone and the record says `packet: none (gather
off)`; with understand off, implement takes the approach as
none — and then, per its language, the task and the packet
are the whole brief, so the packet is resolved as the
brief's other half under the same rules. A producer still
awaiting, a producer failed, or a producer that has not run
in the run refuses the invocation in plain words, naming
the remedy — the input does not stand, and the runner does
not invent it. An awaiting step completes under the
language it was assigned: a variant changed since the
assignment refuses, naming both. A disabled step is
recorded as skipped, with its why.

## Running prove

```
gameright flow prove [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--timeout SECONDS]
```

Prove is a harness step (S5): its verdicts come from the
judging harness, so they stay comparable and stamped, and
the binding is direct to the prove-cases machinery (#545)
— the design's interim binding is unnecessary now that
its runner, ledger and derivation have landed. The record
names which registered implementation ran:

- **prove-cases** — selection is by the change, and the
  change is the run's own diff artefact: the changed paths
  (and the deletion/rename statuses a path pattern cannot
  see) are read out of the patch implement sealed, the
  case universe — declared ∪ derived — is routed over
  them, and the selected cases run through the shipped
  runner into the tree's verdict ledger
  (`design/prove-ledger.jsonl`). With the diff a recorded
  absence (implement off), the run is a baseline capture:
  every live case runs.
- **prove-umbrella** — the interim binding: the
  `prove prove` umbrella over the working tree, same
  ledger, plus the landing check at the finish when
  the tree carries a landing declaration — the step's
  verdict composes both halves, each half's RESULT on
  the record, a FAIL in either failing the step with
  the failing half named. A tree with no landing
  declaration runs the umbrella alone, and the record
  names the absence.

The product is the verdicts artefact
(`flow-runs/<run-id>/verdicts.md`), *read back from the
ledger* — each run case's latest row, with its failure
classes and the judging install's stamp — so the record's
outcome and the ledger's standing verdict are the same
fact read twice. Verdicts the runner could not record are
not verdicts: a failed step names the problem, and no
artefact is fabricated over them. The artefact carries
the coverage read's four zeros after the run, and its
outcome word is the run's prove verdict: **PASS** when
the judged cases all stand passed, **FAIL** with its
classes when any case fails or cannot run, **UNPROVED**
when nothing was judged. A disabled prove is recorded as
skipped with its why, and the run ends unproved.

## The corrective edit: one re-entry, bounded

A step in a terminal state is not re-run under the same
run — with exactly one exception, the discipline the
flow-prove skill's language states: **one corrective
edit, one re-entry, then stop**.

When the run's prove step stands done with a **FAIL**
verdict over a diff that stood (a baseline capture's FAIL
judges no implement attempt, and PASS and UNPROVED leave
nothing to answer), `gameright flow implement --run ID`
opens the re-entry instead of refusing:

- The correction is its own act in the record: a
  top-level `corrections` list — at most one entry, so
  the bound is structural — naming what it answers (the
  prove attempt-1 verdict, its failure classes, its
  sealed verdicts artefact). When the re-entered
  implement seals, the entry completes as `sealed` with
  the edit's footprint read out of the two diffs (the
  paths added, dropped, and kept); if the re-entered
  implement records failed, it completes as `unsealed` —
  no edit stands, and the bound is spent either way.
- The re-entered implement is the step's **attempt 2**:
  a new entry beside attempt 1, which stands closed and
  unmutated. Its assignment resolves attempt 1's declared
  inputs from the same sealed artefacts, plus the failed
  verdicts as a named additional input — the session sees
  exactly what failed. The task, the approach and the
  packet may not be rewritten. Its diff seals at
  `diff.2.patch`; attempt 1's `diff.patch` stands.
- Prove then reruns as **attempt 2** over the corrected
  diff — same binding, same selection rule — its verdicts
  at `verdicts.2.md`, attempt 1's artefact untouched. The
  verdict ledger is append-only and unchanged: the
  rerun's rows are new rows, read back the same way.
- A second FAIL is terminal for the run: both commands
  refuse, naming the spent bound. There is no second
  re-entry.

The discipline's counting is a read over the records,
not a counter kept beside them: `count_corrections` in
`gameright.core.flowrun` reads `flow-runs/*/record.json`
and reports how many runs stand, how many used their
corrective edit, how the reruns ended, and how many
corrections stand unsealed — naming any record it could
not read.

## The stop-routing table

The corrective edit above was built by hand, inside the
runner, because the flow declaration had no stop half.
The routing table is that half, as data: a top-level
`stops:` mapping beside `steps:` in `design/flow.yaml`,
one entry per step, one row per outcome, each row a
disposition. Atlas ADE's conductor routes its stops
through a table like this and is thanked in the
[credits](credits.md); GameRight's rows name steps and
outcomes from the declaration's own vocabulary rather
than command strings.

**The outcome vocabulary is the run record's.** Every
step can return `failed` — the step could not complete,
and its product does not stand. The prove step (the step
named `prove` carrying a prove implementation, the one
the prove binding runs) can additionally return a
verdict: `fail` (the step stands done and its verdict is
FAIL — a harness state is not a verdict, and the table
keeps the words distinct) and `unproved` (done, and
nothing was judged). The other record states are not
stops: done proceeds, a prove PASS proceeds, `skipped`
is a recorded absence the plan already accounts for, and
`awaiting` is the assignment state mid-contract,
completed by the same command's deposit.

**The dispositions are three:**

- **retry** — run the step once more. A bare word is the
  whole row; retry carries no payload, because its bound
  is its meaning.
- **re-enter** — re-enter a named step (`step:`),
  declared earlier than the row's own step: re-entry
  enters a step that has already run. The corrective
  edit is this table's canonical row — `prove/fail`
  routes to `re-enter implement` — and the runner's
  one-re-entry bound is the row's act.
- **park** — stop the run and put the stop to a person.
  A park row carries all four parts: a `question`, a
  `recommendation`, a `default` (what stands if no answer
  comes) and a `deadline` (when the answer is owed by). A
  park missing a part is refused — it is a hang with
  better manners.

**One row is built in and no declaration writes it: the
same stop twice parks.** A stop that returns after its
row's disposition is spent — the retry used, the
re-entry answered and the verdict still FAIL — parks,
with the stop itself as the question. A model never
loops on its own mistake; that rule is wound-evidence
from the prior art's collapse, and it is heeded whole.

**Coverage is the check's, and it is total over a
declared table.** When a declaration carries a table,
`flow check` proves every outcome every enabled step can
return carries a row — an unrouted stop is a defect of
the declaration, named by the check, not a hang a run
discovers. Drift refuses the same way: a row for a step
the declaration does not declare, or for an outcome the
step cannot return. A disabled step owes no rows (it
returns its recorded absence, not a stop); rows written
for one stand ready for its return. The check renders
the standing table on its face, rows in declaration
order; a declaration with no table stands as it always
has, and the read names the absence — the stops route by
no table until one is declared.

## The review: the opposite-route seat

A built diff is reviewed by a seat that is never the
builder's own engine by default. `gameright flow review`
seats the review of a run's standing implement attempt —
its sealed diff is the review's input — choosing the
reviewer from the profiles the tree declares under
boot.profiles in design/routes.yaml (see
[routes.md](routes.md)) by **route distance** from the
builder named with `--builder`:

- The reviewer must differ from the builder in engine or
  route. Among the declared profiles, the seat goes to
  the one whose capability vector differs from the
  builder's on the most axes; declaration order breaks a
  tie. That seat is the **opposite-route** disposition.
- When every other profile rides the builder's own route,
  the seat differs in engine alone — the
  **opposite-engine** disposition.
- When the roster names no profile but the builder, no
  opposite seat stands: the builder reviews its own work
  under the **same-engine** disposition — named on the
  record and in the output, never a silent fallback.

The choice and its reason are stated on the run's
record, in its `reviews` list: the builder and the seat
beside their routes and vectors, the disposition, the
axes the seat differs on, and the diff under review with
its digest and the attempt it seals. A run gets one
review; a review in a terminal state is not re-seated
under the same run.

The review runs under the same assignment-and-deposit
contract the agent steps run under. The first invocation
seats the reviewer and records the assignment, the review
*awaiting*; the completing invocation deposits the
reviewer's answer at the contracted path
(`flow-runs/<id>/review.md`, via `--verdict FILE`), read
under the verdict grammar ADE's review stage uses:

- **APPROVE on the first line** — the diff stands
  approved as it stands; what follows the first line is
  the reviewer's prose.
- **A patch** — the deposit is a unified diff: the
  review answers the diff with a change, and the record
  names the paths the patch carries.
- **Neither** — the deposit speaks no verdict, and the
  review records *failed*, naming the grammar it was
  owed. A session that deposits nothing, or an empty
  review, records a failed review the same way. No
  verdict is fabricated over a deposit that did not
  speak one.

```sh
gameright flow review --run ID --builder grok-build
# seat the review; the assignment names the seat, the
# diff under review, and the verdict's contracted path
gameright flow review --run ID --verdict review.md
# deposit the reviewer's answer and seal the verdict
```

## Where the slices go from here

S2 (landed) binds the language store: the step languages
above stand in the bundled skills store, variant resolution
runs against it by declaration and by experiment descriptor.
S3 (landed) binds the two core Gather implementations above.
S4 (landed) binds the Understand/Implement runners above
and the per-step test rig (declaration/refusal, record
schema, the Understand symptom/cause fixtures, the
Implement recorded-fixture replay). S5 (landed) binds the
Prove step above and its rig (verdict fidelity against the
ledger, the baseline capture, the no-setup tree, the
failing case's classes), and its named remainder — the
one-corrective-edit re-entry loop above — has landed
with it. S6 brings the benchmark matrix.
The local gather-pick arm is a stretch item, out of the
pre-Jan-1 core.
