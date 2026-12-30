# The owner login (GR #2338)

Status: current plan
Read when: signal — the repo owner's own login on the signal page, the gate behind her writes, and the design-note intake

**The owner authenticates as herself.** The surfaces
authenticate to the serve by a declared key and a
credential that verifies it
([signal-surface-auth.md](signal-surface-auth.md));
the owner is not a surface and not a desk. Her acts
enter as the owner's, under her own login, through
the gate this document states.

## The gate

The one signal App carries the login. Its landed
registration stands **Callback URL: the serve's
`/auth/callback`, at the serve's standing front
(https://vincentv-laptop.tail34b98c.ts.net/auth/callback),
Device Flow: on** — the gate stands on both of the
App's enabled forms: the web flow where a browser
redirect can complete, and the device flow where it
cannot. One gate, one attestation, one session form
behind both.

The web flow:

1. The page sends the browser to the serve
   (`GET /auth/authorize`); the serve answers with a
   redirect to GitHub's authorize address, carrying
   the App's client id and a state nonce. The nonce
   stands held by the serve — single-use,
   short-lived — and the browser carries only a
   pending cookie, the same form the device flow's
   grant stands behind.
2. The owner approves at GitHub, and GitHub returns
   the browser to the registered callback
   (`GET /auth/callback`) with a code and the state.
3. The serve refuses a state that does not stand
   held, exchanges the code for the token
   server-side under the App's secret, and verifies
   the token is the owner's, minted by
   `gameright-signal` — the surface registry's own
   attestation, the same check the surface legs
   stand on. An approval by anyone else stands no
   session.

The device flow, for where no browser redirect can
complete:

1. The page asks the serve to begin
   (`POST /auth/device/start`); the serve opens a
   device grant with GitHub and answers where to go
   and the code to enter. The grant's device code
   stays server-side; the browser carries only a
   pending cookie.
2. The owner enters the code at GitHub.
3. The page polls (`POST /auth/device/poll`); the
   serve polls GitHub in step, and on the grant's
   completion verifies the issued token is the
   owner's under the same attestation. An approval
   by anyone else kills the grant and stands no
   session.

Whichever flow brought her in, the serve holds the
session: the token record stands in the serve's
process, renewed from its refresh token as it
expires, and the browser holds only an opaque
session cookie. A serve restart ends every session.

The gated surfaces refuse the unauthenticated:
the intake write and read below. What stays public
stays as it stood — `/state`'s public shape and
`/pr-verdict` are not gated; the gate guards the
owner's writes, not the standing read.

## The intake

A logged-in owner drops a design note from the page
(`POST /intake/notes`). The write's form is a
**layer row homed by a writer consumer** — the
house's derive-from-one-source form. The direct
alternative (a GitHub write under her token) cannot
stand on the landed App: its registration carries
no repository permissions, so a token it mints
cannot write an issue.

- The serve writes one `owner_notes` row in one
  transaction, the domain NOTIFY fired inside it.
  The note's home is derived at the write from the
  note's own marks (`repo:`, `card:` lines in its
  text): a card mark homes the note to that card; no
  card mark homes it to its repo's design inbox; no
  repo mark homes it to GameRight's inbox.
- The homing consumer
  (`domainconsume.ownernotes`, standing on the
  domain channel) lands each standing note at its
  home through the house's `gh`: a comment carrying
  the note whole and its layer address, on the card
  or on the repo's design-inbox issue — which it
  opens with the first note homed there — and
  records the landing's address back on the row.
- The return read (`GET /intake/notes`, under the
  session) shows her notes with their homes and
  homing standings. Its page form stands in the
  page's bottom panel (GR #2817): the note box, its
  marks, the drop act, and the return read stand in
  the Work panel, at its head — the controls the
  session unlocks stand in the panel, not behind
  the door's card; the door keeps the session's
  standing and its sign-in and sign-out acts, the
  sign-out standing alone in the card.

No agent pass stands anywhere in the path: the
derivation is the whole processing, so a note's
processing cost is its write's own record —
machinery only. The ruling leg's answer route takes
this same gate when its request form is built; its
presentation stands in the same panel, beside the
notes, when that form is built — no part of it
stands before then.

Refs: GR #2322, GR #2406, GR #2020.
