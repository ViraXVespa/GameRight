# How GameRight Works — CI Forms


The CI forms system treats a project's CI workflow the way the rest of GameRight treats documents: as a stated form, generated and checked, rather than a hand-grown YAML file nobody fully owns. A workflow's steps, its provisions, and its deviations from the standard form are all stated where they can be read.

## Features

- **The workflow as a form** — CI is generated from the form, so what runs is what the form says.
- **Steps and provisions** — the workflow's steps and what it provisions are stated parts of the form.
- **Deviations, named** — where a project's CI departs from the standard form, the departure is recorded as a deviation, not smuggled in as an edit nobody declared.
- **The classify form** — a generated `changes` job classifies each pull request's changed paths, and the suite-running job's steps stand down inside it when a change is words alone; the classification fails safe to the full run, and no trigger path filter ever starves a required check.
- **Remainders, named** — the hand-owned workflows standing outside the generated set are recorded in the same register, each with its class and reason, so the register and the workflow files agree.

## How it interacts with the other systems

CI forms are the carrier: they take [prove](prove.md) and [setup](setup.md) into a consumer repo's GitHub Actions, so the checks prove runs and the setup setup generated actually execute on every pull request. [Watch](watch.md) then reads the state those runs produce.

**Deeper:** [protocol/closing-checks.md](../../protocol/closing-checks.md)
