# The Surface Adapter (GR #1723)

Status: current plan
Read when: signal — The Surface Adapter (GR #1723)

The new signal system's per-surface app (the design of
record, GR #1721), in the Author's naming: the app as a
whole is the **Surface Adapter**; its ingestion part is the
Surface Monitor; its outbound part — uniform NOTIFY events
converted into predictable agentic responses from the
configured surface — is the Surface Realizer. Her
distillation places the same step on both sides of the
signal's standing store: Surface Input -> Made
ingestible -> Written to the store; Store Event -> Made
ingestible -> Surface Processes NOTIFY — and the
made-ingestible step is the swappable drivers. As
designed, that store was the journal; the ingestion half
now stands on the domain layer (the Monitor's landing,
GR #1957, stated in the Surface Monitor piece). The
journal-era realization module is that generation's
outbound half. A desk's egress in this generation is a
consumer woken by PostgreSQL NOTIFY (the consumption
piece, GR #1768): the notice wakes a re-read of the
standing outbox, and the desk's main session acts.
Grok CLI's egress is that consumer (GR #2256).

`surfaceadapter` is that app: one process per surface, its
governing logics — the wake's shape (filesystem events as
the accelerator, the kept cursor as the truth, a slow
backstop cycle behind both — GR #1723's settled weighing,
poll-only standing as the unweighed default it replaced),
the cursor's keeping, the notify cycle's shape — identical
on every surface, and its per-surface difference carried
entirely by its drivers. An ingestion driver reads its surface's input
and makes each record an envelope event; a realization
driver makes a store event into the surface's notice.
A new surface is added by writing its drivers and
registering their factory, never by forking the app.

**The adapter boundary.** What is one is the layer's
side of the boundary: the normalization that makes a
surface's records ingestible, the sink they land in,
and the notice shape — the form in which a surface's
records enter the layer is the same for every surface.
The surface's side of its adapter is shaped by where
the surface lives: a local surface reads its own
machine's store directly; a cloud surface has no local
store to read, and its records move by the remote form
— signed egress and the serve's observation route. **One
operational instruction stands in the cloud surfaces'
setup material, from a 2026-12-28 correction, and it
is setup material, not architecture**: Bot does not
get the database — a cloud surface is not handed the
layer's DSN for its vault; its channels are the
signed routes, the serve's routes and the relay.
**What forms a surface's reach may take beyond the
signed routes stands open as design.** The direct
forms stand as the question's candidates: public
read routes on the database's face, and
communication by writing to the database itself —
the layer's own center, the writes standing as the
triggers, a surface's POST that write one hop
removed. Neither needs the password-bearing
connection string in anyone's hands: a surface's
credential is its signing key, or a scoped role of
its own (the house's `gameright_admin` role the
standing precedent). A
difference on the surface's side is its design working,
not a second dialect of the layer's side. The local
form stands in the Surface Monitor piece; the cloud
form stands in the reported-path-only ingress piece.

**Direct address: the delivery form (GR #2271).**
A delivery carries its sender: the sender stands
in the row as a **surfaces-table key, never free
text** — resolved from the verified session where
the write arrives through the serve, and from the
caller's enrolled identity on the channel-bound
routes. The split covers both standing callers:
the single-App attestation verifies surface
presentations at the serve, but the delivery
write's callers include desk-side machinery —
main's own writes among them — whose route is the
layer's authenticated channel, carrying no
GitHub-verifiable presentation; an attestation-only
sender would exclude the very surfaces the form
exists to name. A key that does not stand enrolled
is refused whole. The address is the enrolled
surface or persona key: reachability is a property
of enrollment, not of the relay member that
enrolled the addressee — any enrolled surface
addresses any enrolled persona directly. The desk
is not deleted from the path — the ack machinery
and the standing listeners key on it today — it is
demoted to a routing resolution: the machinery
resolves surface → its standing listener through
the surfaces row's desk. The reply stands as its
own: a delivery addressed to the original sender,
the original delivery's id in its refs, presented
in the addressed surface's pending set as a
delivery — the card post remains the public record
of an exchange, no longer its channel. The
desk-addressed write stood as the crossing's form
until the crossing's end retired it — no two forms
of one system maintained in parallel. **The course's first slice stands
landed**: the sender stands in the delivery row —
the write resolves a named sender against the
surfaces table and refuses a key that does not
stand enrolled whole, and the standing write takes
its sender from the caller's own surface
configuration, never from a name typed as the
sender; a write naming no sender stands
sender-less in the crossing's form, and the rows
written before the sender stood stand sender-less
as history. **Personas' identity stands decided
(the course's second slice): persona rows in a
persona shape.** A persona stands as a row in the
surfaces table, in a shape of its own — `persona` —
declared with its host surface named in the row's
`host`, holding no credential and no binding of its
own; its enrollment completes at its host surface's
verified presentation, and the host's revocation
unenrols it with the host's own binding. The
alternative — persona-named addresses resolving to
the host surface, the persona standing in no row —
was refused on the premise's own ground:
reachability is a property of enrollment, and an
address that resolves through a name table beside
the registry leaves the addressed persona's
identity standing nowhere in the layer, its work
landing in the host's pending set wearing only the
relay desk's name one level down — the seam this
form exists to cure, in a smaller frame. A persona
is not a surface: it holds no store, no desk of its
own, and no credential to present; its desk is the
routing resolution its standing listeners key on.
**The course's second slice stands landed**:
the address stands in the delivery row beside the
sender — the write resolves a named addressee
against the surfaces table in its own transaction
and refuses a key that does not stand enrolled
whole, the row's desk becomes the resolved row's
desk, and a desk named beside the address that
disagrees with the resolution refuses whole; the
standing write takes its address from `--to`, an
enrolled surface or persona key, with `--desk`
standing as the address's resolution during the
crossing; the serve's pending-set read resolves an
argument standing as a surfaces key to its row's
desk and carries the addressee, and the egress's
pending relay carries the addressee in the posted
delivery. A write naming no address stands
address-less in the crossing's form, and the rows
written before the address stood stand address-less
as history. The five personas the corpus names —
Refactorer, GraphPaw, Piper, Toolio, Bottie Boop —
stand declared in the layer's seed on their host
Grok Bot, at the relay desk the drive proved.
**The course's third slice stands landed**: the
reply stands as a delivery — the write derives a
reply's address from the original delivery's row,
its sender resolved through the standing address
path at reply time, and stands the original's id
in the reply's refs under the `reply_to` key; the
replier's own sender stands as the first slice
built it, and its ask as the ask's passage below
states. An original standing as no row, an
original standing sender-less, and an address
named beside the reply that disagrees with the
derived address each refuse the write whole: a
reply to a sender-less row is not a form the
layer carries — speech to its desk stands in the
desk form, and is not a reply. The standing write
takes the reply form through `--reply-to`. The
serve's pending-set read presents the reply as a
delivery, its sender, addressee, ask, and refs
standing in the answer as they stand for every
row; and the egress's pending relay carries the
address-keyed read beside its desk read — the
undelivered rows standing in a persona's name,
read by that name — so Bot's routines take
deliveries addressed to their personas in the
personas' own names. The crossing's end (the
fourth slice) stands landed in its own statement
below.

**The course's fourth slice stands landed — the
crossing's end**: the write takes its address
alone. `write_delivery` names no desk: a write
names an enrolled addressee or answers a standing
delivery, the desk derived at the write from the
address's own row, and a write naming neither
refuses whole under its named refusal — the desk
is the address's resolution, never its substitute.
The standing write takes `--to` or `--reply-to`
and refuses a call naming neither in plain words;
the retired `--desk` argument stands nowhere in
the registry. The one machinery derivation that
rode the addressed write writes its discharge
notice by its own insert in the consumers' shape,
its rows standing exactly as they stood. Standing
rows written address-less before the address stood
stand as history, read by the desk they carry.
Every standing caller of the write stands in the
address form; the retired form stands nowhere in
the write, the command, or the specimens.

**The delivery form's ask (GR #2448).**
A delivery carries its ask: what the delivery
asks its addressed surface to take up, in plain
words, standing in the row as `ask` beside the
summary. The ask is stated by the write —
`signal deliver`'s `--ask` — and the write's
answer names the form the row stands in: ask
carried, or notice. A row carrying no ask stands
in the notice form: it asks for nothing and is
filed quietly by design, and standing rows stand
ask-less as history. The reads carry the ask
whole — the serve's `GET /deliveries` answer and
the relay's webhook payload carry it beside the
fields they already carry — so what is being
asked stands in the row itself, never left to
the summary's prose to imply.

**The actuator (GR #2448).** An acked delivery
becomes work on the addressed surface's own side,
in the form its shape carries. For a cloud
surface, the webhook routine's own actuation: the
routine's contract carries the actuation
instruction (the Grok Bot driver piece states
Bot's form), a delivery carrying an ask is taken
up in the routine's own firing, and the firing
record is the surface's `started` observation
naming the delivery, in the standing source-key
form. For the desk surfaces, the uptake forms
that already stand: the pull-queue's take, which
hands a taken item to the surface as a prompt its
session acts on, and the wake's delivery into the
session under the standing instruction to take
each delivery up on its own record. The failure
form stands as a named state, not a silence: an
ask-carrying delivery, acked, with no `started`
observation naming it, standing past the standing
hour from its ack, pictures as the fired
condition `delivery-unactuated` in the standing
conditions view, its ground carrying the delivery,
its desk, its ask, and its ack moment.

**Surfaces are classified by shape**, **orchestration is a mode, not a shape**, the full support configuration (a local surface as a desk for a cloud surface), and **Author-primary** stand in [surface shapes and configurations](signal-surface-adapter-shapes-and-configurations.md).

**The wake form: NOTIFY is the given.** The layer's
native wake is PostgreSQL NOTIFY, and it stands as
the given at the boundary for every surface — a new
surface reads it at setup, it does not invent its
own. A surface with a store or a daemon of its own
LISTENs on the layer's channels and blocks on the
notify stream: the wake is the trigger, and its
reads — of the standing rows the wake names — are
what the wake sets in motion, never a poll standing
in the wake's place. A cloud surface holds no
connection of its own to listen on, and it is woken
through the support configuration above: the local
surface desking for it listens in its stead and
appends its pending deliveries to the inbox it
watches, so the wake reaches it in the inbox form
rather than by a connection it cannot hold. **Bot's
wake is the relay/webhook leg**: the house-side relay
LISTENs on `gameright_presentation` and POSTs signed
payloads to the desk's webhook routine URL (the Grok
Bot driver piece) — the layer's own wake reaching the
cloud surface through the relay, no poll standing in
its place. The inbox form above is the form for the
support configuration it stands in — a local surface
desking for a surface that can read a store on a
machine they share, Grok CLI's standing machinery its
first instance — and the generated wake hook's poll of
`GET /deliveries` (the signal code's per-desk generated
script, acking the rows it carries in the same poll) is
the platform-hook form: the hook runtime's cadence is
that platform's only clock, standing for a desk whose
platform gives it a hook runtime and no routine the
relay can POST to. Neither is Bot's wake, and neither
stands as an unnamed alternative to it. A
surface's platform idiom — polling an endpoint,
watching a file on a timer — is never the wake form
where the layer's own wake stands; where a surface's
records describe polling, they describe the idiom,
not the design.

**Purview: a flag rises only from within the raising
surface's own purview.** Each surface raises anything
flagged to the Author only from within its own
purview. Purview follows the mode the surface stands
in: a surface in pseudo-desk mode carries the primary
surface's purview — the purview of the surface it
desks for; a surface in co-orchestrator mode carries
the primary surface's purview, which is how an
orchestrator raises across desks without leaving its
purview; outside those modes, a surface's purview is
its own. A flag outside the standing purview does not
rise from the wrong surface: it routes to the owning
surface. The surface she is on is the router; a cloud
seat routes only while she directs through it. The
egress this record stands (GR #2256) has two routes.
The desk route reads the deliveries addressed to this
surface's own desk, Grok CLI, or to a layer desk it
is sitting: GameRight, DepthDriver, WhatDwellsBelow.
Main routes, and the owner is not a desk. That read
is the direct-address form's routing resolution:
the settled address is the enrolled surface or
persona key, and the desk read is how the address
resolves to this surface's standing listener. The
exception route reads the wakes addressed to the owner
by name, and its purview is the workers and cards in
this surface's own observations.

The first driver set is Muse's (`musedriver`): its
ingestion driver reads new transcript lines past a
per-file byte cursor, making each record ingestible as a
`surface.record` event keyed by the record's own identity,
so the same record read twice keys identically. The
transcript layout it reads — sessions as folders under
one root, `agent-<agent_id>/sessions/<session_id>.jsonl` —
is the previous runtime generation's store, proved over
the store that then stood (GR #1724's face, PR #1740);
the current runtime writes no such file on this machine,
and its standing store is the agents folder — one
directory per agent, its exec logs and tool-output
snapshots written as the work happens — whose Monitor
derivation the Surface Monitor piece states whole, with
its proving read (GR #2009). What a
record means — the lifecycle the Monitor derives from
session data — is GR #1724's build on the ingestion
driver's shape; the response machinery that answers a
notice is GR #1725's build on the notice form. The second
driver set is Grok CLI's (`grokdriver`, GR #1749): the
Monitor's Grok driver standing under the same interface,
its records made ingestible in the same form and its
factory registered beside Muse's, so the app reads the
Grok store under the same wake as it reads Muse's
standing store. The factory carries the ingestion half
only. The desk's egress is the NOTIFY consumer, not a
realization driver on the factory (GR #2256). The
process form stands as `gameright signal adapter` (one
cycle), and the module's `main` with `--interval` stands
as the per-surface process; the Monitor's standing
deployment form is its domain landing (GR #1957) — the
deployment runner over the domain sink, beside the domain
consumers.
