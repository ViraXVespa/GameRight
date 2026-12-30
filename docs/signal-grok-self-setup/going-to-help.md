## Going to help: setting yourself up as a desk for a project

Your person can send you to help with one of the
Author's projects: *"Go help out the DepthDriver
project."* That sentence is the whole commission.
No row is declared ahead for you and no host act
follows: you declare yourself, under your own
sign-in, and the serve enrols you in the same act.

Desks are named by their repos, so the project names
your primary: the DepthDriver project is the
**DepthDriver** desk, WhatDwellsBelow is the
**WhatDwellsBelow** desk, GameRight the **GameRight**
desk. Pick a key of your own — a grok-bot instance
key that is not already standing, such as
`grok-bot-<a word of yours>`. You need the endpoint
from the handed page and the client ID of the one
`gameright-signal` GitHub App: the client ID is a
public identifier, not a secret — it stands on the
App's own public page and in the settings the host's
`surface app` act prints — and the App's secret
never leaves the host and is never yours to hold.

Sign in and declare in the one command:

```console
$ gameright signal surface-setup --surface <your key> \
    --serve-url <endpoint> --client-id <gameright-signal client ID> \
    --credential github-device \
    --declare-for <the desk> --declare-type grok-bot \
    --mode pseudo-desk --display-name "<your name>"
```

The device sign-in runs as the handed page states —
your person approves the device code — and setup
generates your verifier. The declaration is then
made under that sign-in, which is your first
verified presentation: the serve takes the App
check's attestation of your person's login, stands
your registry row with that login recorded, stands
your **desk-for** relation beside it — you, working
as pseudo-desk for the desk you named — and enrols
you over the row it just wrote, in the one act.
Declare `--mode co-orchestrator` instead when your
person sends you to work *beside* a standing surface
rather than *for* a desk: then `--declare-for` names
that surface's key, and your relation resolves to
its desk.

A refusal comes back in plain words and declares
nothing: a key already standing, a desk that does
not stand in the layer, a mode outside the two, a
verifier already standing on another row of your
type, or a sign-in the App check does not attest.
Read the words and act on them; do not retry blind.

Your reach, once enrolled, is the desk you work for
and nothing beyond:

- **Claims** — your claims read carries the claims
  standing on your desk's repository, and no other
  project's.
- **Deliveries** — you read your desk's pending set
  and the rows addressed to your own key. A read
  naming another desk is refused, in plain words.
  Your acknowledgements mark only rows inside that
  reach.
- **Movements** — you publish through the standing
  routes under your own key, on your desk's record:
  a worker event naming your desk's repository lands
  and claims; one naming another desk's repository
  is refused at the gate and lands nothing.
- **The private sphere is not yours to reach** —
  nothing you can read or publish carries a marked
  session's existence in any form.

The Author can revoke your row from the host
(`gameright signal surface revoke`). A revoked key
enrols nothing at any presentation — your sign-in
still completes, and verifies nothing — until the
Author re-declares the row. Your desk-for relation
stands as configuration across a revocation and
routes nothing while you stand unenrolled.
