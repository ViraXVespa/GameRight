# The relay (GR #1821)

Status: current plan
Read when: signal — The relay (GR #1821)

A worker that hits something it cannot understand to
continue does not despawn: it asks. The relay stands
in `domainrelay/` on the domain layer's machinery —
`relay_entries`, one row per exchange, and the asking
worker's flag, `workers.direction_relay_id`, null at
rest. The parked state derives from the flag standing
non-null, in the claims idiom, and the read layer
names it `direction_requested`: the workers panel
carries the flag and the derived state, the relay
panel carries the exchanges, and a parked worker
stands in the prepared document for exactly as long
as its wait stands.

The ask is one call — `gameright signal relay-ask` —
and one transaction: the entry written, the flag set,
the notice fired at commit on the relay's own channel
(`gameright_relay`, the entry as its key, never the
record). The call then LISTENs and hangs — no polling
anywhere in the path — until the answer's write wakes
it; it re-reads its entry, prints the answer to its
own output as its return (from the worker's side, the
call simply answers, like any call that took a while),
and clears its flag in the act of resuming. The desk
side is `gameright signal relay-answer`: the answer,
its answerer, and its moment written to the entry's
own row. The authority is enforced by the answering
worker's row — the entry's target, its target's desk
root, and main; anyone else's answer is refused in
plain words. A desk closing an entry by hand
(`--close`) is the same write with the closing words
as the answer. No outer bound stands in the
machinery: a wait ends by an answer or a close. The
desks' notice of a standing ask rides the consumers'
standing form — `RelayDesk`, a wake-and-reread
consumer on the relay channel, reading the open
entries standing for its desk through the read
layer's views.

The wait is re-enterable, because the state lives in
the row, not in the call. A call cut by the tool
surface's timeout re-fires the ask against the same
entry (`--relay-id`, or the standing flag itself —
the ask is idempotent by both) and an answer that
landed meanwhile returns immediately. A restart
leaves the parked state standing in the prepared
document with the entry whole for its re-attach.
Both are rehearsed cases in the build's proof, not
surprises.
