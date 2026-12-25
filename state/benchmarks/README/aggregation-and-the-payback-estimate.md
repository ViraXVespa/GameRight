## Aggregation and the payback estimate

- A subject's headline numbers are **medians across at least 3 runs per
  arm per prompt**. Fewer runs are reported as preliminary, with the run
  count shown. Prompts are never blended into one figure.
- **Savings per job** for a tier under a prompt = that prompt's WITHOUT
  median − the tier's median under the same prompt
  (successful runs; failed runs count in the success rate, never in a
  median that would flatter them — a tier whose runs mostly fail has no
  savings claim, whatever its tokens).
- **Break-even repetitions** for a tier = setup cost ÷ savings per job.
  This is an **estimate, not a promise**: it assumes savings stay roughly
  constant per similar job, which real work will violate in both
  directions. If savings are zero or negative, the summary says so —
  "no payback at current savings" — rather than printing a number.
