# How GameRight Works — Prove


Prove is GameRight's verification system: the checks that say whether a change is what it claims to be. It runs over a change range — what a branch or a pull request actually touched — and judges that range against the project's stated rules and baselines.

## Features

- **Range-scoped checks** — prove judges the change in front of it, not the whole repo on every run.
- **Baselines with reasoned raises** — size and growth limits stand as baselines; a baseline can move, but only by a raise that states its reason. The raise is a labelled confession, on the record.
- **File-cap and docs-size gates** — files and baselined documents that outgrow their caps fail the check until the growth is confessed by a raise or cut back.
- **Stated rules** — the prove rules stand in the project's design tree (`design/prove_rules.yaml`), where they can be read, not buried in the tool.

## How it interacts with the other systems

Prove judges pull requests in CI, carried there by the [CI forms](ci-forms.md); [watch](watch.md) is how its board verdicts are read. The baselines it enforces stand over the [design-doc system's](design-doc.md) tree — the docs baseline and file-cap baseline are this system's instruments laid over that one's documents.

**Deeper:** [docs/prove.md](../../docs/prove.md)
