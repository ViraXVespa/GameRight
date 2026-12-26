# Subject: flow-docs-survey — the docs/code-map subject (flow matrix, #552 S6)

- **Tree:** `tree/` beside this file — a tiny Python project,
  fabricated for the flow matrix in the design's subject shapes
  (base design §5: a docs/code-map change — the cheap end of the
  matrix, where a step whose cost exceeds its value on light
  tasks becomes visible). The starting tree stands unchanged in
  every run; each run works a fresh copy.
- **The gap:** `src/report.py` exists and is used, but stands in
  neither the code map nor the guide. The tree's own check
  (`tools/check_docs.py`) fails on the starting tree, naming
  exactly that.
- **GameRight version for trials:** the tree build under test
  (rows record `0.3.2+tree`); programme evidence only, under the
  #110/#188 bar.

## The job

See `job.md`. In one line: bring report into the code map and
the guide until the tree's docs-coverage check passes.
