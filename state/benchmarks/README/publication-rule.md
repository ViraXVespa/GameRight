## Publication rule

A number is **quotable** — usable on a public surface as
current evidence — only when its cell meets all of:

- **Replication:** ≥3 runs per arm (medians, per the aggregation
  rules; failed runs count in the success rate, never in a
  median).
- **Currency:** measured on the current published version line.
  The current published line is read from the repo's release
  record: the newest version heading in `CHANGELOG.md`.
  Older-version rows are the historical record, labelled with
  their version, never silently quoted as current.
- **Environment honesty:** the row's recorded environment is the
  one the claim describes — a CLI-only (†) cell supports a
  CLI-surface claim, not an MCP one; a verified row names its
  attach mechanism, and figures are never pooled across
  mechanisms without naming them.
- **Correctness first:** the cell's success rate stands beside
  every token figure; a cheaper-but-wrong cell claims nothing.

Until a stronger cell is quotable, public surfaces carry the
audit's qualified wording (the README's "Token efficiency —
the evidence, as it stands" section) rather than any blanket
number. Negative cells are published in the same record as
positive ones; a program that hides its negative cells has no
quotable numbers at all.
