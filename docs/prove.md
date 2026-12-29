# gameright-prove — the static checks, generic half

Status: current
Read when: the prove checks or the diff-driven umbrella

Part of [GameRight](../README.md). The prove group is the
verification surface: checks that say, in the shared RESULT
grammar, whether a tree is as it claims to be. This page covers
the generic half — `gameright-prove` (PyPI), the engine-free
static checks plus the diff-driven umbrella. The group's Godot
half (`gameright prove script-cap`, the runtime gates, and the
godot-qa bridges) ships in the Godot toolset and is covered in
[godot.md](godot.md); `gameright prove deps` is core's and is
covered in [core.md](core.md) and [setup.md](setup.md).

| Job | Open |
| --- | --- |
| The static checks: contracts, catalogs, mcp-parity and load-graph | [static-checks.md](prove/static-checks.md) |
| The size checks: docs-size and file-cap, the size baselines (the re-save and landing forms, the records form and the claims), and the component tier | [docs-size-and-file-cap.md](prove/docs-size-and-file-cap.md), [size-baselines.md](prove/size-baselines.md), [size-baselines-re-save-and-landing.md](prove/size-baselines-re-save-and-landing.md), [size-baselines-records-and-claims.md](prove/size-baselines-records-and-claims.md), [component-tier.md](prove/component-tier.md) |
| The facade graph, the selftests, and diff-driven prove | [facade-graph-selftests-and-prove.md](prove/facade-graph-selftests-and-prove.md) |
| The ruleset: the entry forms, the failure classes, and the verdict addresses | [ruleset.md](prove/ruleset.md), [ruleset-entries.md](prove/ruleset-entries.md), [ruleset-classes-and-verdict-addresses.md](prove/ruleset-classes-and-verdict-addresses.md) |
| The judging install: every verdict names its install | [judging-install.md](prove/judging-install.md) |
| CI classification: gameright prove classify | [classify.md](prove/classify.md) |
| Affected-test selection: the facade, the declaration and derivation, the modes and run plan, the shards and standing verdicts | [affected-tests.md](prove/affected-tests.md), [affected-tests-declaration-and-derivation.md](prove/affected-tests-declaration-and-derivation.md), [affected-tests-modes-and-run-plan.md](prove/affected-tests-modes-and-run-plan.md), [affected-tests-shards-and-standing-verdicts.md](prove/affected-tests-shards-and-standing-verdicts.md) |
| Caption correspondence: gameright prove caption-correspondence | [caption-correspondence.md](prove/caption-correspondence.md) |
| Triaging a red umbrella | [triage.md](prove/triage.md) |
| The prove cases: the declaration in design/prove_cases.yaml, and running the cases | [cases.md](prove/cases.md), [running-the-cases.md](prove/running-the-cases.md) |
| The recipes: the standing proofs, addressed by door and job | [recipes.md](prove/recipes.md) |
| The platform sweep | [platform.md](prove/platform.md) |
| The small checks: armed strings in commit messages, banned words, language-version floors, and the delta-scoped re-gate | [message-scan.md](prove/message-scan.md), [word-ban.md](prove/word-ban.md), [floor-check.md](prove/floor-check.md), [re-gate.md](prove/re-gate.md) |
