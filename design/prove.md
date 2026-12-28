# Prove

Status: current plan  
Read when: prove's design as a whole — what the verification surface is, and where each part's design stands  
Code: `packages/gameright-prove/` (code-map: `gameright-prove`, `affected selection`, `prove cases`, `baselines and sizes`, `static checks`, `diff semantics`, `triage`, `ruleset`)

Prove is the verification surface: the checks that say, in the shared RESULT grammar, whether a tree is as it claims to be. Its design has one premise — **a verdict is only worth what its selection cost to earn and what its ground lets it claim** — and four systems that carry it: the selection (what must run), the baselines (what standing debt is declared), the cases (proof stated as data), and the static checks (the tree judged against its own claims), with triage closing the loop when a verdict is red.

## Core invariants

- **Selection follows the change.** What runs is derived from the change's reach; a run that executes another area's tests is a defect, whatever its total time says. The selection's design stands in its own family, [prove-selection.md](prove-selection.md).
- **Every check names its ground.** A check judges a stated expectation against a stated source — a render against its registry, a size against its baseline, a claim against its record. A check that cannot state its expectation does not run.
- **Standing debt is declared, never absorbed.** Sizes and growth stand in baselines as records with grounds; the ratchet's answer to growth is to cut the file, never to raise the number or re-bank silently.
- **A red verdict is speciated, not repeated.** Triage names the failure's species and the delta-scoped re-gate re-runs only what the cure touches; re-running a whole suite to re-confirm a documented failure is waste by definition.
- **The tree's own data tunes the umbrella.** What prove runs over a given tree is that tree's declared ruleset, read as data — the machinery is generic, the selection is the tree's.

## The parts, and where they live

- **Selection** — [prove-selection.md](prove-selection.md) and its parts (by reach, budgets, the two halves, repetition): what a change must prove, where the proof runs, and what it may cost.
- **Baselines and sizes** — [prove-baselines-and-sizes.md](prove-baselines-and-sizes.md): the baseline records, the claim form, the size checks, and the component tier.
- **Cases** — [prove-cases.md](prove-cases.md): prove cases as data — derivation, execution, the ledger, coverage and reach.
- **Platform sweep** — [prove-platform.md](prove-platform.md): platform cases and moved test families, run on demand outside the per-change path.
- **Static checks** — [prove-static-checks.md](prove-static-checks.md): the check catalogue and the diff-semantics detectors.
- **Triage and the ruleset** — [prove-triage-and-ruleset.md](prove-triage-and-ruleset.md): failure speciation, the delta-scoped re-gate, and the per-tree ruleset.
- **The test ratio** — [test-ratio.md](test-ratio.md): how much test mass the tree carries, and on what evidence mass is cut or kept. The ruleset says what the umbrella runs; the ratio record says how much proof mass is justified.

The group's Godot half (`prove script-cap`, the runtime gates, the godot-qa bridges) ships in the Godot toolset; its design stands with that family's record. `gameright prove deps` is core's command over core's manifests; its design stands in the core platform's record ([core-platform.md](core-platform.md)).

## Jobs

| Job | Open |
|---|---|
| Selection | [prove-selection.md](prove-selection.md) |
| Baselines and sizes | [prove-baselines-and-sizes.md](prove-baselines-and-sizes.md) |
| Cases | [prove-cases.md](prove-cases.md) |
| Platform sweep | [prove-platform.md](prove-platform.md) |
| Static checks | [prove-static-checks.md](prove-static-checks.md) |
| Triage and the ruleset | [prove-triage-and-ruleset.md](prove-triage-and-ruleset.md) |
