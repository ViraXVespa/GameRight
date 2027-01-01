# Prove — protocol unit P

> Generated from the design database (the design schema's protocol pieces) by `gameright doc design-render` — the rows author this file; do not hand-edit it.

Tier: machinery
Mechanical share: the requirement derivation and the After runs are machinery end to end; the agent's part is reading the verdict against the requirements
Level: harness
Owner: GameRight

## Artefacts in
- the mechanically derived prove requirements (its own early half)
- the After runs' results
- a Report's defect record, after a Report

## Artefacts out
- Before evidence, captured while a Before exists (into Understand's packet)
- the verdict, read against the requirements — what was shown, stated
- the loop closed, before the fold (successor note, addressed to D)
- a failure that is a defect in the world rather than in the work (successor note, addressed to R)

## Tooling gaps
- None named.

## Tool set
- the cheap gates — local, before the PR
- the board runs — the heavy half on the board
- gameright status pr-verify — the watcher read to green
- prove selection by reach — the derived requirements' runs

## Independent

the prove requirements for a job are derived mechanically, early — before any change, so the Before evidence is captured while there is still a Before to capture, and stands in U's packet where the work's diagnosis may need it. P's own role is the After half: verifying the results of the mechanically run After prove steps against those requirements — the cheap gates local, the heavy runs on the board, the watcher read to green; a failed baseline is not evidence; one small corrective edit and one rerun, still red means stop and report. The demo's selection rule — "the cheapest check that would fail if this outcome were wrong" — is displaced as this unit's doctrine by the Author's ruling (2027-01-01 02:10 CST): it is a pitfall trap for underproved results, a price-first rule where the requirement must come first. What a job must prove is derived, not chosen cheaply. Where prove requirements cannot be mechanically derived, that is a decision with three named forms: expand the GameRight tooling, scratch a one-time proof, or create a project-specific testing suite for the scenario. The rest of the demo's standard stands: "**Prove against intent, not yourself.** Compare with the intent and with a reference the User confirmed."; "Say what was shown" — report what the check showed, not the verdict word; and "Read what you run" — output not opened cannot be called harmless, and a check that does not cover the claim is not evidence of it. (The demo's cycle titled this phase Verify and deferred to the Prove standard standing beside it; the unit takes the standard's name.)

## Pairing

P closes the loop before D folds it; a P failure routes to R when the failure is a defect in the world rather than in the work.

## History

a Prove after a Report proves against the defect's record — the reproduction first, then the cure.

## Residue

the non-derivable case — which of its three forms the scenario takes — and whether the derived requirements actually cover the claim the work makes.
