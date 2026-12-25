## CI classification: `gameright prove classify`

The one classification derivation both workflows invoke
(issue #1966): no copied classify script stands in any
workflow, so the derivation a tree's board runs is the
derivation the tool carries.

```
gameright prove classify [--root <tree>] [--base <ref>]
    [--event <name>] [--files <a,b,...>]
```

- **The inputs** are the pull request's changed paths —
  derived from the base ref's merge-base diff, or named
  outright with `--files` — and the tree's own affected
  declaration, read through the same loader the selection
  uses (`design/affected.yaml` over prove's defaults).
- **The outputs** are the GitHub step outputs the
  workflows gate on: `tests` (the affected declaration's
  verdict over the change set), `wheels` (a package path
  stands in the set), `wheelhouse` (a package, the
  workflow itself, or the package-listing surface moved),
  and `indep` (the comma-joined short names of the
  packages whose declared dependency closure the change
  reaches). The classification itself is written to the
  step summary.
- **Every doubt stands the full run**: a non-pull-request
  event, an underivable or empty change set, or a change
  to the gating's own inputs (a full trigger) classifies
  everything true.
