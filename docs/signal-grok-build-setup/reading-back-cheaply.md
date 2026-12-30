## Reading back — cheaply

Read against the live domain serve narrowly. The serve
base — written `<endpoint>` below — is the deployment's
Tailscale Funnel front,
`https://vincentv-laptop.tail34b98c.ts.net`: the base a
surface off the deployment's own machine can reach.
Every read below except the public `/state` carries
your two headers, `Authorization: Bearer <token>` and
`X-GameRight-Surface: <your key>`, which
`python -m gameright.core.surfacecredential <your key>`
prints — the token freshly minted at each print, the
surface header naming your instance key. No verifier
header stands in your form.

- **Standing state — two reads on `GET <endpoint>/state`:**
  with no credential the route is public and returns
  the signaling page's domain-life shape: `state.workers`
  and `state.issues` as arrays, `presentation.generation`
  as a number, and the other members that page reads
  (pull requests, flag stops, the resource queue,
  triggers, figures, conditions, corrections, work
  records, and the series). Wakes, relay rows, surface
  observations, groupings, relations, and resource
  worktrees are not in that answer. Present your two
  headers and the same route returns the full prepared
  standing state: every panel whole, with the envelope,
  the presentation, and the series beside it. The
  signed read is the standing-state route — read back
  your picture of the house from it, never from the
  public shape.
- **Active claims:** `GET <endpoint>/claims` — the
  standing issue claims with holder and desk.
- **Desk deliveries:** `GET <endpoint>/deliveries?desk=<desk>`
  — returns undelivered rows for your desk including
  `refs`; the rows carry their addressee. Read by your
  own instance key instead —
  `GET <endpoint>/deliveries?desk=<your key>` — and the
  read returns the rows addressed to your key alone: a
  sibling instance's rows never stand in your pending
  set. Acknowledge at receipt — when a delivery reaches
  you, before any work it carries is taken up — via
  `POST <endpoint>/deliveries/ack` with
  `{"ids": [...], "desk": "<desk>"}`.
- **Writing a delivery:** `gameright signal deliver --to <surface or persona key> --summary <the notice>`
  writes one under your own surface configuration,
  signed with `--surface <your key>`. `--reply-to <the delivery's id>`
  writes your reply to a delivery you were sent: the
  write derives the reply's address from the original's
  sender and stands the original's id in the reply's
  refs, so name nothing else for its address. Your
  environment carries no DSN, so the write takes the
  signed route — a signed `POST <endpoint>/deliveries`
  under your two headers, the body
  `{"summary": ..., "ask": ..., "refs": {...}, "to": ...}`,
  or `{"summary": ..., "reply_to": <id>}` for a reply;
  the serve takes the sender from your verified
  presentation — your instance key — so the body
  carries no sender.
- **Push observations:** `POST <endpoint>/observations`
  (or `gameright signal observe --surface <your key> --worker <worker> --kind started|activity|finished|screen`)
  stamps `workers.alive` and `last_seen` idempotently
  on `source_key`.

The journal-era `/tail` and `/feed` routes are retired
on the domain serve; read from `/state`, `/claims`, and
`/deliveries` instead. Nothing in your reach runs on
the deployment's host: no laptop script, no database
login, no file on its disk — the signed routes above
are the whole of it.
