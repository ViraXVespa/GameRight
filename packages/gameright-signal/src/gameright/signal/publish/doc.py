TEXT = """The publish endpoint (§13 item 1's second half; §2's intake).

One small HTTP service, standard library only. One composition
stands in this module (GR #2024): the domain serve —
:func:`serve_domain` and :func:`make_domain_handler` over a
:class:`DomainServe` on the deployment's Postgres database,
its schema and corpus stood by the setup act's initialization
(domaininit — never at a serve start, GR #1834). The journal
serve that stood beside it as the prior generation's own
process is retired: GameRight's serve supports domain
deployments only, and the routes that read the journal answer
with the retirement named, as a signpost, not a store.

- ``POST /events`` — the reported-movement path. Authenticated
  by the credential verifying the caller's declared surface;
  the verified surface becomes the event's ``ingress`` (a publisher cannot
  claim another agent's name), the server stamps
  ``observed_at`` from its own clock, and the publication is
  routed to the domain writers by type (see DomainServe):
  the answer names the writes performed and any type that
  stands with no domain home — nothing is silently dropped.
  An event naming a worker but no desk (``sub_contact``) is
  stamped with the authenticated agent's name as its desk:
  presence is automatic (GR #1323), and a publisher's workers
  stand on the board without any desk declaration on the
  publisher's part.
- ``POST /webhooks/github`` — the observed path's front door.
  Authenticated by the delivery's HMAC-SHA256 signature
  against the deployment's webhook secret; the payload
  writes through the domain write side and stands on its
  rows alone — no conversion, no typed tabling, no derived
  wake. The intake also records its own failed firings
  (GR #1173, the triggers census; GR #1728, the receipts
  rule): a delivery the intake refuses — a signature that
  does not verify, a payload that does not parse, a write
  the layer refuses — lands as a trigger fire, latched per
  reason under the one receipts rule, so a refusal is a
  visible state on the board and not a silence. A successful
  firing earns no receipt: the failed ones are the only
  actionable ones, and the successful ones stand in db
  history, not in standing receipts.
- ``GET /state`` — two reads (GR #2301). A reader without
  a surface credential receives the signaling page's
  domain-life shape, the shape its boot gate states:
  ``state.workers`` and ``state.issues`` as arrays,
  ``presentation.generation`` as a number, and the other
  members that life and its prepared render read — pull
  requests, flag stops, the resource queue, triggers,
  figures, conditions, corrections, and work records —
  with the envelope, the served moment, the viewer count,
  the view scope, and the samples series beside them.
  Every other panel of the composition stays behind the
  credential. A reader presenting the credential the write routes
  already check receives the prepared document
  (GR #1769): the read layer's standing
  state, served as it stands — the subjects (items,
  workers, desks, the GPU channel), the triggers' latest
  records, the movement figures — with the presentation
  the page holds whole and discriminates by its shape
  (the GR #1732 page form). The credentialed answer carries
  ``viewers``: the count of distinct viewer identities that
  have read the state inside the trailing viewer window
  (60 seconds, this read included — an identity is the
  source address the transport forwards, the first
  ``X-Forwarded-For`` entry when the request arrived
  through a proxy that sets it, else the peer address; the
  field names the count, never the identities). It carries
  ``view_scope``: the deployment's opt-in view scoping
  (GR #1323) — the desk names a viewer may narrow its view
  to, or null for the standing default, the whole house.
  On the credentialed read the record is served whole
  either way; the scope is the viewer's to honor, and it
  never gates what stands present. And it carries the
  sibling ``series`` (GR #1818): the monitors' serving,
  read from the layer's derived samples table beside the
  composed document, never inside it. Each read lands
  its own sample in the samples table. CORS on this
  route names the page's origin. Both reads are
  conditional and compressed (GR #2420, slices 1–2):
  the answer carries the standing generation as its
  weak ``ETag``, and a request whose ``If-None-Match``
  matches it is answered 304 from the generation row
  alone — no composition runs and no sample lands —
  while a reader offering gzip receives the serve's
  JSON answers gzipped. The public read is composed
  at refresh (slice 3): the refresher's composer
  walks the marks over the standing document,
  projects the page's shape, and stores it in the
  read layer's maintained projection, so the public
  leg is one row read and a send — the served
  moment, the viewers and the series join at the
  send, as they always stood outside the
  composition — and a change in the deployment's
  marks forces the refresh that recomposes it. The
  credentialed read stands as it stands: the
  prepared document whole, its marks walked at the
  serve.
- ``GET /wake`` — the page's push channel (GR #2687):
  a server-sent-events feed the serve holds open,
  carrying wakes and nothing else. The serve's one
  ear already stands on the layer's presentation
  channel (the refresher's); a refresh that completes
  whole publishes its generation to the serve's wake
  hub after its public composition is stored, and
  each subscriber is handed a wake frame naming that
  generation — the page answers with its standing
  conditional re-read of ``/state``. The channel
  carries no record (a generation number is the whole
  payload), so it stands public like the state read's
  public leg, on the page's origin; a heartbeat
  comment frame stands on it on a slow cadence so the
  proxies in the path do not idle it out. No second
  ear stands: a wake struck on the raw notice would
  race the refresh it announces. Where the channel
  cannot stand or does not stand, the page's standing
  conditional poll is its named fallback — the wake
  is the form, the poll the fallback, and the
  fallback's condition is the channel's failure.
- ``GET /pr-verdict?repo=OWNER/REPO&pr=N`` — one PR's
  verdict composed from the read layer at the serve
  (GR #1698, GR #1769): the pull request row's checks, in
  the standing output form ``gameright status pr-verify``
  prints, so a seat asks the serve and spends no GitHub
  API. Public like the state read; a repo standing under
  the deployment's privacy marks is refused whole, the
  verdict's lines being the repo's content in derived
  form. The journal form's ``issue=`` walk does not stand
  in this composition and is refused in plain words
  (GR #1837): the verdict composes whole from the PR's
  own row.
- ``GET /claims`` — the claims read on the settled tables
  (GR #1769): the read layer's issue standing, composed at
  the serve — the GR #1729 derivation on its new home:
  who holds what, answered in a single response, with its
  span (how many claims stand) so the composition carries
  its count. Credential-gated like the deliveries read. A repo
  standing under the deployment's privacy marks
  contributes no claim rows.
- ``GET /deliveries?desk=`` and ``POST /deliveries/ack`` —
  delivery as rows (GR #1769): the read names a desk's
  undelivered rows in the domain deliveries table,
  addressed to the chat the desk registry carries; the ack
  marks the named rows delivered. Both are credential-gated.
  A desk's wake hook is the generic script that asks the
  read and posts the ack — the row is the inbox of
  record, and its delivered mark is the acknowledgement.
- ``GET /feed`` and ``GET /tail`` — the retired journal
  layer's reads (GR #1769): both answer 410 with the
  retirement named — this deployment stands on the domain
  layer, whose reads are /state and /pr-verdict. A
  signpost, not a store: no journal stands in this process
  to read. (The tail is credential-gated before it is refused,
  like the read it replaces.)
- ``GET /health`` — the domain layer's standing alone
  (GR #1813): its tables' presence and its presentation's
  generation, in a bounded probe whose cost is bounded by
  construction; a layer that cannot answer it is refused
  named, with a 503, in GR #1346's form. This serve holds
  no journal, so its health states the live layer and
  nothing else.
- ``GET /`` and ``GET /page`` — the deployment's own page
  (GR #1556, page.py), rendered from this serve's own
  /state by the page itself — the one HTML answer this
  serve gives.
"""
