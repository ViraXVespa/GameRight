## The reporting-chain probes: `gameright status probe`

The status tool's logical test suite (issue #963):
scripted probes with known answers injected at the
reporting chain's sources, every downstream read
surface checked against the injected truth, each
divergence filed against the hop that produced it.
The suite's exit is the divergence ledger, never a
pass claim.

A probe is a five-part record — injection, known
answer, read-back set, tolerance, cleanup — written
in the probe ledger before the injection exists.
`status probe --ledger PATH` writes the set's
records; `status probe --ledger PATH --run` executes
a named subset against a scratch watch root, so no
live requester's packet, watermarks, or report ever
moves under a probe. A probe whose own machinery
malfunctioned is invalid: it files nothing and
re-runs.

The set stands re-derived against the domain-layer
chain (the issue's re-derivation record): the §3
grammar's release read on a comment-form board, the
domain claim derivation and the serve's composed
claims read on an assignment-form board, the boards
in the packet's db read, the composed report against
its staging packet in the flow form, and the checks'
own reads in their two forms of one verdict. The
disagreeing-twins injection stands named in
the ledger as the set's remainder — it must land at
the ingestion source, and no run stages it.
