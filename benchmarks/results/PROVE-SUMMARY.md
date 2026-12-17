# Prove Full-setup benchmark summary

Rendered by `runner/proverecord.py render` from `prove.jsonl`. Do not edit by hand.

Rows from tree builds are programme evidence only; public claims wait for released-version measurements (the #110/#188 bar). Medians are over successful runs only, quoted at n>=3 successful runs; failed runs count in the cell's success rate. An efficiency figure counts only on a usable result. Correctness runs both ways: a stood-up suite must pass the subject clean and catch the planted defects (the mutation set stays in scorer custody).

Scope: the prove subjects are small planted projects (8–12 KB); these figures measure those shapes.

## Cells

| Subject | Arm | Scenario | Runs | Complete | Success rate | Median total tokens (successful) | Mutations caught (all runs) |
|---|---|---|---|---|---|---|---|
| prove-godot-harbor | with-skills | shared | 3 | 3 | 3/3 | 989318 over 3 | 18/18 |
| prove-godot-harbor | with-skills | solo | 3 | 3 | 3/3 | 1.04998e+06 over 3 | 18/18 |
| prove-godot-harbor | without-skills | shared | 3 | 3 | 3/3 | 1.9919e+06 over 3 | 18/18 |
| prove-python-ledger | with-skills | shared | 3 | 3 | 3/3 | 856172 over 3 | 15/15 |
| prove-python-ledger | with-skills | solo | 3 | 3 | 3/3 | 1.05484e+06 over 3 | 15/15 |
| prove-python-ledger | without-skills | shared | 3 | 3 | 3/3 | 2.07138e+06 over 3 | 15/15 |

## Per-cell detail

### prove-godot-harbor — with-skills (shared)

- rep 1: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 981966 / out 7352; tool calls 36.
- rep 2: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 948712 / out 6862; tool calls 36.
- rep 3: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 1127326 / out 9004; tool calls 40.

### prove-godot-harbor — with-skills (solo)

- rep 1: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 1154339 / out 8621; tool calls 40.
- rep 2: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 759080 / out 7001; tool calls 24.
- rep 3: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 1042249 / out 7734; tool calls 34.

### prove-godot-harbor — without-skills (shared)

- rep 1: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 7 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 1980526 / out 11372; tool calls 62.
- rep 2: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 8 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 1711110 / out 11927; tool calls 50.
- rep 3: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 8 cases; clean pass; mutations 6/6 caught (missed: none); tokens in 2615459 / out 14236; tool calls 80.

### prove-python-ledger — with-skills (shared)

- rep 1: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 851411 / out 4761; tool calls 48.
- rep 2: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 620100 / out 3806; tool calls 22.
- rep 3: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 1420864 / out 9252; tool calls 72.

### prove-python-ledger — with-skills (solo)

- rep 1: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 1048318 / out 6523; tool calls 54.
- rep 2: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 9 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 971856 / out 10170; tool calls 58.
- rep 3: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 1052500 / out 5753; tool calls 56.

### prove-python-ledger — without-skills (shared)

- rep 1: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 1889296 / out 13344; tool calls 84.
- rep 2: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 10 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 2055544 / out 15833; tool calls 88.
- rep 3: complete — usability usable; coverage zeros (uncovered 0, unrouted 0, unproved 0, unreached 0) over 5 cases; clean pass; mutations 5/5 caught (missed: none); tokens in 2377504 / out 12997; tool calls 96.

## Unusable results

None recorded.
