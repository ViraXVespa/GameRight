## Running understand and implement

```
gameright flow understand [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--approach FILE]
gameright flow implement [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--diff FILE]
```

Understand and Implement are agent steps (S4), and they run
under the same assignment-and-deposit contract as the
gather's agent arm, standing on the run record the gather
writes. `flow understand` consumes the task and the run's
packet and produces the approach artefact
(`flow-runs/<run-id>/approach.md`); `flow implement`
consumes the task and the approach and produces the diff
artefact (`diff.patch`). The first invocation records the
assignment — the task, the step's language text (variant
selection standing), its resolved inputs, the artefact's
contracted path — with the step *awaiting*; the session
works, and the completing invocation deposits its artefact
(`--approach` / `--diff`), validated against the contract —
present at the path, non-empty — and sealed into the record
with its digest. A session that deposits nothing records a
failed step, never a fabricated artefact.

Inputs are resolved from the record, by the plan the check
assembled. A producer standing *done* is consumed from its
sealed path. A producer the declaration disables gives the
recorded absence: with gather off, understand's input is
the task alone and the record says `packet: none (gather
off)`; with understand off, implement takes the approach as
none — and then, per its language, the task and the packet
are the whole brief, so the packet is resolved as the
brief's other half under the same rules. A producer still
awaiting, a producer failed, or a producer that has not run
in the run refuses the invocation in plain words, naming
the remedy — the input does not stand, and the runner does
not invent it. An awaiting step completes under the
language it was assigned: a variant changed since the
assignment refuses, naming both. A disabled step is
recorded as skipped, with its why.
