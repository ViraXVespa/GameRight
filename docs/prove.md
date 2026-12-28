# gameright-prove — the static checks, generic half

Part of [GameRight](../README.md). The prove group is the
verification surface: checks that say, in the shared RESULT
grammar, whether a tree is as it claims to be. This page covers
the generic half — `gameright-prove` (PyPI), the engine-free
static checks plus the diff-driven umbrella. The group's Godot
half (`gameright prove script-cap`, the runtime gates, and the
godot-qa bridges) ships in the Godot toolset and is covered in
[godot.md](godot.md); `gameright prove deps` is core's and is
covered in [core.md](core.md) and [setup.md](setup.md).

## Topic pages

| Page | What it answers |
| --- | --- |
| [static-checks.md](prove/static-checks.md) | The prove static checks: contracts, catalogs, mcp-parity and load-graph |
| [docs-size-and-file-cap.md](prove/docs-size-and-file-cap.md) | The docs-size and file-cap checks |
| [facade-graph-selftests-and-prove.md](prove/facade-graph-selftests-and-prove.md) | The facade-graph and selftests checks, and diff-driven prove |
| [size-baselines.md](prove/size-baselines.md) | Size baselines: the ratchet for standing debt |
| [component-tier.md](prove/component-tier.md) | The component tier: budgets over a subsystem's total |
| [judging-install.md](prove/judging-install.md) | The judging install: every verdict names its install |
| [ruleset.md](prove/ruleset.md) | The prove ruleset: design/prove_rules.yaml |
| [classify.md](prove/classify.md) | CI classification: gameright prove classify |
| [affected-tests.md](prove/affected-tests.md) | Affected-test selection: gameright prove affected-tests |
| [affected-tests-declaration-and-derivation.md](prove/affected-tests-declaration-and-derivation.md) | Affected-test selection: the declaration, the scope, and the derivation |
| [affected-tests-modes-and-run-plan.md](prove/affected-tests-modes-and-run-plan.md) | Affected-test selection: the modes, the run plan, and the declared durations |
| [affected-tests-shards-and-standing-verdicts.md](prove/affected-tests-shards-and-standing-verdicts.md) | Affected-test selection: shards, standing verdicts, and the generated workflow |
| [caption-correspondence.md](prove/caption-correspondence.md) | Caption correspondence: gameright prove caption-correspondence |
| [triage.md](prove/triage.md) | Triaging a red umbrella: gameright prove triage |
| [cases.md](prove/cases.md) | The prove cases: design/prove_cases.yaml |
| [running-the-cases.md](prove/running-the-cases.md) | Running the cases: the runner and the verdict ledger |
| [platform.md](prove/platform.md) | The platform sweep: gameright prove platform |
| [message-scan.md](prove/message-scan.md) | Armed strings in commit messages: gameright prove message-scan |
| [word-ban.md](prove/word-ban.md) | Banned words in hand text: gameright prove word-ban |
| [floor-check.md](prove/floor-check.md) | Language-version floors: gameright prove floor-check |
| [re-gate.md](prove/re-gate.md) | The delta-scoped re-gate: gameright prove re-gate |
