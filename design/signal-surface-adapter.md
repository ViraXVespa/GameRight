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
Grok Build's egress is that consumer (GR #2256).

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
— signed egress and the serve's observation route. A
difference on the surface's side is its design working,
not a second dialect of the layer's side. The local
form stands in the Surface Monitor piece; the cloud
form stands in the reported-path-only ingress piece.

**Surfaces are classified by shape.** A surface is
classified by where it lives and what it can reach —
never by the product it happens to be. Three shapes
stand. **Local:** a driver on the surface's own
machine reads its store directly; its wake is the
LISTEN form, and it works in checkouts on that
machine — the machine may be the Author's or a hosted
one; the directly-read store is what makes it local.
**Cloud:** the surface holds no store a driver can
read and no database reach; its records move by the
remote form, its receiving stands in the support
configuration below or in deliveries it reads while
running, and its wake is its platform's subscriptions
standing as the cloud form of the listener
configuration. **Chat-only:** the surface cannot write
the repository at all; its work moves by the Author's
hand. Each shape's ingress, egress, wake, and
identity forms stand in its protocol path
(`protocol/surface-local.md`, `surface-cloud.md`,
`surface-web.md`); the named products are instances
of shapes — Grok Build's local session and Muse main
with its desks are local, Grok Bot and Grok Build's
cloud agent are cloud — never the paths themselves.
A new surface classifies itself by shape and takes
that shape's forms; a surface matching no shape stops
and asks, and the stop is correct — the shapes are
the answer it was missing (GR #2286).

**Orchestration is a mode, not a shape.** Every
surface is its own orchestrator outside pseudo-desk
mode: it routes its own seats and its own work, and
its purview is its own (the purview passage below).
The modes a surface can stand in — its own
orchestrator by default, pseudo-desk for another
surface, co-orchestrator beside a paired primary —
govern routing and purview; they do not change the
surface's shape, and no shape is named for a mode.

**A full support configuration: a local surface as a
desk for a cloud surface.** Grok Build's standing
machinery is its first instance: a local listener on
the domain channels appends the layer's pending
notices to a local inbox a session watches — the desk
function (listen, derive, hand a surface its work)
performed by a local surface. The same shape desks
for a cloud surface, which holds no local store and
no database reach of its own: the local surface
listens and derives, and hands the cloud surface its
work through the inbox form. The configuration rides
the boundary above unchanged — the layer's side stays
one; the inbox is a surface-side form, the local
surface's way of standing between the layer and a
surface that cannot reach the layer itself. Its
payoff is the local surface fully utilized through
it — Grok Build the standing instance — and what it
makes possible beyond that: dynamic work routing
tables, routing derived from the layer's standing
state, the desk identity a listener watches standing
as a routing entry. A surface added in this
configuration is supported in the same standing as
any other: its drivers registered, its desk identity
on the layer, its work handed through the inbox.

**Author-primary.** A different configuration, and
the local surface's own: when the Author is on this
surface, her ownership and design authority come
with her, and this surface routes. It is not a
passthrough through a cloud seat, and a cloud seat
is not the owner of the repository or the database.
Exception wakes may name her as their consumer —
an outside opening, a flag stop, a cross-desk
collision, an escalation past the owning desk.
A cloud seat's main routes only while she directs
through that seat. The help-a-cloud-surface
configuration above stays as it stands; it is not
this route.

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
rather than by a connection it cannot hold. A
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
surface's own desk, Grok Build, or to a layer desk it
is sitting: GameRight, DepthDriver, WhatDwellsBelow.
Main routes, and the owner is not a desk. The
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
driver set is Grok Build's (`grokdriver`, GR #1749): the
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
