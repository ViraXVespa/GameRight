# Subject: flow-feature-ledger — the small-feature subject (flow matrix, #552 S6)

- **Tree:** `tree/` beside this file — a tiny Python ledger
  library, fabricated for the flow matrix in the design's subject
  shapes (base design §5: a small feature inside one mapped
  system, exercising Implement). The starting tree stands
  unchanged in every run; each run works a fresh copy.
- **The system:** one `Account` in `src/ledger.py`, with postings
  and a balance. Its standing suite predates the feature and
  judges only that existing behaviour survives.
- **GameRight version for trials:** the tree build under test
  (rows record `0.3.2+tree`); programme evidence only, under the
  #110/#188 bar.

## The job

See `job.md`. In one line: add account freezing — a frozen
account refuses postings until unfrozen.
