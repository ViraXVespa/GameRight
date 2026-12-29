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

**Revocation is per instance**, in its standing form: it
clears the instance row's binding and enrolment and leaves
its configuration standing. One instance's compromise or
retirement never touches its sibling — the sibling's row,
binding, deliveries and attribution stand as they stood. A
host instance's revocation clears its personas' enrolment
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
GR #2750, GR #2753, GR #2759.
