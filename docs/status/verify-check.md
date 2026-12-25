## The verification evidence: `gameright status verify-check`

A claim that moves the map — *the pool is drained,
the gate stands verified, the fix has landed* — used
to rest on the word of whoever relayed it: a desk's
"verified" relayed as a board read, a lane judgement
relayed as a measurement, and nothing downstream able
to tell a rendered-state witness from a flag someone
glanced at. The verification-evidence record is the
artefact that carries the claim's grounds instead:
every map-moving claim carries, in the same unit that
asserts it, an evidence block naming three things —
the **substrate** it read (the board, the diff, the
store, the queue, the deployed build), the **evidence
kind** (a rendered-state witness, or a flag/property
read), and the **provenance** (who read it, through
what, when). Records are written for claims as they
are made, in the channels the house already keeps —
a receipts batch, the driver checkpoint — never
retrofitted onto old claims.

`gameright status verify-check` reads the claims in
the named sources — `--claims <path>`, repeatable,
which skips the config entirely; or the `claims:`
list design/status.yaml declares, layered top-level /
profile exactly like `gates:` (a profile's non-empty
list replaces the top-level one); or, with neither,
the configured checkpoint, the standing claims
surface. With no source named anywhere the run
refuses in plain words before reading anything. A
unit of a source — a top-level bullet, or a paragraph
standing on its own — is a claim when it asserts a
state in the check's vocabulary (verified, live,
passing, drained, landed, merged, closed, shipped,
published, released, green, complete, and their
kin), and its evidence block is the field lines the
unit itself carries (`substrate:`, `evidence:`,
`provenance:`, and an optional `figure:` — the state
the claim asserts of its substrate), in plain or
bold dress.

**The re-read is the gate.** A substrate this machine
can re-read — a GitHub issue, pull or comment URL, a
file in the watching tree — is re-read in the run,
and an asserted figure is compared where the
substrate yields one (an issue's or pull's state):
agreement is named on the claim's line, and a
disagreement is a named defect. The classes the run
names: **unrecorded** (a map-moving claim with no
evidence block), **malformed** (a partial block, or
an evidence kind outside the two the grammar
carries), **disagrees** (the figure against the
re-read state), **unresolved** (the substrate could
not be read in the run, or the provenance carries no
instant — it does not resolve), and **unreached** (a
substrate in no form this machine can re-read — the
honest remainder, named rather than passed over).

**The asymmetry is permanent.** A claim resting on a
flag read, where the substrate stands in a form a
rendered read could witness, is **weak**: accepted,
and labelled the weaker kind on the record — the
label derived from the record's own declared kind on
every run, so it is never silently upgraded; the only
upgrade is re-making the record on a rendered read.
Where no rendered read exists to be had, the kind
stands labelled and the weakness rule does not bite.
The section's states run defective over unverified
over weakened over sound; the run passes on sound and
weakened, and fails otherwise — and a set of sources
carrying no map-moving claims at all is unverified,
never a vacuous pass over an empty universe. The run
reads only: no packet is generated, no watermark
moves, and the verdict is a per-claim named list
rather than a report figure.
