# The typed store (GR #1565)

Status: record
Read when: signal — The typed store (GR #1565)

The record of the journal generation's typed store.
Superseded as standing design by the domain layer
(GR #1760's lock-in, GR #1769's cutover, GR #2024: the
domain layer the only standing generation); the store
it describes was archived out of the live tree by
GR #2037 (PR #2054). The standing typed facts live in
the domain layer's schema and write side, carried in
the domain docs. What follows stands as the
generation's own account.

The chain's own traffic once stood dominated by its
evaluation churn: the journal was one undifferentiated
log, and every question a component asked of it was
answered by re-deriving state from the log — a staffing
evaluation that re-read the boards it had already read,
a router that re-parsed claim comments to know who held
an issue, a page whose two derivations could drift apart
on the same corpus. The re-derived form keeps the journal
as the movements record and stands the chain's **facts**
beside it in typed tables, in the journal's own database
(`gameright.signal.typedstore`): issues, deliveries,
evaluations, and the desk and component registries.
Claims stood among the tables until GR #1729: a claim is
not a board fact the boundary tables but a movement the
journal itself derives — the next section carries the
design — and the store's holder reads answer from that
derivation, in the same database.

Conversion happens **at the boundary**, in one registry
(`gameright.signal.convert`): every intake path — the
serve's webhook door, the adapter's poll — converts its
source records into envelope events through the registry,
and the boundary tables what it read in the same act, so
the store's board is complete by construction rather than
by a later pass. A webhook payload is a gateway to the
store, not an object of its own: the delivery's issue
object tables its row — and nothing else; its comment
folds no claim, because claim standing is the journal's
derivation, never a fold of board text.

The staffing evaluation derives from the store. Its board
is the typed issues table and the journal's claim
derivation read through the
sources' own shape, and its cycle makes **exactly zero
GitHub API calls** — every fact it reads already flowed
through the chain. A store whose board stands unseeded
refuses in plain words rather than reading an empty board
as no work. The evaluation's own health stands in the
store too: every cycle records its outcome in the
evaluations table — `ok`, `failed`, and `refused` for the
dead-letter case, whose dead count stands on the record —
so a dead evaluation is a row a reader can see, never a
silence, and the serve's `/health` answer carries the
last evaluations beside the journal's health.

Routing is a query over the claim derivation
(`router.route_query`): who holds an issue is one read
over the journal's derived standing claims, and the
router writes no standing of its own — its claim book is
its stall machinery, not a ledger — so the query and
every other reader read one derivation, the journal's.
Delivery is rows in the
deliveries table: a signal addressed to a desk stands as
a row until the serve's `/deliveries/ack` route marks it
delivered, and a desk's wake hook is one generic script
(`gameright signal wake-script`, generated from the
desk's registry entry) that asks the store for the desk's
undelivered rows and acknowledges them — no cursor, no
event-stream tail; the platform's own hook delivery is
the wake's carrier, and the row is its record. The drawn
set of desks and components derives from the store's
registries (`TypedStore.drawn_set`), never from an
enumeration taken by hand.
