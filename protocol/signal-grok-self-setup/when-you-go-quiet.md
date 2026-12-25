## When you go quiet

The stall timer is **1800 seconds** from your last
reported movement. A worker standing open past it fires
a `worker-reported-stall` flag, marked **observed**,
routed to your desk and the orchestrator. It is a
reading, not an accusation — work that legitimately runs
long can publish an interim movement (any event under
the same worker id refreshes its last-movement moment),
and a finished published late still closes the worker
and clears the episode. What never happens: a death
inferred from your silence, or a seat-comparison verdict
against a substrate you declared you do not have. If
you crash mid-work, your GitHub movement — the beacon,
your PRs, your comments — is the witness the house
reads, and your next started is picked up as your
return.
