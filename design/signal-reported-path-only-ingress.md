# The reported-path-only ingress

Status: current plan
Read when: signal — The reported-path-only ingress

One per-agent setup stands apart from the substrate the
rest of this document presumes. The reader derives starts,
finishes, and deaths from a runtime record it can read —
session files, a heartbeat. An outside agent on its own
machine has no such record the deployment can reach, and
before this mode stood declared, its missing finishes had
no agreed reading: a death was expected from a path that
cannot produce one.

The ingress declares the mode in its per-agent setup —
`deployment.json`'s `ingress_modes`, the agent's surface
name keyed to its desk and its terms:

```json
"ingress_modes": {
  "grok-bot": {"mode": "reported-only", "desk": "Grok Bot",
           "declaration": "no readable substrate; reported path plus GitHub observed",
           "stall_after": 1800}
}
```

Under the declaration, the ingress's own reported events
are its record and GitHub's observed movement is the
second witness. The worker-set check honours the
declaration: a declared desk's standing workers are
excluded from the seat comparison (whose verdicts presume
a substrate) and judged on their reported path alone — a
worker standing open past its stall timer (1800 seconds
unless the declaration states its own) with no finish
reported fires `worker-reported-stall`, marked
**observed**, in the triage flags' standing form. No died
signal is expected from such an ingress, and none is
inferred, anywhere in the chain. An agent with no
declaration stands in the default substrate mode, and its
reads are exactly what they were before the mode existed.

**The adapter boundary.** What is one is the layer's
side of the boundary: the normalization that makes a
surface's records ingestible, the sink they land in,
and the notice shape — the form in which a surface's
records enter the layer is the same for every surface.
The surface's side of its adapter is shaped by where
the surface lives: a local surface reads its own
machine's store directly; a cloud surface has no local
store to read, and its records move by the remote form
— signed egress and the serve's observation route. A
difference on the surface's side is its design working,
not a second dialect of the layer's side. This ingress
is the cloud form of that boundary — the declared mode
above is how a surface with no readable substrate
stands in it; the boundary itself stands in the Surface
Adapter piece, and the local form in the Surface
Monitor piece.
