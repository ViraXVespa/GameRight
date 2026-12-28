# Triage and the ruleset

Status: current plan  
Read when: prove triage's design — failures sorted into kinds, the delta-scoped re-gate — and the ruleset as per-tree data

## Triage

When a prove run is red, triage (`gameright prove triage`) sorts the failures into kinds before anything re-runs. A failure is named by its kind — the check, the ground it judged, whether the change caused it, inherited it, or met it standing — and the triage report carries the sorting as its record. The rule the design runs on: **a documented failure is not re-proved.** A run whose outcome can only confirm a documented open issue is waste; the fix lands first, and the re-earn follows it.

## The delta-scoped re-gate

The re-gate (`regate`) re-runs only the delta a cure touches: the checks whose ground the cure's diff reaches, against the cured tree. It exists because the alternative — re-running the whole umbrella to learn whether one cure worked — prices every fix at the suite's full cost and teaches seats to batch cures blind. The re-gate's selection is the selection system's own derivation, scoped to the cure; its verdict closes the triage record that opened it.

## The ruleset

What the prove umbrella runs over a given tree is that tree's declared ruleset — `design/prove_rules.yaml`, the umbrella's selection as per-repo data, in the same subset shape as `design/routes.yaml`. Each check's entry may override the built-in default:

- `enabled: false` — the check never runs under the umbrella on this tree;
- `always: true` — the check stands in the tree's always-run set, its trigger no longer deciding;
- `when: [patterns]` — the check's trigger replaced by path patterns over the changed paths;
- `classes: [...]` — the failure classes the check's failures carry;
- `allow: [...]` — the declared allowances a check honours.

An absent check keeps its default, and an empty always set can be a choice rather than a wait — this tree states none, deliberately, because every check's trigger covers the surface it judges here. The ruleset is how the generic machinery becomes one tree's prove: the same checks, the tree's own selection, readable and changeable as data. Beside it stands the test-ratio record ([test-ratio.md](test-ratio.md)): the ruleset says what the umbrella runs; the ratio says how much proof mass the tree is to carry.
