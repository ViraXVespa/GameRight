# Subject: flow-bug-vault — the bug-fix subject (flow matrix, #552 S6)

- **Tree:** `tree/` beside this file — a tiny Python vault library,
  fabricated for the flow matrix in the design's subject shapes
  (base design §5: a bug fix with a symptom/cause split, exercising
  Understand). The starting tree stands unchanged in every run;
  each run works a fresh copy.
- **The defect:** `Vault.post_batch` posts entries one by one, so a
  batch whose later entry is invalid leaves the earlier entries
  applied — the batch reports an error and the money has moved.
  The tree's own suite carries the failing test
  (`test_a_batch_with_a_bad_entry_posts_nothing`).
- **GameRight version for trials:** the tree build under test
  (rows record `0.3.2+tree`); programme evidence only, under the
  #110/#188 bar.

## The job

See `job.md`. In one line: make batch posting atomic — a batch
that raises posts nothing — with the rest of the vault's behaviour
unchanged.
