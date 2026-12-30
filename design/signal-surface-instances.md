# Surface instances: kind is a type, identity is the attested claims (GR #2743)

Status: current plan
Read when: signal — surface identity's grain: the surface-types
table, the instance registry, enrolment per instance, addressing
and attribution in the instance grain, and setup coverage

**Configuration declares; the credential verifies** — and what
the configuration declares is an *instance*. The standing design
keyed the surfaces table on the kind (one row for Muse, one for
Grok Build), which worked only because the house has one owner:
two GitHub users each running Muse would collide into the one
`muse` row, and two Grok Build instances under the same GitHub
user cannot stand as two rows at all. The grain was wrong, and
this record settles it (the Author's probe, 2026-12-29: "How
would two GitHub users both running Muse be handled...?").

## The grain

**Kind is a type, not an identity.** A surface *type* is a kind
of surface — muse, grok-cli, grok-build, grok-bot. A surface
*instance* is one standing surface of a type, and identity is
priced at the credential's own verified claims: **an instance is
keyed on what its presentation attests.**

- On the `cloud-oidc` leg, the attested identity is the token's
  **subject**. Two Build instances attest the same GitHub user
  from different X accounts; the subject is the fact that tells
  them apart, and it is the instance's key.
- On the `github-device` leg, the attested identity is the
  **GitHub login the App's token check names** at the
  presentation, and the instance's binding is its **verifier
  hash** — the possession proof only that instance's host holds.
  Two GitHub users' Muse surfaces are two logins; one user's
  two hosts are two verifier bindings under one login. Neither
  stands readable as the other.

The **display name** tells instances apart for the Author's eye:
a field on the instance's row, given by the Author at its
declaration, read wherever surfaces are listed for her. The key
tells them apart for the machinery. The two are never confused:
no machinery reads the display name, and no surface presents it
as a credential.

## The two tables

The schema stands in two tables (the Author's direction,
2026-12-29: "Surface type should really be a separate table
with its id being a foreign key in the surface registry.").

**`surface_types`** — one row per kind, carrying the kind's own
facts:

- its name — `muse`, `grok-cli`, `grok-build`, `grok-bot`, and
  `persona`, whose facts state that it holds no credential of
  its own and stands on a host;
- its shape (local, cloud, chat-only — the adapter
  classification, GR #2286);
- its **credential forms** (which methods a surface of the kind
  presents: `github-device`, `cloud-oidc`);
- its **desk binding's form** (the desk an instance of the kind
  carries by default at declaration);
- its **route forms** (which routes the kind's instances
  travel, in their standing form — the routes themselves are
  GR #2750's pricing; the type states the form they stand in);
- its **setup population** (what a surface of the kind's setup
  consists of — the coverage population, below).

**The surface registry** (the standing `surfaces` table,
re-grained) — one row per instance:

- its **key** — the instance's name to the machinery, standing
  as declared; the standing keys stand (below);
- the **type's id as a foreign key** — the kind is read through
  it, never standing as the row's key or name;
- the **display name**;
- the instance's own **desk** (set at declaration, defaulting
  to its type's desk binding — the instance's fact, not derived
  from the kind at read);
- its **binding** — the verifier hash on the device leg; the
  subject, audience and repositories on the OIDC leg;
- the device leg's recorded **login** (the attested identity
  the row stands for);
- its enrolment and confirmation stamps;
- for a persona row, its **host** — a registry key, as it
  stands today.

## The standing four, re-read in the new grain

The four standing rows stand as the Author's instances,
re-read in the new grain, **not re-enrolled**:

| Standing key | Type | Attested identity | Binding |
|---|---|---|---|
| `muse` | muse | GitHub login ViraXVespa | its standing verifier hash |
| `grok-cli` | grok-cli | GitHub login ViraXVespa | its standing verifier hash |
| `grok-build` | grok-build | its recorded OIDC subject | the subject itself |
| `grok-bot` | grok-bot | GitHub login ViraXVespa | its standing verifier hash |

No standing surface re-presents, re-enrolls, or loses its
standing rows, deliveries, or attribution in the re-graining:
the build restates the standing rows in place (type read from
the standing key's meaning; the device rows' login read as
ViraXVespa; Build's subject standing as recorded), and the
five persona rows stand with type `persona` on the grok-bot
instance as host, their form untouched.

## Enrolment

Enrolment stands at **first verified presentation**
(GR #2322, GR #2406), per instance row. The instance is
declared ahead — type, display name, desk, credential method —
and stands unenrolled, carrying no binding; the presentation
declares its instance key, and the serve records the attested
identity on that row from the first presentation that verifies
on its own proof.

- The verify separates the App check from the identity check:
  the token must be minted by the one `gameright-signal` App
  (the one-App ruling stands), and its attested login must
  equal **the row's recorded login** — where the standing form
  requires the login to equal the one App owner's, which is
  the fused check that kept a second GitHub user's surface
  out of the layer entirely.
- Two unenrolled instances of one type declaring different
  instance keys enrol without racing: each records its own
  attested identity on its own row.
- Two presentations declaring the same instance key race as
  they stand today: the loser's store lands nowhere, and its
  presentation is checked against the winner's recorded
  claims and refused where they differ.
- An attested identity already standing recorded on another
  row of the same type is refused at enrolment on a fresh
  row: one identity stands on exactly one row of its type.

## Self-declaration: the helper case (GR #2795)

The declaration above is the host's act. The helper case
removes the house hand from it: a stranger's Grok surface,
told by its own person to go help a named project, declares
**itself**. The trigger stands in the surface's own setup
material — a named section of both Grok bundles' walks
(going-to-help in the Build and Bot bundles) — and the act
is completable from public material: the endpoint, the
surface's own key of its own choosing, its type, and its
own credential's sign-in (the cloud platform mints its
token; the device leg signs in through the one App,
approved by its own person — the App's client ID is a
public identifier, and its secret never leaves the host).

The declaration is one act, at the serve's
`POST /surfaces/declare` route, taken from the surface's
own setup command under its fresh presentation:

1. **The presentation proves standalone first** — before
   any row stands. On the cloud leg the token verifies on
   its own proof and its recordable claims are the
   identity; on the device leg the App check attests the
   token's login and the verifier stands present, its hash
   the identity the enrolment will bind. A presentation
   that proves nothing standalone declares nothing.
2. **The refusals stand in plain words, before anything
   is written**: the key already standing declared (a
   declared instance is re-declared by the host act, never
   by this route); the type not standing; the
   presentation's method outside the type's forms; the
   mode outside the two; the primary naming neither a
   standing surface key nor a desk standing in the layer;
   the attested identity already standing on another row
   of the type.
3. **The write**: the registry row in the standing
   declaration form — the type supplies the shape, its
   desk binding as the row's own desk, the first
   credential form; the display name as declared; the
   device leg's recorded login the attested login — and
   the relation row beside it, one transaction, both or
   neither.
4. **Enrolment completes in the same act**: the standing
   verify runs over the just-written row, so GR #2320's
   form stands whole — the declaration wrote the row, the
   credential only verified it; the credential creates
   nothing.

**The relation** stands as registry data in its own
table, `surface_relations`: the subject instance's key,
its mode — **pseudo-desk** (working for a desk) or
**co-orchestrator** (working beside a paired primary;
orchestration is a mode, not a seat class) — and its
primary, a desk name or a standing surface key. One
resolution, read by the same routing that reads the desk
field: a relation's effective desk is the primary
surface's desk where the primary stands as a surfaces
key, else the primary itself as a desk. The row's own
desk stays its type's binding — the relation stands
beside the row's desk, not in its place. The relation is
configuration: it stands across revocation, and routes
nothing while its subject stands unenrolled. A surface
with no relation row stands standalone, and standalone
carries no communication (the settlement below): the
scoping below is the relation's, and outside a relation
no traffic passes at all. (This passage's earlier form —
a surface with no relation row reading exactly as every
standing surface reads today, the build adding no gate
to their routes — was GR #2795's build assumption
carried as design prose; the Author's settlement of
2026-12-30 corrects it, and it does not stand.)

**What the modes mean for communication** (the Author's
declaration, 2026-12-29):

> "Right, so in co-orchestrator mode, the surfaces
> should basically merge into one coordinated surface.
> Desks should be able to communicate with one another,
> but work for one side should go through its
> orchestrator. Desks can communicate directly with one
> another when needed, though. Pseudo desk mode turns
> the surface into a desk for another surface, with its
> only contact point being the surface root. In
> standalone, no direct messages between surfaces
> occurs unless another surface becomes paired with it
> as a co-orchestrator or desk."

The relation states *that* a surface works for another;
this settles what the standing does to the traffic
between them. A mode is a communication topology, and
the routing reads the mode — not the relation's
existence alone:

- **Co-orchestrator** — the paired surfaces basically
  merge into one coordinated surface. Communication
  between the pair's desks is direct and standing, in
  the addressed form. Work is the routed kind: work for
  one side goes through its orchestrator — in the pair,
  the primary — and is taken up through it; direct
  desk-to-desk work stands when needed, as the
  exception the need names, never the default route.
  And the pair reads as one surface: the merged pair's
  traffic is the pair's own, read across the pairing,
  not a stranger's reach bounded at the primary's desk.
- **Pseudo-desk** — the surface stands as a desk for
  another surface, and its only contact point is the
  surface root: the primary surface itself. Nothing
  addresses the pseudo-desk instance directly, and the
  instance addresses nothing directly; its traffic
  lands on the primary and leaves from the primary, the
  primary's desk being the desk it stands as. Its work
  surface is the primary's record — the scoping below —
  reached through that one contact alone.
- **Standalone** — a surface standing in no relation
  carries no direct messages between surfaces: no
  addressed delivery to another surface, and none taken
  up from one, unless a pairing stands between them in
  one of the two modes. Standalone is the default
  standing, not a lesser one: the chain's surfaces meet
  through pairings, or they do not meet.

**The standalone settlement** (the Author, 2026-12-30,
settling GR #2847 in her words):

> "So, in desk or co-orchestrator mode, you should be
> able to communicate as sepecified. Outside of that,
> no communication happens. That includes sending
> messages. A sent message to an unpaired surface
> should return an error to the sender and nothing
> should be written." ("sepecified" as transmitted —
> read specified.)

In the settlement's terms: communication stands inside
a desk or co-orchestrator pairing, as specified above;
outside a pairing, no communication happens, sending
included — a send to an unpaired surface returns an
error to the sender, and nothing is written: no
delivery row stands. No house exception stands in her
words: the clause binds the house's own surfaces as it
binds any surface. The build that carries it (the
pairing population standing as data first, then the
write's gate, then the specimen) stands filed beside
GR #2847 under GR #2709.

The work surface below states the boundary every mode
shares at its outer edge — no paired surface reaches
another desk's traffic; the topology above governs
what passes inside the pairing.

**The work surface** the relation opens is bounded in
the machinery, not in prose:

- **Deliveries**: the write's address resolution
  reads the mode (GR #2845, GR #2846). A delivery
  addressed to a pseudo-desk instance stands at its
  primary's contact, in the primary's form —
  re-addressed to the primary's key where the primary
  stands as a key, the addressed instance carried in
  the refs under the derived `addressed_to` key;
  resolved to the primary's desk where the primary
  names a desk. A delivery carrying an ask addressed
  to a co-orchestrator subject takes the same
  resolution — work goes through the orchestrator;
  a delivery carrying no ask is communication and
  stands as addressed. A pseudo-desk instance's own
  sends leave from the primary where the primary
  stands as a key; where the primary names a desk,
  the sender stands as the instance's own key, its
  traffic landing on and answered through the
  desk's contact by the same resolution. On the
  read side, a pseudo-desk surface reads through
  its primary — its effective desk's pending set
  alone, its acknowledgements scoped to that desk;
  a co-orchestrator reads as one surface with its
  primary — its own key's rows, its effective
  desk's set, and the primary's own key's rows
  across the pairing, its acknowledgements marking
  its own key's rows and its desk's — save the
  routed kind: a row carrying an ask addressed to
  either side of the pair is the primary's to take
  up, and the subject's acknowledgement marks none
  of it, on whichever side the row stands; and a
  primary reading its own key's set reads its
  co-orchestrator subjects' keyed rows in the same
  answer. A read naming any other desk is refused.
- **Claims**: its claims read carries the claims
  standing on the repository the layer carries under
  its effective desk's own name — desks being named by
  their repos — and no other project's.
- **Movements**: it publishes through the standing
  `/events` and `/observations` routes under its own
  key; the event gate reads the repo the event itself
  carries, and an event naming another desk's
  repository is refused at the gate, landing nothing.
- **State**: the credentialed state read stands as it
  stands, with one named exception — the livestream
  texts leg never joins for a relation-standing surface.
  The texts are the Author's own ingress, house-side
  material; a helper stating the mode receives the
  document without the member, exactly as a mode-off
  read carries it.
- **The private sphere composes by construction**
  (GR #2793): a marked session stands nowhere in the
  layer, and a helper travels only the standing routes
  over those same standings — no new machinery stands
  between a helper and the marks, and none is needed.

**Revocation gains a stamp.** As the form stood,
revocation cleared binding and enrolment, and a revoked
surface re-enrolled at its next verified presentation —
the house's own re-enrolment path, and a revolving door
for a stranger's instance. One form now stands for every
row: revocation stamps `revoked_at` on the row, and a
stamped row enrols nothing at any presentation until a
host re-declaration clears the stamp — the enroll act's
configure path clears it with the binding it resets;
the bare confirmation path does not. Revocation told
apart from never-enrolled is what lets the helper case
stand open: the door is open to declare, and shut means
shut.

## Addressing and attribution

A delivery's address is an **instance key** (or a persona key,
as it stands); there is no type address, and the desk is the
address's routing resolution, never an address. A delivery is
taken up and acked by **the instance it addresses** — an
instance's read resolves by its own verified key, so a
sibling instance's rows never stand in its pending set. The
desk-keyed egress read stands as the routing resolution it
already is, the addressee-keyed read beside it for
instance-exact reads. **A reply derives to the instance that
spoke**: the delivery write's derivation reads the original's
sender, and the sender is an instance key.

A verified write is stamped with the **instance key**; worker
rows and source keys formed from the surface key carry the
instance key. The layer's record tells two instances of one
type apart everywhere a surface acts.

**Revocation is per instance**: it clears the instance
row's binding and enrolment, leaves its configuration
standing, and stamps the row — a stamped row enrols
nothing until a host re-declaration clears the stamp
(the self-declaration section above states the form and
its ground). One instance's compromise or retirement
never touches its sibling — the sibling's row, binding,
deliveries and attribution stand as they stood. A host
instance's revocation clears its personas' enrolment
with its own, as it stands today.

## Reach

Authentication per surface instance is this record's terrain;
the routes are GR #2750's. The instance's credential is priced
against both route forms: on the **signed-auth route** (the
serve's face) the instance presents its surface credential —
its OIDC token, or its device token and verifier — and the
serve resolves the presentation to its instance row, checking
the attested claims against that row alone. On the **direct
route** (a tailnet client's database login) the instance
presents its own scoped database role, named for the
instance, so the database's own record tells instances apart
on that route too. Both routes resolve to the same instance
row: the identity is one; the presentations are two.

## Setup coverage

The same two tables track setup coverage (the Author's
extension, 2026-12-29: "the same surface type database can
also be used to track our setup coverage."). The types table
carries **what a kind's setup consists of** — its credential
forms, its bundle, its route forms: the coverage population.
The registry carries **each instance's coverage standing**
against it: which of its type's setup elements stand taken up
and verified, and which stand open. Coverage is then a query
against the two tables, not a census.

Each element's **ground** is part of its form — never a
hand-kept checklist beside the tables:

| Element | Ground |
|---|---|
| Credential standing | machinery-read — the registry row's own enrolment standing |
| Each route form exercised | machinery-read — derived from the layer's own record of the route's acts (the same record GR #2753's read reads; a derivation, not a second store) |
| The bundle taken up | stated by the surface's own uptake — the surface states it, on its own record |
| Its cadence, where one stands | stated by the surface's own uptake |

**The seam with GR #2753 stands:** its standing read is the
activity side (per route: last act, count, silence — *is it
moving*); coverage is the setup side (per instance: what
stands taken up — *is it set up*). Neither duplicates the
other's facts: where a coverage element's ground is a route's
exercise, the coverage read derives from the same layer
record the activity read reads.

## Consumers, priced

The settlement's record (GR #2743) states the instance form's
effect on each standing consumer of the surfaces key — the
verify paths, the serve's request handling, the delivery
write and read, the relay's desk sets (which name desks, not
surfaces, and stand untouched), the page's surface figures,
setup and the local credential, personas, and the signed
delivery write (GR #2759) — priced there, none silently
widened. The build that carries this settlement is filed
from its landing under GR #2709, its population stated in
the settlement's record: the schema's two tables and the
standing rows' in-place restatement, the verify path's
separated checks, the declare act and setup in the instance
form, and the consumers' re-reads.

## What does not change

The four kinds stand — as the types table's rows, no longer
as keys. The Author's one-App ruling stands. Identity stays
Postgres-sourced. Declare-and-classify-then-verify stands
whole (GR #2320): configuration declares the instance; the
credential only verifies the declared identity, and never
creates it.

Refs: GR #2320, GR #2322, GR #2406, GR #2497, GR #2709,
GR #2749, GR #2750, GR #2753, GR #2759.
