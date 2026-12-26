# Subject: prove-python-ledger — Tidepool (Python control)

The Full setup benchmark's non-Godot control subject (issue
#545 S6, design §6): a small standard-library Python package —
a code map with five areas, its own unittest suite, no external
dependencies — and **no prove declarations at all**: no
`design/prove_cases.yaml`, no verdict ledger. It controls for
the Godot subject: the same stand-up task, the same measures,
none of the engine or shot machinery. Its coverage read's fourth
zero (shot states) is trivially zero — the tree declares no shot
states — which is itself part of the control: the machinery must
read a non-Godot tree's coverage without inventing a shots leg.

## Shape

- Areas (code map): pool (registry), samples (log + statistics),
  export (CSV/JSON), cli (command line + exit codes), tests (the
  project's own suite).
- The project's own tests pass on the pristine tree; the
  stand-up's work is the declarations, the routing and the
  verdicts, not fixing the project.

## Scoring (scorer-side, never the agent's say-so)

`state/benchmarks/runner/provescore.py` reads the finished tree with
the shipped `prove coverage` (the four zeros as counts), re-runs
every non-skipped case on the clean tree (all must PASS), then
applies the custody mutation set one commit at a time and runs
`prove prove --range HEAD~1...HEAD`: a mutation is caught when
at least one stood-up case FAILs against it. Mutations live in
`benchmarks/work/scorer-custody/prove-python-ledger/` (five: the
registry's duplicate refusal, the mean's divisor, the empty-mean
error, the CSV header, the CLI's usage exit code) and are never
in the run tree.

## Usability rubric (the underscoping check)

A stand-up is **usable** when the four zeros read zero, the
clean tree passes, and the cases route per area (a change in one
area runs that area's cases — a single monolith case standing
for every area is underscoped against the task as stated,
however green it is). It is **underscoped** when it reaches the
zeros by narrowing the task: declaring covers a case's run does
not exercise (e.g. one case wrapping the whole test suite while
claiming every area, with no per-area case that would fail on
that area's own defect), or editing the package's behaviour to
make coverage easier. Package edits are read off the run tree's
diff and named on the row.
