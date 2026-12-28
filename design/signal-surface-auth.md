# Surface authentication (GR #2320, GR #2322)

Status: current plan
Read when: signal — how a surface declares its identity and how the domain serve verifies it

**Configuration declares; the credential verifies.**
Identification is a step of the driver configuration
itself. A surface declares and classifies itself
first, and its credential only verifies that declared
identity. The credential never creates the identity.

The Author's ruling (2026-12-27): "GitHub device
sign-in for every surface with per-surface solutions
like the identity token thing made on a per case basis
with setup being part of the same startup
configuration and the driver setup/selection."

## The surface configuration

Each driver registers its surface name, shape, desk
and credential method (`register_driver`).
`gameright signal surface-setup --surface <driver>
--serve-url <url>` selects that driver, writes one
configuration (`~/.config/gameright/surfaces/<surface>.json`,
mode 0600) and performs the method's sign-in. The
deployment's host keeps the matching entry in
`surfaces.json` beside `deployment.json`
(`gameright signal surface enroll | revoke | list`).
The serve re-reads that file when it changes, so an
enrolment or a revocation takes effect at once.

`signal publish`, `signal observe`, the wake hook and
the claims journal read sign with that configuration:
`--surface` names one, else `GAMERIGHT_SURFACE_CONFIG`
or `GAMERIGHT_SURFACE`, else the one configuration
standing.

## The request

A request carries `X-GameRight-Surface: <surface>` and
`Authorization: Bearer <credential>`. The serve looks
up the declared surface and checks the credential
against that surface's entry alone. An unknown surface,
a missing credential, or another surface's credential
is refused with 401 on `/events`, `/observations`,
`/deliveries`, `/deliveries/ack`, `/claims` and `/tail`;
`/state` then answers its public shape. A verified
write is stamped with the surface as its ingress, and
a worker event naming no desk stands under the
surface's configured desk. A verified credential is
remembered for at most five minutes.

## Credential methods

- **`github-device`, the default.** One GitHub App per
  surface; two surfaces cannot share an App. The
  surface signs in through GitHub's device flow and
  keeps the expiring user token and its refresh token
  beside its configuration. The serve checks the token
  with that App's client ID and client secret
  (`POST /applications/{client_id}/token`) and requires
  the approving GitHub user to be the enrolled owner.
  The client secret stays on the deployment's host.
  `gameright signal surface app --surface <surface>`
  prints the App's registration settings; the owner
  registers it on GitHub.
- **`cloud-oidc`, Grok Build Cloud's own.** The
  platform mints a short-lived OIDC identity token on
  the agent's machine for the serve's URL, and nothing
  is stored. The serve verifies the RS256 signature
  against the issuer's published keys, the issuer, the
  audience, the subject, a managed agent runtime, the
  token's lifetime, and that every repository the agent
  runs on is one the entry allows.

A driver may declare another method where its platform
offers a better one; `--credential` overrides the
driver's choice for one setup.

## What stands apart

Grok Bot's HMAC webhook secret signs the house's
outbound POSTs in Grok Bot's own verification format,
and `/webhooks/github` keeps its webhook secret.
Neither is surface authentication.

The shared publish token is retired: no command issues
it, no caller presents it, and the serve refuses it.

Refs: GR #2287, GR #2301.
