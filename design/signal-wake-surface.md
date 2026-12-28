# The wake surface (GR #1855)

Status: current plan
Read when: signal — The wake surface (GR #1855)

Nothing woke the orchestrator when the record
changed, so the chain's own principle now applies to
its orchestrator: the writes themselves wake main.
The surface stands in `domainwake/` —
`wake_entries`, one row per event of the classes
the surface carries, written by the occasioning
write in its own transaction: a blocker-class card
entered (carrying the board's priority vocabulary,
or a native blocked-by entered against standing
work), a pull request opened by an out-of-house
worker (judged from the delivery's facts together —
the author beside the branch), a worker standing
stopped (a relay ask, a death, a flag stop), a
comment landed by the principal, and a claim
judgment refused.

The routing stands re-derived (GR #2184, from the
ledger on GR #2165) and corrected for the Author's
own surface (GR #2256). The surface was the
orchestrator's by construction, so every class
inherited main as its consumer; the re-derivation
keyed each class to the act it occasions, and the
read surface derives each row's consumer from the
facts the row carries, desk-keyed by the subject's
owning desk in the router's standing derivation.
The blocker, comment, and standing-condition
classes are the owning desks'; a death and a relay
ask are the stopped worker's and the addressee's
desks'. The exception surface is the Author's —
the repository owner, not a cloud seat standing in
for her: a genuinely outside opening (its act the
observation), a flag stop (its act carrying the
stop to the Author), and a blocked-by whose
blocking card stands under another desk (a
cross-desk collision). Two classes stand retired
as wake classes: a finish whose seat stands
unrefilled — the refill loop's own unfilled
outcome, retired into the loop's deliveries record
under GR #1855's founding clause, now the loop
stands closed — and the refused claim, whose
record stands written as a record, carrying no
wake, no routing, and no disposal queue. Retired
rows state the consumer `record`: complete as
written, awaiting no act.

A worker row whose parentage chain reaches no
desk root — its row stands parentless, the
composition's root the worker itself, of no desk
kind — derives no desk from the composition, and
the composition never names the worker its own
consumer. For those rows the seat's repo/issue
derivation stands as the fallback (GR #2267):
the seat's name in the house seat form — the
repository shorthand and the card's number —
joined through the mirrored issue to its
repository and the assignments relation to the
owning desk; a `main-` seat to the Author's
surface; and, where the name stands outside the
seat form, the wake's tree in the worktree path
form, its repository segment and leading number
joined the same way. The fallback stands behind
the composition in the two worker-keyed branches
(the stopped worker's and the standing
condition's): where the composition derives a
desk it governs, and a row no form reads states
no consumer, as before — the derivation invents
nothing. The revival candidate is the fallback's
standing ground: a cross-desk seat standing
cleared, whose revival its own desk performs,
routes by the card it stood on.

The rows are the record, not the wake. The wake is
the NOTIFY each occasioning write fires on the wake
channel (`gameright_wake`) inside its own
transaction, delivered at commit with a key payload,
and a standing listener
(`WakeListener`, the relay's proved shape) hands
each arrival's row to its caller. Where the row's
consumer is the Author, the surface whose purview
holds the subject raises it (GR #2256). This
egress reads its own purview as the workers and
cards in its own observations. A NOTIFY wakes a
re-read of that standing row, and that session
acts. A flag outside that purview stays with the
owning surface. The last hop into a cloud seat's
chat, while she directs through that seat, is an
arrival in the house's event-hook form — a hook
standing on the listener,
whose write on an event fires that seat's attention. Every row ends by its disposition,
acted or named as no-act with its reason
(`dispose_wake`); the read layer carries the rows as
the `wake_entries` panel and a member of the composed
document, standing open until their disposition
lands.

Two completions close the lifecycle (GR #2134). A
blocked-by beginning's wake is consumed by its own
cycle's end: the discharge — the relation removed,
or the blocking card closed — disposes the
beginning's row in the discharge write's own
transaction, acted, its reason the discharge itself,
whether or not a staged grouping stands behind the
member; the grouping's discharge wake is a different
row, consumed by the draw. And an entry no consumer
claims ages into a standing condition rather than
silence: past one hour undisposed it stands in
`standing_conditions` as a `wake-undisposed`
instance, its ground naming its kind, subject, and
age — pictured, not fired, deliberately: firing it
would write a wake about a wake, itself undisposed
in the same table. The naming is the view; the
disposal remains the consuming act's. The retired
record classes stand outside that picture: a
record awaits no consumer, and does not age into
one.

A third completion stands beside them (GR #2179):
**disposal re-derived on observation.** The classes
whose designated consumer was main's hand — and any
row whose consuming act never comes — are read each
cycle by a standing disposal consumer, and a row
whose ground the layer observes as passed ends
no-act, the passed ground as its stated reason. A
ground passes in one sense only: the act the wake
summoned can no longer be taken on its subject, read
from the subject's standing state — its card closed
or claimed or out of the class it entered carrying,
its pull request merged or closed, its worker
finished, its stop cleared or answered, its
condition instance no longer standing, its
grouping's umbrella closed. The disposal's key is
the observation itself, not a consumer's next
cycle: grounds pass through writes that fire no
wake, and a pile that waits for acts grows past
the disposal that stands — the census that priced
it (GR #2165) read hundreds of rows whose grounds
had already passed, waiting. The same ledger's
routing re-derivation bounds the form from the
other side: two classes retire as wake classes —
`seat-unrefilled`, into the refill loop's own
deliveries record, and `claim-refused`, into the
refusal record its chain writes — and retired
classes leave the pile by the route change, not
by this disposal; the consumer never judges them.
One class carries a bound, stated: a
principal-comment row ends on the observation
only when its card stands closed; on an open card
the layer holds no observation of the comment's
consumption — that record is its designated
consumer's side of the surface (GR #2184) — and
the row waits for that consumer's hand. What the
observation does not pass, the pile keeps, and
`wake-undisposed` pictures exactly that remainder:
the genuinely standing set.

## The channels, whole — the NOTIFY registry

Every NOTIFY in the system stands on one of five
channels, and this registry is their single source
of truth (GR #2292): a surface reading it can name
every channel it will meet and what each is for,
without reading code. A payload is always a key,
never the record — the row is the record, the
NOTIFY is the wake, on every channel alike.

- **`gameright_domain`** — the state channel. Fired
  by the domain writer at commit on a state change,
  and by the schema's triggers on the domain tables.
  Listened to by the domain consumers (the refill,
  revival, and escalation derivations stand on it)
  and by local egress writers. Purpose: the layer's
  state changed; re-derive from the rows.
- **`gameright_presentation`** — the composed
  picture's channel. Fired by a trigger at commit on
  a change to any table in the composition's
  notified set; the payload is the changed table's
  name. Listened to by the presentation composition
  (the served state and the page) and by the cloud
  surfaces' egress relays. Purpose: the composed
  picture changed; refresh and re-read.
- **`gameright_wake`** — this piece's channel. Fired
  by the occasioning writes inside their own
  transactions, with a key payload naming the wake
  row. Listened to by the standing wake listener,
  which hands each arrival's row to its consumer.
  Purpose: a wake row stands; read it and dispose
  of it.
- **`gameright_relay`** — the direction channel.
  Fired by the relay writer at commit — the ask
  fires it, and the answer fires it the same way —
  with the relay entry as its key. Listened to by
  the waiting worker's own call, which hangs on it,
  and by the desks and main for their rows.
  Purpose: a worker asks for direction; the answer
  wakes the waiter.
- **`gameright_claims`** — the claims channel. Fired
  on a claim change, its payload one claim change in
  the stated notice form. Listened to by the
  claiming consumer, which stands on it beside the
  domain channel. Purpose: a claim moved; re-read
  the claim ground.

The journal generation's channel retired with that
generation and stands on no row here. A channel
standing in the code with no row in this registry —
or a row with no channel standing behind it — is
drift, and the registry's census ground is the
code's five channel definitions.
