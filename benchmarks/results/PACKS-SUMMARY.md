# Skill-pack benchmark summary

Rendered by `runner/packrecord.py render` from `packs.jsonl`. Do not edit by hand.

Rows from tree builds are programme evidence only; public claims wait for released-version measurements (the #110/#188 bar). Medians are over completed runs at n>=3; below that the runs are listed, not summarised. The conjunction denomination (pack against the sum of its singles, per dimension) is `packrecord.py compare` over these rows.

## Pack: full-flow

### full-flow-composite — configuration: full-flow-modified

- with-pack: 4 run(s); 0 of 4 runs complete.
- singles: flow-gather-agent: 3 run(s); median total tokens 775246 over 3 completed runs.
- singles: flow-gather-assembly: 3 run(s); 2 of 3 runs complete.
- singles: flow-implement: 3 run(s); median total tokens 609273 over 3 completed runs.
- singles: flow-prove: 3 run(s); median total tokens 414867 over 3 completed runs.
- singles: flow-understand: 3 run(s); 2 of 3 runs complete.
- singles: re-save-baseline: 3 run(s); median total tokens 463289 over 3 completed runs.
- singles: run-landing-check: 3 run(s); median total tokens 250138 over 3 completed runs.
- singles: verify-and-merge: 3 run(s); 1 of 3 runs complete.
- singles: write-changelog-entry: 3 run(s); median total tokens 413508 over 3 completed runs.

### full-flow-composite — configuration: modified

- with-pack: 5 run(s); 0 of 5 runs complete.

### full-flow-composite — configuration: unmodified

- with-pack: 12 run(s); 0 of 12 runs complete.
- without-pack: 9 run(s); 0 of 9 runs complete.
- singles: flow-gather-agent: 9 run(s); median total tokens 1.11161e+06 over 6 completed runs.
- singles: flow-gather-assembly: 9 run(s); median total tokens 453720 over 6 completed runs.
- singles: flow-implement: 4 run(s); median total tokens 654620 over 4 completed runs.
- singles: flow-prove: 4 run(s); median total tokens 376416 over 4 completed runs.
- singles: flow-understand: 6 run(s); median total tokens 418991 over 4 completed runs.
- singles: re-save-baseline: 4 run(s); median total tokens 175951 over 3 completed runs.
- singles: run-landing-check: 4 run(s); median total tokens 247553 over 3 completed runs.
- singles: verify-and-merge: 4 run(s); 1 of 4 runs complete.
- singles: write-changelog-entry: 4 run(s); 1 of 4 runs complete.

## Pack: landing

### landing-composite — configuration: landing-modified

- with-pack: 3 run(s); 0 of 3 runs complete.
- singles: re-save-baseline: 3 run(s); median total tokens 861945 over 3 completed runs.
- singles: run-landing-check: 3 run(s); median total tokens 315113 over 3 completed runs.
- singles: verify-and-merge: 3 run(s); median total tokens 314475 over 3 completed runs.
- singles: write-changelog-entry: 3 run(s); median total tokens 420027 over 3 completed runs.

### landing-composite — configuration: modified

- with-pack: 6 run(s); 0 of 6 runs complete.

### landing-composite — configuration: unmodified

- with-pack: 9 run(s); 2 of 9 runs complete.
- without-pack: 9 run(s); 0 of 9 runs complete.
- singles: re-save-baseline: 9 run(s); median total tokens 745700 over 4 completed runs.
- singles: run-landing-check: 9 run(s); median total tokens 316529 over 7 completed runs.
- singles: verify-and-merge: 9 run(s); median total tokens 519430 over 6 completed runs.
- singles: write-changelog-entry: 9 run(s); median total tokens 492305 over 3 completed runs.

## Pack: prove

### prove-composite — configuration: modified

- with-pack: 6 run(s); 0 of 6 runs complete.

### prove-composite — configuration: prove-modified

- with-pack: 3 run(s); 0 of 3 runs complete.
- singles: add-prove-case: 3 run(s); 0 of 3 runs complete.
- singles: resolve-dupes: 3 run(s); median total tokens 983742 over 3 completed runs.
- singles: stand-up-prove-coverage: 3 run(s); 1 of 3 runs complete.
- singles: sweep-docs-budget: 3 run(s); 2 of 3 runs complete.

### prove-composite — configuration: unmodified

- with-pack: 9 run(s); 0 of 9 runs complete.
- without-pack: 9 run(s); 0 of 9 runs complete.
- singles: add-prove-case: 9 run(s); 0 of 9 runs complete.
- singles: resolve-dupes: 9 run(s); median total tokens 719319 over 7 completed runs.
- singles: stand-up-prove-coverage: 9 run(s); 1 of 9 runs complete.
- singles: sweep-docs-budget: 9 run(s); median total tokens 871500 over 3 completed runs.

## Drain (fixed probe set v1)

- full-flow (resident): median total tokens 52462 over 6 runs; bleed incidents 0.
- full-flow (absent): median total tokens 47669 over 3 runs; bleed incidents 0.
- landing (resident): median total tokens 262980 over 6 runs; bleed incidents 0.
- landing (absent): median total tokens 199521 over 3 runs; bleed incidents 0.
- prove (resident): median total tokens 195361 over 6 runs; bleed incidents 0.
- prove (absent): median total tokens 136586 over 3 runs; bleed incidents 0.
