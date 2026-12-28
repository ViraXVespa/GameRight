# Surface authentication (GR #2320, GR #2322)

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

The layer's `surfaces` table holds one configuration
row per surface: its key, shape, desk and credential
method. The schema stands these four:

| Key | Shape | Desk | Credential |
|---|---|---|---|
| `muse` | local | Muse | `github-device` |
| `grok-cli` | local | Grok CLI | `github-device` |
| `grok-build` | cloud | Grok Build | `cloud-oidc` |
| `grok-bot` | cloud | Grok Bot | `github-device` |

A further surface is one more row, added by
`gameright signal surface enroll --shape ... --desk ...`.

## The one App

`gameright signal surface app` prints the App's
settings. With `--deployment`, `--client-id` and
`--owner` it configures the App on the deployment's
host, reading the client secret from
`<deployment>/gameright-signal.secret` (or
`--client-secret-file`) and keeping the App's settings
in `<deployment>/gameright-signal-app.json` (mode 0600).
The client secret never enters the layer.

## Setup and enrolment

`gameright signal surface-setup --surface <key>
--serve-url <url> --client-id <id>` writes the
surface's local configuration
(`~/.config/gameright/surfaces/<key>.json`, mode 0600),
signs in through GitHub's device flow, and generates
the surface's **verifier**: a random secret held in
`<key>.verifier` (mode 0600) on the surface's host.
Setup prints only the verifier's SHA-256 hash, and
`gameright signal surface enroll --verifier-hash <hash>`
stores that hash on the surface's row. `revoke` clears
it and leaves the row standing.

`signal publish`, `signal observe`, the wake hook and
the claims journal read sign with that configuration:
`--surface` names one, else `GAMERIGHT_SURFACE_CONFIG`
or `GAMERIGHT_SURFACE`, else the one configuration
standing.

## The request

A request carries `X-GameRight-Surface: <key>`,
`Authorization: Bearer <credential>` and, for
`github-device`, `X-GameRight-Verifier: <verifier>`.

- **`github-device`.** The serve first asks GitHub
  whether the token is a user token minted by
  `gameright-signal` for the owner
  (`POST /applications/{client_id}/token`). It then
  reads the declared surface's row and compares the
  verifier's hash with the enrolled one. GitHub's
  answer is remembered for at most five minutes; the
  row is read on every request.
- **`cloud-oidc`, Grok Build's own.** The platform
  mints a short-lived OIDC identity token on the
  agent's machine for the serve's URL, and nothing is
  stored. The serve verifies the RS256 signature
  against the issuer's published keys, the issuer, the
  audience, the subject, a managed agent runtime, the
  token's lifetime, and that every repository the agent
  runs on is one the row allows. Setup reads the
  subject and repositories from the token it mints, and
  the owner enrols them.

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

Refs: GR #2287, GR #2301.
