## The honest boundary

The handler's brain is a pure function of the payload, and it is
tested exactly that way: the suite replays recorded payload fixtures —
green, red, out-of-order and duplicate deliveries, the glitch
sequence (a run carrying a conclusion before its status completes),
and the mergeable sequences (green clean, green conflicting before
and after the settle, red conflicting, reconcile with and without a
PR read) — signed with a test secret, so signature verification is
covered by the same tests, plus one loopback HTTP round-trip of the
real service. The reconciliation act is tested the same way one
level down: over real local git trees (a local bare remote stands
in for the host), the PR record captured at its seam and the
baseline re-derivation injected — the routine reconciliation, each
flag class, and the label correction running the tree's own landing
plan. The label-staleness read is tested over the same trees: a
claimed label taken by a landing ahead fires the transition, a
versionless entry or a label still free fires nothing, and the
dedup holds per head.
**The feature is not tested against
live GitHub, by design**: it ships as an optional setup feature whose
endpoint and secret are the adopter's, and the one live touch is the
adopter's one-time setup smoke above.
