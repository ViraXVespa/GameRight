# The Surface Adapter: surface shapes and configurations

Status: current plan
Read when: signal — the Surface Adapter: surface shapes, orchestration as a mode, the support configuration, and Author-primary

**Surfaces are classified by shape.** A surface is
classified by where it lives and what it can reach —
never by the product it happens to be. Three shapes
stand. **Local:** a driver on the surface's own
machine reads its store directly; its wake is the
LISTEN form, and it works in checkouts on that
machine — the machine may be the Author's or a hosted
one; the directly-read store is what makes it local.
**Cloud:** the surface holds no store a driver can
read; its records move by the remote form, its
receiving stands in the support
configuration below or in deliveries it reads while
running, and its wake is its platform's subscriptions
standing as the cloud form of the listener
configuration. One operational instruction stands in
this shape's setup material, from a 2026-12-28
correction, and it is setup material, not a shape's
form: Bot does not get the database — a cloud surface
is not handed the layer's DSN for its vault; its
channels are the signed routes, the serve's routes
and the relay. What forms this shape's reach may
take beyond the signed routes stands open as
design, its candidates the direct forms: public
read routes on the database's face, and
communication by writing to the database itself —
neither needing the password-bearing connection
string in anyone's hands, a surface's credential
being its signing key or a scoped role of its own.
**Chat-only:** the surface cannot write
the repository at all; its work moves by the Author's
hand. Each shape's ingress, egress, wake, and
identity forms stand in its protocol path
(`protocol/surface-local.md`, `surface-cloud.md`,
`surface-web.md`); the named products are instances
of shapes — Grok CLI and Muse main
with its desks are local, Grok Bot and Grok Build
are cloud — never the paths themselves.
A new surface classifies itself by shape and takes
that shape's forms; a surface matching no shape stops
and asks, and the stop is correct — the shapes are
the answer it was missing (GR #2286).

**A fourth shape stands beside the three, and it is
not a surface's: persona** (GR #2271, slice 2). A
persona is an identity standing on a host surface —
it holds no store a driver can read, no desk of its
own, and no credential; it lives where its host
lives and is reached through its host's forms. Its
row in the layer names its host, its desk is the
routing resolution its host's listeners key on, and
its enrollment completes at its host surface's
verified presentation — the only presentation a
persona can stand on, priced in the Surface Adapter
piece's direct-address passage. The shape exists so
a persona's identity stands in the layer in its own
name, addressable by any enrolled surface directly,
rather than riding a relay desk's name as the
crossing's form had it.

**A surface's identity is its row in the layer.** The
`surfaces` table holds each surface's key, shape, desk
and credential method. `signal surface-setup` signs a
surface in under its key; the credential verifies it
([signal-surface-auth.md](signal-surface-auth.md)).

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
desk for a cloud surface.** Grok CLI's standing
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
it — Grok CLI the standing instance — and what it
makes possible beyond that: dynamic work routing
tables, routing derived from the layer's standing
state, the desk identity a listener watches standing
as a routing entry. A surface added in this
configuration is supported in the same standing as
any other: its drivers registered, its desk identity
on the layer, its work handed through the inbox.

**The drive's standing arrangement (GR #2271).**
Grok Bot's personas stood as desk-shaped identities
on its side, and the drive addressed its deliveries
to the relay desk — **Refactorer** — the personas
riding the delivery's summary and refs, Bot's egress
reading the relay desk's rows and POSTing them to
the desk's webhook routine. That was the arrangement
the drive's actuations proved, and the crossing's
first half: the direct-address build (GR #2271's
course; the Surface Adapter piece's direct-address
passage) has since landed whole — the
sender stands in the delivery row, the personas
stand as rows in the layer in the persona shape,
addressable by any enrolled surface directly, their
addresses resolving through the relay desk, which
stands demoted to exactly that resolution, and the
reply stands as a delivery addressed back to the
surface that spoke, its egress read keyed by the
persona's address beside its desk's. The crossing's
end (the course's fourth slice) retired the desk
form whole: the drive's posts stand addressed, to
an enrolled surface or persona, and the two
statements read as one design at two times, not as
a contradiction. A
surface listening for deliveries under its own desk
identity alone hears nothing of the drive; a surface
addressing a persona by its key now reaches it in
its own name.

**A desk's work stands as a pull-queue (GR #2304).**
A desk's triaged feed stands in the layer as
`desk_queue` rows — one per item, in the triaged
order, addressed by desk identity in the deliveries'
text form — and the desk takes its work from the
queue: `signal desk-queue` stands an item (held
where its staging has not landed, released when it
does), takes the head queued item (a taken item
re-reads as the desk's current work), and finishes
it on its outcome, the finish naming the next
standing. The queue, not a push, is the standing
source of work: a delivery is a notice, consumed
when its listener relays it, and a desk fed only by
notices idles when the notice runs out — the defect
this form cures. The relay in that sentence stood
in the crossing's form: under the settled delivery
form (the Surface Adapter piece's direct-address
passage, GR #2271), landed whole at the crossing's
end, the notice carries its sender, stands
addressed to the enrolled surface or persona, and
its reply stands as a delivery to the surface that
spoke; the desk-addressed write stands retired.
Movement reports through the
layer: the rows are the record. The feeding driver
— the machinery that hands a taken item to the
surface as a prompt its session acts on — is the
desk function's listener form, standing beside the
egress in the same configuration: listen, derive,
and hand are the desk function's acts, and an
inbox line a human carries into a session is the
handoff's form without the handoff. What the
session does once fed is the surface's own setup's
charge, under its own brief.

**The item's text is the session's whole charge
(GR #2331).** The driver hands the session the
item's text under a fixed header — claim and
finish discipline, no mode — so the mode the
charge intends stands in the item's own text at
stand time: work that is pool-shaped names the
pool form in itself (orchestrator mode, the
surface's own workers taking the items in
parallel, per-item returns); a course worked in
its staging's order and one card's work name
their forms the same way. No delivery standing
behind the item is the real charge. A charge
re-formed elsewhere is re-stood with the form in
its text: the re-formed item stands first, and
the superseded row closes by the by-id finish
on an outcome naming the re-stand, so the charge
never stands absent from the queue and no ghost
row stands beside its re-form.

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
