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
`deployment.json`'s `ingress_modes`, the agent's token
name keyed to its desk and its terms:

```json
"ingress_modes": {
  "grok": {"mode": "reported-only", "desk": "Grok",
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
