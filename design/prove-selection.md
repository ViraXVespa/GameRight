# Prove selection

Status: current plan  
Read when: what a change must prove, where the proof runs, and what it may cost — the selection system's design  
Code: `packages/gameright-prove/` (code-map: `gameright-prove`, `affected selection`)

The selection system decides what a change must prove, and where. One selection is derived from the change's reach; both prove paths — the local prove and the board's tests job — consume that one selection, and a change pays for its own area, once.

## Core invariants

- **Scope follows the change.** A run's scope is the change's reach: the suites the change can break, and no others. A run that executes another area's tests is a defect of this system, whatever its total time says.
- **One selection, two paths.** The local prove and the board job derive from the same declaration by the same derivation. A class's budget binds both paths alike.
- **A standing verdict is not re-earned.** Across the two halves, and across pushes, work already proved on a head is not performed again. Every road that judges this fails toward a duplicate run, never a missed verdict.
- **The corpus runs whole in two places only:** a full change's own selection, and the post-merge backstop — one execution per landing batch, priced in the budgets.
- **Uncertainty is priced, not hidden.** A path the map cannot price selects the whole suite. The default narrows only by keying, measured — never by weakening.
- **The figures are measurements.** The declaration's durations are measured values carrying their source; a figure stale against the board's logs is a defect, checkable against the record.

## The parts, and where they live

- **The declaration** — `design/affected.yaml` in a tree (its shipped form stands in the prove package): the selection's statement. Test roots, full triggers, the always-run set, the no-tests classes, and the door keying for the paths the import graph cannot reach. The declaration governs where it speaks; the derivation's defaults stand where it is silent, and a declaration that cannot be read is refused in plain words, never silently defaulted past.
- **The classifier** — `gameright prove affected-tests`: the derivation. The import graph first, door keying where the graph is silent, the safe default where neither reaches. Its command account stands at the prove door (`docs/prove/affected-tests.md`); what it must derive, and to what standard, stands here.
- **The verdict read** — `gameright status pr-verify`: the board half's verdict, read through the watcher, never polled. Its account stands at `docs/status/pr-verify.md`.
- **The budgets** — this family's record: the design's numbers, judged per landing. The declaration's `suite_seconds` are the measurements the budgets are judged against, not the budgets themselves.

## Jobs

| Job | Open |
|---|---|
| Selection by reach | [prove-selection-by-reach.md](prove-selection-by-reach.md) |
| The budgets | [prove-selection-budgets.md](prove-selection-budgets.md) |
| Prove's two halves | [prove-selection-two-halves.md](prove-selection-two-halves.md) |
| Repetition | [prove-selection-repetition.md](prove-selection-repetition.md) |
