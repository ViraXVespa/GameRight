TEXT = """  the house deployment's Funnel does — else the peer address,
  which behind a same-host proxy is the proxy's own loopback).
  Everyone behind one forwarded address collapses into one
  identity; the field names the count, never the identities.
- ``GET /state`` — **the state-shaped read** (GR #1260): the
  host computes the standing state (statefold/ — the page's
  own fold, run host-side) and serves it as one compact record:
  the subjects (items, workers, desks, the GPU channel), the
  triggers' latest records, the movement figures' counts, and
  the monitors' default series (the last 10 minutes, computed
  points). Public, same CORS origin as the feed. Three further
  forms stand beside the full record: ``?from_seq=N`` serves
  the patch since the reader's cursor — the subjects whose
  standing record changed, the removals, the fresh aggregates,
  and the transient movements themselves — and with ``&wait=S``
  (capped at 30) that answer waits on the same append signal
  the feed's delta gather waits on; a cursor the host cannot
  honor (ahead of the head, or older than the window's first
  standing sequence) is answered with a fresh full record
  under ``reset`` rather than a wrong patch. ``?series=long``
  serves the monitors' expansion: the standing 24-hour window
  as 97 computed points at 15-minute spacing, points and
  counts only, no event payload. ``?at=T`` (epoch seconds)
  serves the counts as they stood at one moment — the scrub's
  exact read. Every state answer carries ``view_scope``: the
  deployment's opt-in view scoping (GR #1323) — the desk
  names a viewer may narrow its view to, or null for the
  standing default, the whole house. The record is served
  whole either way; the scope is the viewer's to honor, and
  it never gates what stands present. The Users series reads the endpoint's own read
  samples: every /feed and /state read notes its viewer count
  with its moment, and a series point carries the last sample
  at or before it (the long answer names the first retained
  sample's moment as ``users_from``, so a span the samples do
  not reach reads as what it is).
- ``GET /health`` — the journal's count and the chain's
  standing, in the health form GR #1346 settled: the count is a
  live bounded probe of the store (a store that cannot answer
  it gets a 503, not a slow yes), and the chain's standing is
  the incremental frontier's — ``chain_ok`` with
  ``chain_verified_through`` and ``chain_verified_at`` stating
  how far the audit has re-verified and when, in numbers. The
  answer's cost is bounded by construction, so it lands inside
  the consumers' probe deadlines at any journal size; the
  whole-journal walk remains ``verify``'s, one explicit call
  away, never on this path. The answer also carries the
  store's own standing (``store`` and ``store_detail``, GR
  #1535): a store in connection recovery answers with that
  state named — recovering, with its bound — rather than a
  bare refusal, and a store whose connection is declared lost
  raises here like any store that cannot answer, while the
  serve itself ends on the same word (see ``serve``). Once an
  evaluation stands recorded in the typed store, the answer
  also carries the standing evaluations (``evaluations``), so
  a dead or refused evaluation stands in the health answer,
  not in a silence (GR #1565, carrying GR #1562's need).
- ``GET /deliveries?desk=`` and ``POST /deliveries/ack`` —
  **delivery as rows** (GR #1565): the read names a desk's
  undelivered rows in the typed store's deliveries table,
  addressed to the chat the desk registry carries; the ack
  marks the named rows delivered. Both are token-authed like
  the journal reads. A desk's wake hook is the generic script
  that asks the read and posts the ack — the row is the
  inbox of record, and its delivered mark is the
  acknowledgement.

Every read form above passes through the privacy censorship
(GR #1471, privacy/) before it is sent, when the deployment
carries derived privacy marks: a repo GitHub reads as private
stands present in the answers as a censored entry — its kinds,
moments and counts stand, and none of its content strings
(titles, bodies, comment text, branch names, its own name)
leave this process, through the state, the feed, the tail or
any derivation of them. The stored journal is untouched, so
the censorship is a serve act alone: a repo made public serves
whole again, and a repo made private is censored from the
first serve after the marks refresh. A deployment with no
marks file serves as it always has.

The endpoint is transport-agnostic: the house deployment reaches it
through a Tailscale Funnel (the route the plan names sufficient);
a hosted deployment fronts the same service its own way. Nothing
here knows which.

**The domain serve (GR #1769, GR #1813).** Two compositions
stand in this module, and each process stands one of them.
The journal serve above is the old system's own process: a
deployment that has not cut over runs it whole, exactly as
described. A deployment that declares the settled domain
layer (``domain_init`` in its declaration, the initialization
run by the setup act through domaininit — never at a serve
start, GR #1834) runs the domain serve instead —
:func:`serve_domain` and :func:`make_domain_handler`, a
separate composition carrying no journal form at all: no
journal is opened in its process, no projection is stood, no
event is appended, and no route in it can stand the old
system up. :class:`DomainServe` carries its standing: the
webhook intake writes through the domain write side; the
token publications route to the domain writers by type,
their answer naming the writes and any unmapped type;
``/state`` answers the read layer's prepared document;
``/pr-verdict`` composes from the read layer; ``/claims``
and the deliveries routes compose from the domain tables;
the journal-bound reads (``/feed``, ``/tail``) answer with
the retirement named, as a signpost, not a store. Its
``/health`` answers the domain layer's standing alone. The
composition a deployment runs is its declaration, chosen at
the command surface; the domain process contains no road
back to the journal form.
"""
