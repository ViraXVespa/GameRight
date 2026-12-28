# The worktree queue: the routing variable and the scope

Status: current plan
Read when: signal — the worktree queue: the routing as a variable, and every specialized protocol

## The routing is a variable

The phase-to-worker assignment is a named variable
of the design, not a fixed shape. The Author's
extension (2026-12-27): "These steps were also just
one example routing. We can try different
combinations of GUIPD steps being different workers
to find the sweet spot for token efficiency." The
eleven steps stand as the worked example of one
routing — Gather separate, UIP combined, Document
separate. The queue's prepper serves whichever
routing a job's configuration declares: the GUIPD
steps grouped or split across workers in any
combination, the flags and phase choreography
following the declared routing — a phase boundary
stands wherever the routing puts a worker's edge,
and the queue preps, cuts, and cleans for the steps
that worker carries.

Routings are tried as measured specimens, not
tastes: the measure is token cost per completed
job, by routing. The sweet spot is adopted on that
evidence — the comparison read, not felt.

## Scope: every specialized protocol

The prepper's scope is not the GUIPD routings
alone. The Author's second extension (2026-12-27):
"Also the Audit and Census and anything else we
have specialized protocols for running." The queue
serves every specialized protocol the house runs:
a job declares the protocol it runs under, and the
cut follows that protocol's role — the protocol
set cut to exactly what the declared protocol
requires, no more of the corpus in the tree than
the role reads.

The standing set, censused from the corpus at this
writing: the build loop itself, in its slice form
([guip.md](../protocol/guip.md),
[slice-cycle.md](../protocol/slice-cycle.md));
**Audit**, the read-only investigation, standing
outside the build pool (guip.md; the posture family
in [signal-conventions.md](signal-conventions.md));
**Census**, the measurement act — a structured
read of a named ground whose product is a
measurement, not an opinion (the conventions' own
form; its records stand in the corpus, the trigger
census pair among them); **Document**, the
documents worked as their own scenario (guip-document.md);
and the **blind** run, the input-quarantined
posture (signal-conventions.md). The routing
variable ranges over the set wherever it applies:
a protocol's steps grouped or split across workers
as its configuration declares, token cost per
completed job the measure. The set is read from
the corpus, not frozen here — a protocol the
corpus gains stands served from its landing, under
the same rule.

