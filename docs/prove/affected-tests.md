## Affected-test selection: `gameright prove affected-tests`

Given a change set, select the tests the change actually touches
(issue #844) — the coupled form of the placeholder every coupled
tree carries as its local `tools/affected_tests.py`, whose
answers (one tree's test tree, always-run set and guard registry,
hard-coded) every adopter copies and drifts.

```
gameright prove affected-tests [--root <tree>] [--base <ref> | --files <a,b,...>]
    [--pr] [--all] [--run] [--guard <name> | --guards] [--e2e-needed]
    [--emit-ci <path>] [--suites-out <path>]
    [--misses --failed-suites <a,b,...> [--misses-out <path>]]
```

| Job | Open |
| --- | --- |
| The declaration, the scope, the derivation, the door keying, the removal leg, and the safe default | [affected-tests-declaration-and-derivation.md](affected-tests-declaration-and-derivation.md) |
| The modes, the run plan, and the declared durations | [affected-tests-modes-and-run-plan.md](affected-tests-modes-and-run-plan.md) |
| The sharded suite, standing verdicts, standing full verdicts, and the generated workflow's provenance | [affected-tests-shards-and-standing-verdicts.md](affected-tests-shards-and-standing-verdicts.md) |
