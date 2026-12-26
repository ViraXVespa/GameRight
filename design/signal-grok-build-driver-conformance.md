# The Grok Build driver's conformance (GR #1851)

Status: current plan
Read when: signal — The Grok Build driver's conformance (GR #1851)

The Grok Build driver (`gameright.signal.grokdriver`)
runs nowhere in the live system — no runner, unit, or
charge in the deployment wires it, on either
consumption path. The conformance leg
(`tests/test_grokdriver_conformance_1.py`) keeps the
comparison against the final schemas current until
the day the wiring is stood up: it stages the
driver's fixture store, runs the Monitor and the
Adapter over it with every derived event routed
through the domain serve, and judges each output
form against the classification the drift audit (GR
#1742's face) established. `worker.started` and
`worker.finished` land — their rows read back from
the domain tables. Three forms stand in the check's
named remainder set, no more and no fewer:
`worker.activity` and `worker.screen`, answered
`unmapped` by the routing — the journal-only data,
the cut's named remainder — and `surface.record`,
for which the routing holds no branch, its append
target a journal the domain composition does not
open. The leg fails, named, when a landing form
loses its home, a remainder gains one, an unnamed
form appears, or a classified form stops deriving;
its teeth specimens prove each failure form against
stub routings, so the teeth are shown, not asserted.
The wiring itself — a Surface Monitor over the
domain layer — is not this leg's to build; the
leg's whole act is that the silence cannot be
mistaken for health when it comes.
