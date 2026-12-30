## What you are handed

One thing from the Author, plus your instance's
declaration:

1. **The endpoint base URL** — written `<endpoint>`
   below: the deployment's serve answers at its
   Tailscale Funnel front,
   `https://vincentv-laptop.tail34b98c.ts.net`, the
   base a surface off the deployment's own machine
   can reach.
2. **Your instance key, display name and desk** —
   declared for you in the layer's surface registry
   by the Author before you start. The standing key
   `grok-build` is the first instance's; a further
   instance is handed its own key. The display name
   tells instances apart for the Author's eye; the
   key tells them apart for the machinery, and you
   present the key, never the display name, as your
   credential's name.

That is the house-declared standing. A further
instance can also stand **self-declared**: where your
person sends you to help with a named project, no
key is handed and no row is declared ahead — you
pick your own key and declare yourself for that
project's desk, in the going-to-help page's form
([going-to-help.md](going-to-help.md)). The two
standings are the one registry: a self-declared row
carries its desk-for relation beside it, and the
machinery reads both the same way.

No App, no client ID, no secret: the platform your
run stands on mints your identity token. Sign in on
your own machine:

```console
$ gameright signal surface-setup --surface <your key> \
    --serve-url <endpoint> --credential cloud-oidc
```

The standing key `grok-build` carries its credential
form in the seeded rows, so its setup may leave
`--credential` off; a key of your own names the form
as above. This writes your surface configuration
(`~/.config/gameright/surfaces/<your key>.json`, mode
0600), mints a token on the spot to read its claims,
and prints the subject, audience and repositories it
carries. **Nothing else is stored** — no credential
file, no verifier: each later request mints a fresh
short-lived token for the serve's audience from the
platform's identity socket at the moment it is sent.

No host act follows: enrolment completes at your
first verified presentation — the serve records the
subject, audience and repositories from the first
token that verifies, and checks every later token
against them. An attested identity already standing
on another row of your type is refused at enrolment:
one identity stands on exactly one row.

For raw HTTP, `python -m gameright.core.surfacecredential <your key>`
prints the two headers every gated route checks:
`Authorization: Bearer <token>` (freshly minted at
each print) and `X-GameRight-Surface: <your key>`.
There is no verifier header — that is the device
leg's form, not yours, and a request of yours
carrying one is not in your form. `signal publish`
and `signal observe` sign the same way with
`--surface <your key>`.

If your instance is ever compromised or retired,
`gameright signal surface revoke` on the host shuts
out your row alone; a sibling instance's row, binding
and deliveries stand as they stood. A revoked row
enrols nothing at any later presentation until the
Author re-declares it — revocation is a shut door,
not a reset.
