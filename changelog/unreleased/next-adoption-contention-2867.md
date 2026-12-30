bump: minor
ship: yes
kind: fixed

Adoption contention in the signal domain layer is now
named and short-lived (GR #2867). Six consumers —
disposal, refill, reconcile, wiring, sweep and the
board router — held one transaction across a whole
pass, so a resting cycle's share locks stood against
a schema or read-layer adoption for the pass's whole
span and the adoption died at its sixty-second lock
bound against a holder nothing named. Each consumer
now runs at the item grain its own design already
stated — the wake row, the finish, the leg, the
trigger, the pool, the notice is the transaction —
so a changed view's exclusive lock waits at most one
item inside the bound. And a refusal that still
stands lands its own record: the refused apply,
after rolling back, reads the conflicting granted
holders from the lock state and writes the holder's
application name, pid, state, transaction age and
standing statement into a new standing table,
adoption_contentions, in the refusal's own
transaction; the failure it raises names the holder
in plain words, so the deployment's cycle log and
the next adoption meet a record instead of a
mystery.
