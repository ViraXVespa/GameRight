# The reconciler noticing and the launcher (GR #1822)

Status: current plan
Read when: signal — The reconciler noticing and the launcher (GR #1822)

The reconciler exists so divergences no signal
announces still get corrected; the noticing exists so
its existence is itself standing state, readable
without reading its code. It stands in the read
layer, in two members of the prepared document.

The first is the **conditions**: the divergences the
reconciler watches for, stated as standing state —
one row per standing instance in the
`standing_conditions` view, carried in the document's
`conditions` member and its own panel. Each row names
the condition in the audit's plain words, the table
and row the instance stands on, the row's natural
key, its ground in plain words, and the moment the
ground dates from. The four classes are the
reconciler's own — stale-claim, orphaned-job,
stranded-worktree, stranded-resource — and the house
order's branch stands beside them
(`order-nonconformance`, GR #1558: work standing
open outside a standing order's pool); each reads
its holder's or worker's standing whole: finished in
the tables, died under the launcher, or open with no
sign of life. That third form is the build's reason:
the corrected audit on the card proved divergences of
these classes whose holder or worker never lands in
the tables as finished at all, so the branch's
narrower query cannot see them — "never happened" has
nothing to do with "can be detected." The condition
stands readable either way; the ground states which
form the instance presents.

The set, reconciled — the response each kind carries, stated per kind (fired by the pass, corrected by the pass, or pictured only) — stands in [the condition responses](signal-reconciler-condition-responses.md).

The second member is the **corrections**: the
reconciler's own acts, persisted in the
`reconciler_corrections` table in the pass's own
transaction — kind, table, row, ground, and the
moment — and carried in the document's `corrections`
member, newest first. A correction that stands
unrecorded cannot happen; a clean pass adds nothing.
The census carries the noticing as counts by class
beside the corrections' total. The page's work panel
renders both members in the standing-record grammar —
the conditions named with their grounds, the
corrections as counts by class with their recent
grounds — never a firing count.

The standing-conditions slice (GR #1945–#1948, GR #1951), the course's own silence (GR #2182), the firing classes, and the board's `systemic-red` (GR #2201) with its escalation tiers stand in [the standing-condition slices](signal-reconciler-standing-condition-slices.md).

"No sign of life" is the read layer's aged standing,
stated on the worker's own row: a worker's last
movement is the newest trace it leaves anywhere in
the record — its row's current version, its Jobs'
starts and finishes, its claims, its flag stops — and
the head is the record's own latest movement, never
the wall clock, so the prepared state changes only
when the record changes. A worker stands aged when it
stands open, is no desk or Surface root (the
assignments table names the roots; a root's silence
is its standing), stands under no open flag stop (a
stopped worker never ages — the stop explains the
silence), and its last movement stands more than the
stale age — 7,200 seconds, the fold's own weighing
(GR #1365) — behind the head. A movement landing on
the worker un-ages it at the next refresh.

The launcher is the noticing's second half, and its
split is the card's: the house's own processes can be
wrapped, the runtime's own seat-spawning cannot, from
inside. For the wrapped half, `domainlaunch.py`'s
`DomainLauncher` holds a worker's identity and runs
its process in the foreground: the worker's row
stands opened in the write side's started form before
the call (a row already standing open is adopted, not
re-opened), and the ending is written through the
write side's `worker_exit` in the act — a clean exit
writes **finished**; any other exit writes a new
standing, **died**, with the exit state standing on
the row (the code, the signal by name, or that the
process could not be started), the pair held by a
check on the row: the exit state stands exactly on
died rows. The Job closes in the same act — finished,
or died with the exit state as its proof — the claims
clear as at any close, and the NOTIFY fires in the
act, so the desk learns of the death from the
record's own signal. The condition stands in the
noticing named **died-unexpectedly**, its ground
carrying the exit state. Its consumer is the revival
rule: the desk attempts the revival into the stopped
seat's own conversation while the seat still stands.
The rule's scope is the species where a seat can stand
stopped with its turn open; the flag-stop species
stands outside it — a flag-stopped seat closes its
turn in the act and is answered by succession (the
flag-stop piece carries the form).

The launcher's record continues in [Part 2](signal-reconciler-noticing-and-launcher-part2.md).
