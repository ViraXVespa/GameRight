# Triage — protocol unit T

> Generated from the design database (the design schema's protocol pieces) by `gameright doc design-render` — the rows author this file; do not hand-edit it.

Tier: frontier
Mechanical share: the board's mechanics — reads, labels, blocked-by relations, stale detection — are machinery; the staging calls are the agent's
Level: harness
Owner: GameRight

## Artefacts in
- the board as it stands
- Estimate's prices
- the per-repo weights (the routes family's typed declarations)

## Artefacts out
- the staged board — traffic cleared, stale state struck, severity and priority weighed separately
- the staging, consumed by Dispatch's machinery (successor note, no letter)

## Tooling gaps
- None named.

## Tool set
- the board reads and relations — in Triage's separate flow's form — reads, labels, blocked-by relations, stale detection, performed by the sort and route actors (gameright status issue-sort, issue-route, and their kin); the filing family stands disjoint from it — Triage files nothing (GR #3059)

## Independent

the board worked as ongoing staging around the bottleneck: traffic cleared, stale state struck, severity and priority weighed separately, every state readable from the board itself.

## Pairing

T stands at the head of programmes and runs as a standing cadence beside them; its staging is what Dispatch's machinery consumes; it stages with E's prices in hand. Triage weighs by per-repo weights: declared data, standing in the routes family's typed declarations (§4) beside the doors they weigh, one repo's urgency never silently priced in another's currency. And its sort is a stated rule — reliable and at least somewhat predictable (the Author, 2027-01-01 02:13 CST): the same board state sorts the same way twice, and the rule it sorted by is readable from the board itself.

## History

a Triage over a board its own prior pass staged works the delta — what moved, what went stale, what the bottleneck became — not the board afresh.

## Residue

what the bottleneck actually is, and what waits behind it.
