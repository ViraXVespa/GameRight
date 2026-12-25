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
