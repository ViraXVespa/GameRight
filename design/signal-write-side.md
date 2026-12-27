# The write side (GR #1765)

Status: current plan
Read when: signal — The write side (GR #1765)

The domain schema's tables stand written by the three
ingress points and by nothing else (`domainwrite/`) —
and the set stands held open by the Author's
correction (2026-12-21): a writer tracing to none of
the three may be an ingress the design lacks because
it bridges a systemic limitation the design has not
encountered yet, and the limitation gets named before
anything is struck. The closed sentence states the
standing set; it is not the whole of the record (the
locked design's open texture carries the point, with
deployment-update's missing ingress home beside it).
A write is an ordinary INSERT or UPDATE on the table's
natural key; there is no generic event row behind it.
Each signal lands in its own transaction, and the
writes fire `NOTIFY` at commit — on the
`gameright_domain` channel with a payload that is a key,
never the record (`{"table", "id", "key"}`), and claim
movements on the standing `gameright_claims` channel in
its payload's form — so a consumer wakes on the notice
and reads the row; the notice is never the record.
Idempotency is the natural-key constraint's: a
redelivered signal updates in place or no-ops, and no
path double-records.

The owner's acts enter through the GitHub ingress:
the Author's comments, merges, closures and rulings
arrive as GitHub deliveries and land as the owner's
acts — the chain's authority writing through its
ordinary ingress, never as a desk's or a worker's
movement. The GitHub ingress writes issues and pull_requests from
their deliveries — the checks onto the PR row's jsonb,
merged per run name — and the relations from the
relation events: `issue_dependencies` writes and clears
`blocked_by`, `sub_issues` writes and clears
`parent_id`, each delivery carrying both issue ids, so
no outbound query stands anywhere on the relations'
path. Claims arrive as the same signals the journal
derives from — one derivation judges both layers — and
land as the claim columns' one conditional update: a
take never displaces a live hold, a release acts only
for the holder. A label transition names no holder, so
it writes no claim: the label lands, the claim columns
stand, and a holder slot that cannot state an unnamed
hold is the stated bound — label-board claims arrive
through the assignment act.

The per-surface ingress lands the Monitor's and
Adapter's derivations as writes: a worker's start opens
its row (the parent joined by name where the event
names one, else derived from its own `sub_contact` —
the fold's derivation, carried into the writer by
GR #1817, joining the desk's standing row and minting
none, at the start and at the close — the level by
the row's trigger) and its Job where the event names
a tracked issue; a finish, departure, or death closes
both; a flag stop writes its episode and a clearance
stamps it. The Resource Monitor's ingress writes the
two queues: the resource carriage's transitions progress
one standing row through the queue's states (a refusal
is its own row, carrying its reason; a transition with
no standing row writes nothing and fabricates nothing),
and the pool's movements prepare, take, and retire
worktree entries — an entry stands in the queue only
once its preparation is done, and a take links the
worker's open Job.

What this build does not carry: the assignment act
itself (GR #1766 — the writers write claim columns only
as signals carry them, and no claim statement stands
here), the read layer's views beyond what the writers
need (GR #1767), the live deployment's subscription
widening that delivers the relation events (GR #1769 —
the shipped handler is this build's), and raw intake:
no writer stores a signal's raw payload, the draft's
first open question standing open.
