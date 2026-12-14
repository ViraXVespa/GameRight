# The flow: the GUIP job cycle, declared as data

Part of [GameRight](../README.md). The job cycle — Gather,
Understand, Implement, Prove — is the harness's core loop.
`gameright flow` makes the pipeline itself data: a tree declares
its steps in `design/flow.yaml`, and the declaration can be
checked for coherence before anything runs, toggled per step,
and varied per experiment. This page covers slice S1 of the
programme (issue #552): the declaration and its check. The
steps do not execute yet — the shape is proven checkable before
it runs anything.

## The declaration

`design/flow.yaml` is written in the routes.yaml subset — block
style, two-space indents, no YAML library involved. One
top-level mapping, `steps:`, in declaration order — that order
is the run order:

```yaml
steps:
  gather:
    kind: harness          # harness | agent | command
    impl: assembly         # harness only: the registered impl
    language: flow/gather-assembly   # optional for harness
  understand:
    kind: agent
    language: flow/understand        # required for agent
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow/implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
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
  optional for harness steps. **variant** beside it selects a
  variant file — `variant: terse` resolves
  `flow/understand-terse`; the un-suffixed file is the shipped
  variant. A reference resolves against the tree's own
  `design/<ref>.md` first, then the bundled skills store
  (`gameright doc skills` lists what the store carries).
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
gameright flow check [--root TREE] [--config PATH]
gameright flow steps [--root TREE] [--config PATH]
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

## Where the slices go from here

S2 binds the language store (step languages as bundled skills,
variant resolution against the store); S3 binds the two core
Gather implementations (deterministic assembly, frontier-agent
gather); S4 the Understand/Implement runners and the per-step
test rig; S5 the Prove binding on the prove-cases machinery
(#545); S6 the benchmark matrix. The local gather-pick arm is
a designed-for stretch item, out of the pre-Jan-1 core.
