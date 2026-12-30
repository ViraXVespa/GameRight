# Surface authentication (GR #2320, GR #2322, GR #2406)

Status: current plan
Read when: signal — how a surface declares its identity and how the domain serve verifies it

**Configuration declares; the credential verifies.**
A surface declares its key, and its credential only
verifies that declared identity. The credential never
creates the identity.

The Author's ruling (2026-12-27 21:57 CST): "Adopt the
single-App form — identity Postgres-sourced." One
GitHub App, `gameright-signal`, serves the whole
system. GitHub attests the owner; every surface-identity
fact is read from Postgres.

## The surface rows

The layer's surface registry holds one configuration
row per **instance**: its key, its type (read through
the `surface_types` table's foreign key — kind is a
type, never the row's key), its display name, desk
and credential method. **An instance is keyed on what
its presentation attests** — the OIDC subject on the
`cloud-oidc` leg, the attested GitHub login on the
`github-device` leg, bound by its verifier hash — so
two instances of one type stand as two rows, told
apart by the key for the machinery and by the display
name for the Author's eye. The grain, the two tables,
and the coverage the same tables track stand settled
in `design/signal-surface-instances.md` (GR #2743).
The four standing instances:

| Key | Type | Desk | Credential |
|---|---|---|---|
| `muse` | muse | Muse | `github-device` |
| `grok-cli` | grok-cli | Grok CLI | `github-device` |
| `grok-build` | grok-build | Grok Build | `cloud-oidc` |
| `grok-bot` | grok-bot | Grok Bot | `github-device` |

A further instance is one more row, declared by
`gameright signal surface enroll --shape ... --desk ...`
with its type and the display name the Author gives
it. Declaring the row is configuration; its enrolment
completes at its first verified presentation, like the
four above.

**A persona is one more row of a different shape**
(GR #2271, slice 2): declared by the same enroll act
with `--shape persona --host <surface key> --desk ...`,
its row naming the host surface it stands on. A persona
holds no verifier and no claims — it presents nothing —
and its enrolment completes at its **host surface's**
verified presentation: a successful verification of the
host stamps the host's declared persona rows enrolled,
on either credential leg, at first presentation and
standing alike, and the host's revocation clears their
enrolment with its own binding. The five personas the
corpus names stand seeded on Grok Bot. A persona's key
is an address and, under the delivery write's standing
check, a sender: what speaks or is spoken to in a
persona's name rides its host's presentation, never a
credential of its own.

## The one App

`gameright signal surface app` prints the App's
settings. With `--deployment`, `--client-id` and
`--owner` it configures the App on the deployment's
host, reading the client secret from
`<deployment>/gameright-signal.secret` (or
`--client-secret-file`) and keeping the App's settings
in `<deployment>/gameright-signal-app.json` (mode 0600).
The client secret never enters the layer.

**The serve provisions the secret to the surfaces**
(GR #2464; the Author's ruling, 2026-12-29: the
secret's supply is an automatic part of any surface
install — no step of hers, no manual supply leg). The
secret never ships in the package and never travels a
chat, a record, or her hand. The serve — whose
deployment already holds the serve-side copy above —
answers `POST /surfaces/credential-bundle` to a
verified `github-device` presentation with the App's
credential bundle, its client ID and client secret,
over the signed channel the presentation just proved.
The bundle answers the presenting instance alone: the
route takes no key, so a bundle for another instance
is not a request it can be given; an unverified
presentation receives nothing, a revoked row's
presentation verifies nothing and so provisions
nothing, and a verified `cloud-oidc` instance is
refused in plain words — it holds no store and no
refresh for a secret to sustain. Where the bundle
stands in the surface's own store and what the
refresh does with it stand under Setup and enrolment.

## Setup and enrolment

`gameright signal surface-setup --surface <key>
--serve-url <url> --client-id <id>` writes the
surface's local configuration
(`~/.config/gameright/surfaces/<key>.json`, mode 0600),
signs in through GitHub's device flow, and generates
the surface's **verifier**: a random secret held in
`<key>.verifier` (mode 0600) on the surface's host.
Setup prints only the verifier's SHA-256 hash. Nothing
in setup waits on a second act: setup is complete when
it prints, and enrolment completes at the surface's
first verified presentation.

Setup's closing act draws the **credential bundle**
(GR #2464): under its fresh sign-in — and, in the
helper flow, after its self-declaration, which stands
the row the receipt's presentation verifies against —
setup presents to the serve's bundle route and writes
the App's client secret into its configuration as the
`client_secret` field, through the store's standing
atomic write. The receipt is part of the install, not
a step after it: no person supplies anything, and a
serve that refuses the bundle fails the setup loudly,
because a store left unprovisioned is a sign-in that
dies at its first refresh. A configuration already
carrying the secret is not re-provisioned — the
receipt fetches nothing and writes nothing — and a
re-declaration of the configuration carries the secret
while the App stands unchanged, dropping it with the
credential record where the client ID changes. The
refresh grant sends the secret when it stands in the
configuration and its old form when it does not;
GitHub's endpoint refuses this App's refresh without
it, which is the refusal that killed every enrolment
at its first refresh before the bundle stood (the
diagnosis stands on GR #2464's face). The device flow
itself is secretless by design and is untouched.

**Enrolment completes at first verified presentation**
(the Author's ruling, 2026-12-28 01:03 CST: "Rule it —
enroll at first verified presentation."). An instance
whose row carries no enrolled binding yet enrols itself
the first time it presents: on the device leg the
request carries its verifier's hash, and the serve
stores that hash on the row only when the request's
own signature verifies under that very hash — proof of
possession, a self-consistent registration that needs
no prior trust. From that request on, the row's hash
is the enrolled one and every later request is checked
against it. The `cloud-oidc` leg enrols in the same
form at first verified presentation: the serve records
the subject, audience and repositories from the first
token that verifies, and checks every later token
against them. Enrolment is per instance (GR #2743):
two instances of one type declaring different keys
enrol without racing, a race on one key is checked
against the winner's recorded claims, and an attested
identity already standing on another row of the same
type is refused at enrolment on a fresh row.
A hash merely posted somewhere — a card, a message —
enrols nothing: the card channel authenticates the
house, not the surface, and the proof rides the
surface's own first signed presentation.

`gameright signal surface enroll` no longer gates
anything. It stands re-formed as
**revocation-and-confirmation**: `revoke` clears a
row's enrolled hash or claims and leaves the row
standing, and the enroll form records an operator's
confirmation — this surface, on this deployment, at
this time — after the fact, for the record. The trust
act is unchanged: the serve accepts the binding only
on the verified presentation itself, never on an
operator's say-so.

`signal publish`, `signal observe`, the wake hook and
the domain claims read sign with that configuration:
`--surface` names one, else `GAMERIGHT_SURFACE_CONFIG`
or `GAMERIGHT_SURFACE`, else the one configuration
standing.

## The request

A request carries `X-GameRight-Surface: <key>`,
`Authorization: Bearer <credential>` and, for
`github-device`, `X-GameRight-Verifier: <verifier>`.

- **`github-device`.** The serve first asks GitHub
  whether the token is a user token minted by
  `gameright-signal` — the App check — and reads the
  identity it attests from the answer: the token's
  GitHub login must equal **the declared instance
  row's recorded login** — the identity check, standing
  apart from the App check since GR #2743, where the
  standing form fused the two into the one App owner's
  login. It then compares the verifier's hash with the
  enrolled one. GitHub's answer is remembered for at
  most five minutes; the row is read on every request.
- **`cloud-oidc`, Grok Build's own.** The platform
  mints a short-lived OIDC identity token on the
  agent's machine for the serve's URL, and nothing is
  stored. The serve verifies the RS256 signature
  against the issuer's published keys, the issuer, the
  audience, the subject, a managed agent runtime, the
  token's lifetime, and that every repository the agent
  runs on is one the row allows. Setup reads the
  subject and repositories from the token it mints; the
  serve records them at the token's first verified
  presentation (Setup and enrolment, above).

A refused request gets 401 on `/events`,
`/observations`, `/deliveries`, `/deliveries/ack`,
`/claims` and `/tail`; `/state` then answers its public
shape. A verified write is stamped with the surface's
key as its ingress, and a write naming no desk stands
under the row's desk.

## What stands apart

Grok Bot's HMAC webhook secret signs the house's
outbound POSTs in Grok Bot's own verification format,
and `/webhooks/github` keeps its webhook secret.
Neither is surface authentication.

The shared publish token is retired: no command issues
it, no caller presents it, and the serve refuses it.

Refs: GR #2287, GR #2301, GR #2406.
