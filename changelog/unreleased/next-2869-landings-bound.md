bump: patch
ship: yes
kind: fixed

The landing leg (issue #2869) attempts a bounded slice of its eligibility per catch-up run — the oldest forty, in merge order — and states the deferred by number in its reconciliation. Its first live cycle priced the unbounded form: the era's backlog stood at 216 entry-less landings, two platform reads each, and the deployment runner's 480-second bound killed the cycle before anything landed. Successive cycles now drain the backlog in the same order, and the steady-state inflow stands far under the bound.
