TEXT = """The publish endpoint (§13 item 1's second half; §2's intake).

One small HTTP service, standard library only:

- ``POST /events`` — the reported-movement path. Authenticated by
  the caller's per-agent bearer token; the authenticated agent
  becomes the event's ``ingress`` (a publisher cannot claim another
  agent's name), the server stamps ``observed_at`` from its own
  clock, and the event is appended to the journal. An event
  naming a worker but no desk (``sub_contact``) is stamped with
  the authenticated agent's name as its desk: presence is
  automatic (GR #1323), and a publisher's workers stand on the
  board without any desk declaration on the publisher's part.
- ``POST /webhooks/github`` — the observed path's front door.
  Authenticated by the delivery's HMAC-SHA256 signature against the
  deployment's webhook secret; the payload maps through the GitHub
  adapter's webhook mapping and every derived event is appended.
  The intake also journals its own failed firings (GR #1173, the
  triggers census; GR #1728, the receipts rule): a delivery the
  intake refuses — a signature that does not verify, a payload
  that does not parse — leaves a ``trigger.fired`` receipt in
  the journal, so a refusal is a visible state on the board and
  not a silence. A successful firing earns no receipt: a
  delivered delivery's payload events are its firing's evidence,
  and a delivery that maps to no event has completed its action
  all the same — under the receipts rule the journal tracks the
  failed firings, and the successful ones stand in db history,
  not in standing receipts. Refused receipts latch per reason
  for an hour (the journal's own dedupe enforces the same latch
  across restarts, through the receipt's hour-bucketed source
  key): an unverified caller can flood the endpoint, but it
  cannot flood the journal — the flood reads as one standing
  refusal, and the count of suppressed refusals rides the next
  receipt's detail.
- ``GET /tail?from=N`` — the journal, readable by token: the
  router's pull and any deployment tooling's read. The response
  carries ``latest`` (the journal's head seq) so a reader polls
  incrementally from its cursor.
- ``GET /claims`` — **the claims read, composed**
  (GR #1729): the claims ledger's one question to the journal —
  who holds what — answered by the serve in a single response
  from the journal's claim derivation: the standing claims
  the appends effected (claiming/), with their ``span``:
  the seq the derivation stands through, and how many claims
  stand — the composition carries its span and count so a
  short read names itself. Token-gated like the tail. The
  form this replaces (GR #1691) composed a window of the
  log's claim events in one request — itself the cure for a
  client that walked the tail in pages (GR #1680) under the
  Author's ruling ("The whole span should be one request...");
  the derivation retires the window with the ledger it
  served: there is no scan, so no claim stands beyond the
  read's span, and the answer is the standing state, not a
  history a consumer re-folds. A journal that cannot answer
  the derivation refuses named, in the health answer's form
  (a 503), never a partial composition.
- ``GET /pr-verdict?repo=OWNER/REPO&pr=N[&issue=M]`` — one PR's
  verdict composed from the journal at the serve (GR #1698,
  prverdict/): the standing output form ``gameright status
  pr-verify`` prints, derived from the PR's own journal
  movements through the one judge, so a seat asks the serve
  and spends no GitHub API. Public like the feed; a repo
  standing under the deployment's privacy marks is refused
  whole, the verdict's lines being the repo's content in
  derived form.
- ``GET /feed`` — **the demo surface's live read** (the Author's
  requirement on #952, 2026-12-17; the route the §13 settlement
  stated on #969). Public, no credential — a static page
  cannot hold one, and the journal carries only public-record
  movement (the §3.6 envelope carries no tokens and no private
  data). The response is the read contract the demo shell builds
  against: ``{"envelope": "signaling-journal/1", "served_at":
  <this server's clock at serve time>, "events": [<§3.6
  events>]}``, the events of the last 24 hours in occurred_at
  order, read by the journal's tail-window walk so the cost
  tracks the window, not the journal's size. Every served
  event carries its journal ``seq`` and the envelope carries
  ``latest``, the journal's head seq at serve time — the
  sequence is the page's cursor (GR #1223). Three staged
  forms stand beside the whole-window read: ``?limit=K``
  serves the window's newest K events (the first staged
  gather); ``?before_seq=N&limit=K`` serves the K newest
  events below seq N (the backfill stages behind the first
  paint); ``?from_seq=N`` serves only the events after the
  cursor (the delta gather), and with ``&wait=S`` (capped
  at 30) that answer waits for the journal's next append —
  the endpoint's append paths signal the waiters — returning
  the moment movement lands or the wait lapses: the
  notification waking the gather, over the one route a
  static page can hold. Appends made outside this endpoint's
  own process are picked up at the wait's lapse, never lost. The read is served
  from the same store the webhook intake appends to, so
  freshness is the intake's own (seconds, driven by deliveries
  at movement time), never an export cadence. CORS on this route
  names the demo's origin. Each served event is an **item** of
  the board and carries its viewer line where derivation
  states one (``lines.py``): ``line`` with ``line_source``
  (``authored`` | ``extracted``), derived at serve time from the
  stored event — the journal itself is never rewritten to hold
  a derivation. The envelope also carries
  ``viewers``: the count of distinct viewer identities that
  have read the feed inside the trailing viewer window (60
  seconds), this read included — the stated form recorded on
  #951 (2026-12-17). A static page holds no standing
  connections to count, so the number states *pollers of
  the feed inside a minute*: an identity is the source address
  the transport forwards (the first ``X-Forwarded-For`` entry
  when the request arrived through a proxy that sets it —
"""
