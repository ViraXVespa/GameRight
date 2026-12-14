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
its produces. The named toggle combinations are legal: gather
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
setting, a language that resolves in neither home. No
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
judging harness, so they stay comparable and stamped. The
binding is direct to the prove-cases machinery (#545) —
the interim binding the design named is unnecessary now
that the case runner, the verdict ledger and derivation
have landed. Two registered implementations stand behind
the contract, and the record names which one ran:

- **prove-cases** — selection is by the change, and the
  change is the run's own diff artefact: the changed paths
  (and the deletion/rename statuses a path pattern cannot
  see) are read out of the patch implement sealed, the
  case universe — declared cases plus the ones derived
  from the tree's shot flows — is routed over them, the
  selected cases run through the shipped runner, and every
  verdict lands in the tree's verdict ledger
  (`design/prove-ledger.jsonl`) under the judging
  install's name. With the diff standing as a recorded
  absence (implement off), there is no change to select
  over and the run is a baseline capture: every live case
  in the universe runs.
- **prove-umbrella** — the interim binding, kept because
  the declaration still admits it: the `prove prove`
  umbrella over the tree's ruleset and cases, selected
  over the working tree the way the umbrella itself
  selects, its case verdicts in the same ledger.

The step's product is the verdicts artefact
(`flow-runs/<run-id>/verdicts.md`), and it is *read back
from the ledger*: after the run, the step takes each run
case's latest ledger row — the verdict, its failure
classes, the judging install's stamp — so the record's
outcome and the ledger's standing verdict are the same
fact read twice. Verdicts the runner could not record (no
judging install can be named, the ledger cannot be
written) are not verdicts: the step records a failed step
naming the problem, and no artefact is fabricated over
them. The artefact also carries the coverage read's four
zeros — uncovered areas, unrouted cases, unproved cases,
unreached shot states — taken after the run. The outcome
word is the run's prove verdict: **PASS** when the judged
cases all stand passed, **FAIL** with its failure classes
when any case fails or cannot run, **UNPROVED** when
nothing was judged — a tree with no prove setup records
exactly that, a completed step with an honest outcome,
never a crash dressed as a pass. A disabled prove is
recorded as skipped with its why, and the run ends
unproved on its face: a pipeline that ends at implement
never reads as proved.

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
failing case's classes). S6 brings the benchmark matrix.
The local gather-pick arm is a stretch item, out of the
pre-Jan-1 core.
