# Skills benchmark summary

Rendered by `runner/skillrecord.py render` from `skills.jsonl` and `skills-coverage.jsonl`. Do not edit by hand.

Rows from tree builds are programme evidence only; public claims wait for released-version measurements (the #110/#188 bar). Medians are over completed runs at n>=3; below that the runs are listed, not summarised.

Scope: the operations are measured on the programme's fixture trees — the pack fixtures and the singles slices cut from them; these figures measure performance on trees like the fixtures, not on a real adopter's repo.

## Coverage

| Operation | Skill | State |
|---|---|---|
| add-prove-case | add-prove-case | measured |
| add-shot-flow | add-shot-flow | unmeasured |
| attach-and-verify-mcp | attach-and-verify-mcp | measured |
| author-code-map-row | author-code-map-row | unmeasured |
| install-and-adopt | install-and-adopt | unmeasured |
| re-save-baseline | re-save-baseline | measured |
| read-roadmap-staleness | read-roadmap-staleness | measured |
| render-status-report | render-status-report | unmeasured |
| resolve-dupes | resolve-dupes | measured |
| run-landing-check | run-landing-check | measured |
| split-oversized-file | oversized-files | unmeasured |
| stand-up-prove-coverage | stand-up-prove-coverage | measured |
| sweep-docs-budget | sweep-docs-budget | measured |
| triage-prove-failures | triage-prove-failures | measured |
| write-changelog-entry | write-changelog-entry | measured |

Custody, stated once where the two sections meet: an operation denominated unmeasured in Coverage has no fixture and ground truth in custody, whatever runs stand under its name in Runs below. Those runs are programme history — they measured what they measured when they ran — and no current grade stands against a custody ground truth for the operation. Coverage denominates custody, not history.

## Runs

### add-prove-case

- with-skill: 1 run(s); 1 of 1 runs complete.
- with-skill (route: local): 9 run(s); median total tokens 798930 over 3 completed runs.
- without-skill: 1 run(s); 1 of 1 runs complete.
- without-skill (route: local): 9 run(s); 2 of 9 runs complete.

### add-shot-flow

- with-skill (route: local): 3 run(s); median total tokens 1.07132e+06 over 3 completed runs.
- without-skill (route: local): 3 run(s); median total tokens 1.362e+06 over 3 completed runs.

### attach-and-verify-mcp

- with-skill (route: local): 3 run(s); median total tokens 274178 over 3 completed runs.
- without-skill (route: local): 3 run(s); 2 of 3 runs complete.

### author-code-map-row

- with-skill (route: local): 4 run(s); median total tokens 403712 over 4 completed runs.
- without-skill (route: local): 4 run(s); median total tokens 588952 over 4 completed runs.

### install-and-adopt

- with-skill (route: local): 3 run(s); median total tokens 1.45987e+06 over 3 completed runs.
- without-skill: 4 run(s); 1 of 4 runs complete.
- without-skill (route: local): 3 run(s); 2 of 3 runs complete.

### re-save-baseline

- with-skill (route: local): 10 run(s); median total tokens 656250 over 5 completed runs.
- without-skill (route: local): 10 run(s); median total tokens 872570 over 4 completed runs.

### read-roadmap-staleness

- with-skill (route: local): 1 run(s); 1 of 1 runs complete.
- without-skill (route: local): 1 run(s); 1 of 1 runs complete.

### render-status-report

- with-skill (route: local): 3 run(s); median total tokens 252427 over 3 completed runs.
- without-skill (route: local): 3 run(s); median total tokens 362325 over 3 completed runs.

### resolve-dupes

- with-skill (route: local): 10 run(s); median total tokens 759474 over 8 completed runs.
- without-skill (route: local): 10 run(s); median total tokens 1.11458e+06 over 7 completed runs.

### run-landing-check

- with-skill (route: local): 10 run(s); median total tokens 257888 over 8 completed runs.
- without-skill (route: local): 10 run(s); median total tokens 431755 over 7 completed runs.

### split-oversized-file

- with-skill: 1 run(s); 1 of 1 runs complete.
- with-skill (route: web): 1 run(s); 1 of 1 runs complete.
- without-skill: 1 run(s); 1 of 1 runs complete.

### stand-up-prove-coverage

- with-skill: 2 run(s); 2 of 2 runs complete.
- with-skill (route: local): 9 run(s); median total tokens 769209 over 4 completed runs.
- without-skill: 1 run(s); 1 of 1 runs complete.
- without-skill (route: local): 9 run(s); median total tokens 910500 over 3 completed runs.

### sweep-docs-budget

- with-skill (route: local): 10 run(s); median total tokens 656358 over 4 completed runs.
- without-skill (route: local): 10 run(s); median total tokens 1.23202e+06 over 3 completed runs.

### triage-prove-failures

- with-skill (route: local): 1 run(s); 1 of 1 runs complete.
- without-skill (route: local): 1 run(s); 1 of 1 runs complete.

### write-changelog-entry

- with-skill (route: local): 11 run(s); median total tokens 497497 over 5 completed runs.
- without-skill (route: local): 10 run(s); median total tokens 1.01278e+06 over 4 completed runs.
