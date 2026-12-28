# The measure

Status: record  
Read when: what the decoupling is measured against — the end state, the baseline figure, and how the proof re-reads

## The end state

The Author's (2026-12-26), verbatim:

- "You're still not getting it. There should be no need for a merge queue. Main moving under something should be a non-issue in 99.9% of cases." (18:47 CST)
- "Ideally, the pools work would be all work and no churn. That's what the invisible CI and proper protocol/tooling is supposed to do." (18:39 CST)

Main moving under a PR is a non-issue in 99.9% of cases; disjoint work merges in any order without noticing. The residual — the 0.1% — is a genuine conflict on the same source lines, which is work, not churn. Consequence-managing machinery has nothing to manage once landings are uncoupled: a merge queue manages the consequences of main moving, and a concurrency cap throttles the same movement; neither reaches the coupling itself. The merge queue was in any case never adoptable here — GitHub's queue is organization-only, and these repos are user-owned.

## The baseline figure

Measured on DepthDriver's board for 2026-12-26 (DD #2843, from the PRs' own commit histories: 24 PRs, 137 commits):

| Acts | Count | Share |
|---|---|---|
| Build commits | 31 | 23% |
| Merge-ups | 45 | 33% |
| Riding re-derivations | 22 | 16% |
| Standing bookkeeping | 39 | 28% |

Churn against main's movement — merge-ups plus the re-derivations riding them — is 67 of 137 acts, **49%**, at **2.2 churn acts per build act**; counting the standing bookkeeping, **77% of the day's acts were not the work itself**. Each merge-up additionally bought a full settled-set board re-run, ~45 across the day. Main moved under 20 of the 24 PRs; only 4 landed with zero merge-ups. The churn is structural, not seat error: a one-commit cut paid the same merge-up tax as a fifteen-commit build whenever main moved under it. The measurement's specimens: DD #2872 — 1 build commit in 15 acts; DD #2903's cure — 4 of 5 acts churn, the cure itself one commit; DD #2888 — a changelog derived twice because a merge-up landed between the derivations.

## The proof

The "make certain" proof is this figure moving toward zero on the live board over time, re-measured in the same anatomy against this baseline — not the absence of friction on a single landing. The family's first live specimen stands on GR #2027's face (PR #2091, the Author's hand-merge as a deliberate probe): the detection half held — a baseline fork was caught by a standing read, named with its origin, and routed to its resolve-record cure without blocking work — and the prevention half did not: a fork formed at a landing bank at all. That failure is the one the baselines' claim form ([decoupling-the-surfaces.md](decoupling-the-surfaces.md)) closes by construction: what cannot be written needs no detection.

The family's second live specimen is the renders' own landing (PR #2119, merged `4b9e9f0e`, on GR #2027's face): the removal merged on a fully green board with no override, and the first publish from the merged main read back at all six repo-relative paths — the publish form's route, carried through the evening's three carriages, discharged its proof in the landing act itself. What the specimen prices is the course the landing took to get there: a merge-up conflict, three board cycles, and a hand-run triage per cycle, against a productive core a fraction of that size — the baseline's churn anatomy at the scale of one landing, standing as the closing read's named specimen beside it.
