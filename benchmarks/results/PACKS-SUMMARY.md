# Skill-pack benchmark summary

Rendered by `runner/packrecord.py render` from `packs.jsonl`. Do not edit by hand.

Rows from tree builds are programme evidence only; public claims wait for released-version measurements (the #110/#188 bar). Medians are over completed runs at n>=3; below that the runs are listed, not summarised. The conjunction denomination (pack against the sum of its singles, per dimension) is `packrecord.py compare` over these rows.

Scope: the pack fixtures are synthetic single-purpose trees built around denominated caps, graded from disk against planted ground truth; these figures measure performance on trees like the fixtures, not on a real adopter's repo. Standing annotation: the 2026-12-17 (0.3.4) pass's lc-3 grades rest on a substituted basis — see benchmarks/README.md, The pack programme.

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

- with-pack: 8 run(s); median total tokens 1.99956e+06 over 3 completed runs.

### full-flow-composite — configuration: unmodified

- with-pack: 15 run(s); median total tokens 2.26347e+06 over 3 completed runs.
- without-pack: 12 run(s); median total tokens 3.16256e+06 over 3 completed runs.
- singles: flow-gather-agent: 12 run(s); median total tokens 1.24575e+06 over 9 completed runs.
- singles: flow-gather-assembly: 12 run(s); median total tokens 413695 over 9 completed runs.
- singles: flow-implement: 7 run(s); median total tokens 695905 over 7 completed runs.
- singles: flow-prove: 7 run(s); median total tokens 383582 over 7 completed runs.
- singles: flow-understand: 9 run(s); median total tokens 518436 over 7 completed runs.
- singles: re-save-baseline: 7 run(s); median total tokens 358033 over 6 completed runs.
- singles: run-landing-check: 7 run(s); median total tokens 252394 over 6 completed runs.
- singles: verify-and-merge: 7 run(s); median total tokens 1.15033e+06 over 3 completed runs.
- singles: write-changelog-entry: 7 run(s); median total tokens 519205 over 4 completed runs.

## Pack: landing

### landing-composite — configuration: landing-modified

- with-pack: 3 run(s); 0 of 3 runs complete.
- singles: re-save-baseline: 3 run(s); median total tokens 861945 over 3 completed runs.
- singles: run-landing-check: 3 run(s); median total tokens 315113 over 3 completed runs.
- singles: verify-and-merge: 3 run(s); median total tokens 314475 over 3 completed runs.
- singles: write-changelog-entry: 3 run(s); median total tokens 420027 over 3 completed runs.

### landing-composite — configuration: modified

- with-pack: 9 run(s); median total tokens 2.30696e+06 over 3 completed runs.

### landing-composite — configuration: unmodified

- with-pack: 12 run(s); median total tokens 2.41538e+06 over 5 completed runs.
- without-pack: 12 run(s); median total tokens 2.69059e+06 over 3 completed runs.
- singles: re-save-baseline: 12 run(s); median total tokens 733882 over 7 completed runs.
- singles: run-landing-check: 12 run(s); median total tokens 315362 over 10 completed runs.
- singles: verify-and-merge: 12 run(s); median total tokens 695799 over 9 completed runs.
- singles: write-changelog-entry: 12 run(s); median total tokens 494901 over 6 completed runs.

## Pack: prove

### prove-composite — configuration: modified

- with-pack: 9 run(s); median total tokens 1.45167e+06 over 3 completed runs.

### prove-composite — configuration: prove-modified

- with-pack: 3 run(s); 0 of 3 runs complete.
- singles: add-prove-case: 3 run(s); 0 of 3 runs complete.
- singles: resolve-dupes: 3 run(s); median total tokens 983742 over 3 completed runs.
- singles: stand-up-prove-coverage: 3 run(s); 1 of 3 runs complete.
- singles: sweep-docs-budget: 3 run(s); 2 of 3 runs complete.

### prove-composite — configuration: unmodified

- with-pack: 12 run(s); median total tokens 1.6574e+06 over 3 completed runs.
- without-pack: 12 run(s); median total tokens 1.87214e+06 over 3 completed runs.
- singles: add-prove-case: 12 run(s); median total tokens 798930 over 3 completed runs.
- singles: resolve-dupes: 12 run(s); median total tokens 728044 over 10 completed runs.
- singles: stand-up-prove-coverage: 12 run(s); median total tokens 769209 over 4 completed runs.
- singles: sweep-docs-budget: 12 run(s); median total tokens 722508 over 6 completed runs.

## Drain (fixed probe set v1)

- full-flow (resident): median total tokens 52462 over 6 runs; bleed incidents 0.
- full-flow (absent): median total tokens 47669 over 3 runs; bleed incidents 0.
- landing (resident): median total tokens 262980 over 6 runs; bleed incidents 0.
- landing (absent): median total tokens 199521 over 3 runs; bleed incidents 0.
- prove (resident): median total tokens 195361 over 6 runs; bleed incidents 0.
- prove (absent): median total tokens 136586 over 3 runs; bleed incidents 0.
