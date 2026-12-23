"""The publish endpoint (§13 item 1's second half; §2's intake).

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
  the appends effected (claiming.py), with their ``span``:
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
  prverdict.py): the standing output form ``gameright status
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
  the house deployment's Funnel does — else the peer address,
  which behind a same-host proxy is the proxy's own loopback).
  Everyone behind one forwarded address collapses into one
  identity; the field names the count, never the identities.
- ``GET /state`` — **the state-shaped read** (GR #1260): the
  host computes the standing state (statefold.py — the page's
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
(GR #1471, privacy.py) before it is sent, when the deployment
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

from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import privacy, prverdict, statefold
from . import workerset
from .envelope import Event, make_event
from .githubadapter import AdapterConfig
from .page import PAGE_HTML
from .convert import convert, table_webhook_payload
from .tokens import TokenStore

# The one served shape (statefold.served_event): the envelope's
# fields with the line derivation's fields standing in place of
# the stored authored field, and the journal sequence riding as
# ``seq`` where the serving read knows it.
_served_event = statefold.served_event

def _claims_answer(journal) -> tuple[list, dict]:
    """The composed claims read (GR #1729): the journal's
    standing claims, answered from the claim derivation
    in one response — the derivation at the source,
    shipped whole. The claims are the projection's rows
    (the append that triggers the work effects them;
    claiming.py), not a window of the log folded at read
    time: there is no scan and no window, so no claim
    stands beyond the read's span. The span states the
    seq the derivation stands through — the journal's
    head as read — and how many claims stand, so an
    answer can be checked against its own numbers. A
    store that raises on the read propagates: the route
    answers the refusal named, never a partial
    composition."""
    claims = journal.standing_claims()
    span = {
        "derived_through": journal.count(),
        "standing_claims": len(claims),
    }
    return claims, span


FEED_ENVELOPE = "signaling-journal/1"
FEED_WINDOW_SECONDS = 24 * 60 * 60
#: The origin the house's page is served from — the CORS
#: origin both compositions answer their page reads with
#: (GR #1837: a plain URL under a plain name, shared by
#: both handlers; it carried a feed-era name while only
#: the feed's handler spent it).
PAGE_ORIGIN = "https://viraxvespa.github.io"
VIEWER_WINDOW_SECONDS = 60.0

#: The trigger-firing event type (GR #1173): a trigger in the
#: signaling chain reports its own failed firing under this
#: type — its identity in ``refs["trigger"]``, its outcome in
#: ``refs["outcome"]`` (refused | failed, the tracked
#: population under the receipts rule, GR #1728: a successful
#: firing — delivered, quiet, latched — writes no receipt; its
#: trace is db history), a short plain statement in
#: ``refs["detail"]`` where one adds anything, and a
#: plain-language summary naming the act. The census of
#: triggers and this form stand in docs/signal.md; the board's
#: triggers view folds these events beside each trigger's
#: payload events.
TRIGGER_FIRED = "trigger.fired"

#: The firing outcomes the journal tracks (GR #1728): the
#: failed ones. A firing that ran and errored (failed) or
#: could not run / was refused (refused) is actionable, and
#: its record stands; a firing that completed its action
#: (delivered, quiet, latched) stands untracked.
TRACKED_FIRING_OUTCOMES = ("refused", "failed")

#: How long a webhook receipt latches per key (GR #1173):
#: inside the hour, further receipts under the same key are
#: counted, not recorded; the count rides the next receipt's
#: detail. Refusals latch per reason.
WEBHOOK_RECEIPT_LATCH_SECONDS = 3600.0


class ReceiptLatch:
    """Per-key latching for the webhook intake's receipts.

    A key earns one recorded receipt per latch window;
    receipts inside the window increment a counter the next
    receipt carries. The latch lives in process memory —
    a restart re-earns one receipt per key, which the
    receipt's hour-bucketed source key makes a duplicate the
    store itself refuses, so the latch holds across restarts
    in effect.
    """

    def __init__(self, window: float = WEBHOOK_RECEIPT_LATCH_SECONDS):
        self._window = float(window)
        self._seen: dict[str, list] = {}
        self._lock = threading.Lock()

    def earn(self, key: str, now: float) -> int | None:
        """Register a receipt under ``key`` at ``now``. Returns
        the count suppressed since the last earned receipt when
        this one earns a receipt, or None when it stands inside
        the standing receipt's window."""
        with self._lock:
            entry = self._seen.get(key)
            if entry is not None and now - entry[0] < self._window:
                entry[1] += 1
                return None
            suppressed = entry[1] if entry is not None else 0
            self._seen[key] = [now, 0]
            return suppressed


#: The orphan-finish flag's event type (GR #1419): a
#: ``worker.finished`` that lands with no standing start
#: under its key — mis-keyed away from its own start, a
#: duplicate of a finish already recorded, or an orphan
#: with no start anywhere — is flagged in the journal in
#: the act, by the intake that accepted it. The finish
#: itself stands as published (a refusal would strand the
#: publisher's outbox on an event the journal has already
#: judged); the flag is what makes the orphan visible
#: instead of silent. Its refs carry the worker, the
#: finish's item key, the failure's form, and the finish's
#: own journal sequence; its source key is the finish's
#: event id, so the flag dedupes with its finish.
ORPHAN_FINISH = "worker.orphan_finish"


def orphan_finish_event(finish: Event, *, form: str, finish_seq: int,
                        desk: str, now: float) -> Event:
    """One ``worker.orphan_finish`` flag for a finish that
    landed with no standing start (GR #1419)."""
    key = (finish.refs or {}).get("issue_ref") or ""
    return make_event(
        ORPHAN_FINISH,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"worker-orphan-finish:{finish.event_id}",
        source_record={"worker": finish.worker, "desk": desk,
                       "issue_ref": key, "form": form,
                       "finish_seq": finish_seq,
                       "finish_source_key": finish.source_key},
        ingress="endpoint",
        sub_contact=desk,
        worker=finish.worker,
        refs={"issue_ref": key, "form": form,
              "finish_seq": finish_seq},
        summary=(f"Worker {finish.worker}: a finish landed on "
                 f"{key or 'no item'} with no standing start "
                 f"({form}) — flagged in the act (GR #1419)."),
    )


def alias_finish_event(*, desk: str, emitted: str, canonical: str,
                       item_key: str, started_at: float,
                       now: float) -> Event:
    """One derived ``worker.finished`` closing a standing
    lifecycle that an alias name opened (GR #1539): when an
    ingest binds a desk-emitted name to its worker's runtime
    id, the name's own standing starts under that name do not
    dissolve on their own — this finish lands on each, in the
    act, so the worker stands once."""
    refs: dict = {"alias_of": canonical, "form": "alias-binding"}
    if item_key.startswith("job:"):
        refs["job_id"] = item_key[4:]
    elif item_key:
        refs["issue_ref"] = item_key
    return make_event(
        "worker.finished",
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=(f"worker-alias-finish:{desk}:{emitted}:"
                    f"{item_key}:{int(started_at or 0)}"),
        source_record={"worker": emitted, "alias_of": canonical,
                       "desk": desk, "issue_ref": item_key,
                       "form": "alias-binding"},
        ingress="endpoint",
        sub_contact=desk,
        worker=emitted,
        refs=refs,
        summary=(f"Worker {emitted}: a standing start under this "
                 f"name closes in the act — the name is an alias "
                 f"of {canonical} (GR #1539)."),
    )


def webhook_receipt(*, outcome: str, detail: str, summary: str,
                    source_key: str, repo: str = "",
                    now: float) -> Event:
    """One ``trigger.fired`` receipt for the webhook intake
    (GR #1173): the intake reporting its own failed firing, in
    the census's stated form — the receipts rule's tracked
    population (GR #1728). The intake's callers pass only the
    failure outcomes; a successful firing earns no receipt."""
    return make_event(
        TRIGGER_FIRED,
        occurred_at=now,
        observed_at=now,
        provenance="reported",
        source_key=source_key,
        source_record={"trigger": "webhook", "outcome": outcome,
                       "detail": detail, "repo": repo},
        ingress="github-webhook",
        repo=repo,
        refs={"trigger": "webhook", "outcome": outcome,
              "detail": detail},
        summary=summary,
    )


class ViewerWindow:
    """Who is watching the feed, stated as pollers inside a
    window (the #951 stated form in the module docstring).

    Each feed read notes its viewer identity with the read's
    moment; the count is the distinct identities whose last
    read stands inside the trailing window. The set lives in
    process memory beside the handler — a deployment restart
    restarts the count, which the window's own span (a minute)
    makes a small lie for at most a minute. Only the count is
    ever served; identities are never recorded or returned.
    """

    def __init__(self, window: float = VIEWER_WINDOW_SECONDS):
        self._window = float(window)
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()

    def note(self, identity: str, now: float) -> int:
        """Record a read by ``identity`` at ``now``; return the
        count of distinct identities inside the window, this
        read included."""
        with self._lock:
            self._seen[identity] = now
            lapsed = [key for key, at in self._seen.items()
                      if now - at >= self._window]
            for key in lapsed:
                del self._seen[key]
            return len(self._seen)

    def count(self, now: float) -> int:
        """The count as it stands at ``now``, without a read."""
        with self._lock:
            return sum(1 for at in self._seen.values()
                       if now - at < self._window)


class DomainServe:
    """The serve's standing on the settled domain layer
    (GR #1769 — the cutover build of the GR #1763 series).

    Where a deployment declares the domain layer (its
    ``domain_init`` declaration, initialized by the setup
    act — the operator's populate command at stand-up or
    since; the serve's startup initializes nothing,
    GR #1834), this class carries the domain serve's
    standing (see
    :func:`serve_domain`): the GitHub webhook intake writes
    through ``domainwrite``'s webhook writer (a push
    delivery's design documents enriched by the intake's
    own read before the write, GR #1883), the token
    publications route to the domain writers by type,
    ``/state`` answers ``domainread``'s prepared document,
    ``/pr-verdict`` composes from the read layer, and the
    claims and deliveries reads compose from the domain
    tables. No journal stands in this composition — the
    domain serve's process opens none (GR #1813): the old
    system's remaining home is its own serve, in the
    deployments that have not cut over.

    The routing's dispositions, stated once here: a worker
    lifecycle publication lands through ``worker_event``
    (a ``worker.heartbeat_missed`` publication takes the
    router's standing turn and lands as the worker's
    death); the queue carriage's job movements land
    through ``resource_transition`` on the gpu queue; a
    ``trigger.fired`` publication lands through
    ``trigger_firing`` — the trigfire adoption (GR #1728's
    remainder, completed here). A publication whose type
    has no home in the domain layer is answered with the
    type named under ``unmapped`` and writes nothing: the
    channel-state derivations of the old fold
    (``gpu.tenant_*``, ``gpu.chain_stalled``) are derived
    from the resource rows by the read layer instead, and
    the journal-only data (``worker.screen``,
    ``worker.activity``) stand named as the cut's remainder
    on GR #1769's face rather than landing in a store that
    holds no row for them. Nothing is silently dropped:
    the answer names every type it did not land.

    Writes serialize on one connection under a lock — the
    domain writers are transactional and short, and the
    serve's correctness never rested on write parallelism.
    Reads take their own short-lived connections. The
    presentation refresher stands on its own connection,
    in the read layer's own form.
    """

    def __init__(self, dsn: str):
        import psycopg

        from .domainwrite import DomainWriter

        self._psycopg = psycopg
        self._dsn = dsn
        self._write_lock = threading.Lock()
        self._write_db = psycopg.connect(dsn)
        self._writer = DomainWriter(self._write_db)
        self._refresher_thread: threading.Thread | None = None

    def _connect(self):
        return self._psycopg.connect(self._dsn)

    # -- writes ------------------------------------------------------

    def write_webhook(self, event_name: str, payload: dict,
                      config) -> list[str]:
        """One GitHub delivery, written through the domain
        write side. No journal append, no typed tabling:
        the delivery's whole standing is its domain rows.

        A push delivery is enriched before the write (GR
        #1883): the delivery names the design documents
        it moved and carries no file body, so the serve
        reads exactly those documents through the house's
        standing GitHub access — occasioned by the
        delivery, in its handling, never on a cadence —
        and hands their forms to the writer under the
        payload's ``documents``, to land in the
        delivery's own transaction. A read that cannot
        answer raises here, and the delivery's write is
        refused in the caller's standing form rather
        than half-landed."""
        if event_name == "push":
            payload = self._push_with_documents(payload)
        with self._write_lock:
            return self._writer.github_webhook(
                event_name, payload, config=config)

    #: The push trigger's document read seam (GR #1883):
    #: the shipped fetcher rides the house's standing
    #: ``gh`` access; a test's serve carries its own.
    document_fetcher = None

    def _push_with_documents(self, payload: dict) -> dict:
        from .domaininit import GhCorpusFetcher
        from .domainwrite import design_paths_changed

        landed, _removed = design_paths_changed(payload)
        if not landed:
            return payload
        repo = str((payload.get("repository") or {}).get(
            "full_name") or "")
        fetcher = self.document_fetcher or GhCorpusFetcher()
        documents = {}
        for path in landed:
            form = fetcher.fetch_document(repo, path)
            if form is None:
                # The delivery states the document moved;
                # the platform positively states it absent
                # at the pushed head. The writer lands
                # that as the row's removal, handed in
                # this form.
                documents[path] = {"removed": True}
            else:
                documents[path] = form
        return {**payload, "documents": documents}

    def write_refusal(self, name: str, detail: str) -> list[str]:
        """A refused delivery's receipt, in the receipts
        rule's domain form: the trigger-fire row the
        ``triggers`` standing derives its failures from."""
        with self._write_lock:
            return self._writer.trigger_firing(name, "refused", detail)

    def route_event(self, event: dict) -> tuple[list[str], list[str]]:
        """One token publication, routed to its domain
        writer. Returns ``(writes, unmapped)`` — the writes
        performed, and the types that stand with no domain
        home (named in the class docstring)."""
        etype = str(event.get("type") or "")
        refs = event.get("refs") or {}
        with self._write_lock:
            writer = self._writer
            if etype.startswith("worker."):
                if etype == "worker.heartbeat_missed":
                    return writer.worker_event(
                        {**event, "type": "worker.died"}), []
                if etype in ("worker.started", "worker.finished",
                             "worker.departed", "worker.died",
                             "worker.flag_stopped", "worker.flag_cleared"):
                    return writer.worker_event(event), []
                return [], [etype]
            if etype.startswith("gpu."):
                kind = {
                    "gpu.job_queued": "queued",
                    "gpu.job_started": "started",
                    "gpu.job_finished": "finished",
                    "gpu.job_failed": "failed",
                    "gpu.job_repeating": "queued",
                }.get(etype)
                if kind is None:
                    return [], [etype]
                job = refs.get("job") or {}
                record = {
                    "submitted_by": job.get("feeder_entry") or "",
                    "class": job.get("kind") or "",
                    "issue": job.get("issue") or "",
                    "submitted_at": job.get("created_at") or "",
                    "started_at": event.get("occurred_at") or "",
                    "finished_at": event.get("occurred_at") or "",
                }
                return writer.resource_transition(
                    "gpu", record, kind,
                    reason=str(refs.get("reason") or "")), []
            if etype == "trigger.fired":
                return writer.trigger_firing(
                    str(refs.get("trigger") or ""),
                    str(refs.get("outcome") or ""),
                    str(refs.get("detail") or "")), []
            return [], [etype]

    # -- reads -------------------------------------------------------

    def read_state(self) -> dict:
        """The prepared state document, from the read
        layer alone (domainread.read_state)."""
        from . import domainread

        db = self._connect()
        try:
            return domainread.read_state(db)
        finally:
            db.close()

    def read_series(self, now: float) -> dict:
        """The samples series for one state answer, from
        the read layer alone (domainread.read_series) —
        the sibling read that rides the answer beside
        the composed document, never inside it. A failed
        series read never fails the state read: the
        answer carries the window's empty frame, and the
        surface reads the absence as it stands."""
        from . import domainread

        db = self._connect()
        try:
            return domainread.read_series(db, now)
        except Exception:
            return {"t0": (now - 600.0) * 1000.0,
                    "t1": now * 1000.0, "pts": []}
        finally:
            db.close()

    def pr_verdict(self, owner: str, name: str, number: int) -> dict:
        from . import domainread

        db = self._connect()
        try:
            return domainread.pr_verdict(db, owner, name, number)
        finally:
            db.close()

    def claims(self) -> list[dict]:
        """The standing claims, composed from the read
        layer's issue standing: every claimed issue with
        its holder and its holder's desk — the derivation
        GR #1729 settled, read off the settled tables."""
        db = self._connect()
        try:
            rows = db.execute(
                "SELECT r.owner || '/' || r.name AS repo, i.number,"
                " i.claimed_by_name AS worker, w.desk_name AS desk,"
                " i.claimed_at"
                " FROM standing_issues i"
                " JOIN repositories r ON r.id = i.repository_id"
                " LEFT JOIN standing_workers w ON w.id = i.claimed_by"
                " WHERE i.is_claimed"
                " ORDER BY i.claimed_at").fetchall()
        finally:
            db.close()
        return [
            {"repo": repo, "number": number, "worker": worker,
             "desk": desk,
             "taken_at": claimed_at.timestamp() if claimed_at else None}
            for repo, number, worker, desk, claimed_at in rows
        ]

    def deliveries(self, desk: str | None) -> list[dict]:
        """The outbox rows standing undelivered, for one
        desk or every desk — the wake form's one question,
        on the domain deliveries table."""
        db = self._connect()
        try:
            if desk:
                rows = db.execute(
                    "SELECT id, desk, kind, summary, created_at"
                    " FROM deliveries WHERE desk = %s"
                    " AND delivered_at IS NULL ORDER BY id",
                    (desk,)).fetchall()
            else:
                rows = db.execute(
                    "SELECT id, desk, kind, summary, created_at"
                    " FROM deliveries WHERE delivered_at IS NULL"
                    " ORDER BY id").fetchall()
        finally:
            db.close()
        return [
            {"id": row_id, "desk": desk_name, "kind": kind,
             "summary": summary,
             "created_at": created_at.timestamp() if created_at else None}
            for row_id, desk_name, kind, summary, created_at in rows
        ]

    def ack_deliveries(self, ids: list[int]) -> int:
        """Mark outbox rows delivered — the wake form's
        acknowledgement, on the domain table."""
        if not ids:
            return 0
        db = self._connect()
        try:
            marked = db.execute(
                "UPDATE deliveries SET delivered_at = now()"
                " WHERE id = ANY(%s) AND delivered_at IS NULL",
                (list(ids),)).rowcount
            db.commit()
            return int(marked)
        finally:
            db.close()

    def note_sample(self, at: float, viewers: int, document: dict) -> None:
        """One state read's sample row, in the domain
        samples table's form (the view's series restarts
        at the cut; the old series stands in the archived
        store). A failed sample never fails the read.

        The figures are the standing figures the
        monitors state (GR #1818, the truth pass): the
        workers standing open under a parent, and the
        desks they stand under — the same set the page's
        own counts bind — not the document's whole-table
        extents. (Rows written before that cure carry
        the extents they were written with; the series
        shows the correction as the step it was.)"""
        state = document.get("state") or {}
        workers = state.get("workers") or []
        placed = [row for row in workers
                  if row.get("standing") == "open"
                  and row.get("parent_id") is not None]
        desks = {row.get("desk_name") for row in placed
                 if row.get("desk_name")}
        try:
            db = self._connect()
            try:
                db.execute(
                    "INSERT INTO samples (at, viewers, desks, workers,"
                    " users) VALUES (to_timestamp(%s), %s, %s, %s, %s)",
                    (at, viewers, len(desks), len(placed), viewers))
                db.commit()
            finally:
                db.close()
        except Exception:
            pass

    def health(self) -> dict:
        """The domain layer's standing for the health
        answer: the presentation's generation and the
        domain tables' presence."""
        db = self._connect()
        try:
            row = db.execute(
                "SELECT generation, refreshed_at FROM presentation_refreshes"
                " ORDER BY generation DESC LIMIT 1"
            ).fetchone() if _table_stands(db, "presentation_refreshes") else None
            tables = db.execute(
                "SELECT count(*) FROM information_schema.tables"
                " WHERE table_schema = 'public'"
                " AND table_name IN ('repositories', 'workers', 'issues',"
                " 'pull_requests', 'work_records', 'deliveries')"
            ).fetchone()[0]
        finally:
            db.close()
        return {
            "tables_standing": int(tables),
            "presentation_generation": row[0] if row else None,
            "presentation_refreshed_at": (
                row[1].isoformat() if row and row[1] else None),
        }

    # -- the refresher -------------------------------------------------

    def start_refresher(self, stop: threading.Event) -> None:
        """The presentation refresher, standing in the
        serve's process: it listens for the read layer's
        change notices and refreshes the prepared state —
        the database's own machinery is the trigger, this
        thread is only its hands.

        The loop survives its cycles (GR #1891): a
        cycle's failure — a connection the server
        dropped, a refresh the moment refused — closes
        the connection and re-stands the ear on the
        next cycle, the stand's own refresh closing the
        window the failure opened. Nothing in the
        cycle's body ends the thread but the stop: the
        frozen census this cured stood on the thread
        dying silently at its first error while the
        serve answered on with the frozen document."""
        from .domainread import PresentationRefresher

        def run() -> None:
            conn = None
            refresher = None
            try:
                while not stop.is_set():
                    try:
                        if refresher is None:
                            conn = self._connect()
                            refresher = PresentationRefresher(conn)
                            refresher.listen()
                            refresher.mark("restand")
                        refresher.poll(timeout=5.0)
                        refresher.refresh_pending()
                    except Exception:
                        if conn is not None:
                            try:
                                conn.close()
                            except Exception:
                                pass
                        conn = None
                        refresher = None
                        stop.wait(1.0)
            finally:
                if conn is not None:
                    conn.close()

        self._refresher_thread = threading.Thread(
            target=run, daemon=True, name="signal-presentation-refresher")
        self._refresher_thread.start()

    def close(self) -> None:
        self._write_db.close()


def _table_stands(db, name: str) -> bool:
    return db.execute(
        "SELECT 1 FROM information_schema.tables"
        " WHERE table_schema = 'public' AND table_name = %s",
        (name,)).fetchone() is not None


def make_handler(journal, tokens: TokenStore, webhook_secret: str, config: AdapterConfig | None = None,
                 view_scope: tuple[str, ...] | None = None,
                 privacy_marks=None, checks_reader=None, holder_reader=None, store=None):
    config = config or AdapterConfig()
    # The opt-in view scope (GR #1323): the desk names a
    # viewer may scope its view to, as the deployment
    # declares them — carried on the state form's answers
    # as ``view_scope`` for the viewer to honor. None (the
    # standing default, and the form when no deployment
    # declares one) is the whole house: every desk, every
    # worker. The scope narrows the view only — the record
    # itself is served whole, never filtered; scoping
    # hides, it never gates presence.
    view_scope = tuple(view_scope) if view_scope else None
    # The privacy censorship (GR #1471): the deployment's
    # derived marks — the repos GitHub reads as private —
    # supplied as a callable returning the current marks
    # (a MarksFile over the deployment's marks file, so a
    # census refresh lands on the next serve). Every read
    # form's answer passes through privacy.py's censorship
    # before it is sent: a marked repo's content strings
    # never leave this process, while its presence, kinds
    # and counts stand. None (no marks file) censors
    # nothing. Unlike the view scope above, this is not the
    # viewer's to honor — it is the server's own act, and
    # it gates exactly what the Author named: content.
    def current_marks() -> privacy.PrivacyMarks:
        if privacy_marks is None:
            return privacy.EMPTY_MARKS
        return privacy_marks()
    viewers = ViewerWindow()
    refusals = ReceiptLatch()
    # The append signal (GR #1223): every append this endpoint
    # makes wakes the delta gather's waiters. The counter is
    # the signal's whole state — a waiter snapshots it, and a
    # change is the announcement. Appends made by other
    # processes never touch it; a waiter whose wait lapses
    # re-reads and finds them, so the signal is an accelerator,
    # never a gate on correctness.
    append_cond = threading.Condition()
    append_count = [0]

    def append_and_signal(event):
        result = journal.append(event)
        with append_cond:
            append_count[0] += 1
            append_cond.notify_all()
        return result

    # The orphan-finish watch (GR #1419): one LifecycleBook
    # per (desk, worker), built from the journal the handler
    # serves and kept current by this endpoint's own appends
    # (the endpoint is the journal's intake — every reported
    # movement lands here). A worker.finished the book reads
    # as landing with no standing start earns its flag in the
    # act (orphan_finish_event above). A watch that cannot be
    # built stands None and no finish is ever flagged on a
    # guess: the book's silence is a refusal to judge, never
    # a judgment. Appends another process makes to the same
    # journal are not seen by the book; a finish whose worker
    # the book has never seen is re-read against the journal
    # before it is judged, so a stale book flags nothing it
    # has not verified.
    watch_lock = threading.Lock()

    def _watch_apply(books: dict, event) -> dict | None:
        n = statefold.norm_type(event.type)
        if n not in ("worker started", "worker finished") or not event.worker:
            return None
        data = event.to_dict()
        ref = statefold.item_ref(data)
        desk = statefold.desk_for(data, ref)
        if not desk:
            return None
        book = books.setdefault((desk, event.worker),
                                statefold.LifecycleBook())
        return book.apply(ref["key"] if ref else "", n,
                          event.occurred_at or 0.0)

    def _build_watch(before_seq: int | None = None) -> dict | None:
        try:
            books: dict = {}
            seq = 1
            while True:
                page = journal.read(from_seq=seq, limit=4096)
                if not page.events:
                    break
                for s, ev in page.events:
                    if before_seq is not None and s >= before_seq:
                        return books
                    _watch_apply(books, ev)
                seq = page.events[-1][0] + 1
                if len(page.events) < 4096:
                    break
            return books
        except Exception:
            return None

    watch = _build_watch()

    # The alias book (GR #1539): desk-emitted worker names
    # bound to the runtime ids they name, learned from the
    # journal's own stored bindings and kept current by this
    # endpoint's appends. A worker is keyed by its runtime
    # id; a name resolves to it at ingest, so one worker can
    # never stand twice in the open set.
    def _build_aliases() -> dict:
        book: dict = {}
        try:
            seq = 1
            while True:
                page = journal.read(from_seq=seq, limit=4096)
                if not page.events:
                    break
                for _s, ev in page.events:
                    named = (ev.refs or {}).get("worker_named")
                    if named and ev.worker:
                        data0 = ev.to_dict()
                        desk0 = statefold.desk_for(
                            data0, statefold.item_ref(data0))
                        if desk0:
                            book[(desk0, str(named))] = ev.worker
                seq = page.events[-1][0] + 1
                if len(page.events) < 4096:
                    break
        except Exception:
            return {}
        return book

    alias_book: dict = _build_aliases()

    def _canonicalize_event(data: dict, agent: str) -> list:
        """Bind a desk-emitted worker name to its runtime id
        at ingest (GR #1539). Returns the correction specs —
        (item key, started-at) for each standing lifecycle the
        name itself holds open in the watch — or [] when the
        event's worker already stands in id form, or no
        binding can be proved from the record. The binding
        rules, in order: a binding the journal already
        carries; the same-item standing join — exactly one
        runtime-id worker at this desk standing on this
        event's item. A name never binds to another name, and
        never on an ambiguous join."""
        worker = data.get("worker")
        if not worker or workerset.is_agent_id(str(worker)):
            return []
        if watch is None:
            return []
        desk = data.get("sub_contact") or agent
        canonical = alias_book.get((desk, str(worker)))
        ref = statefold.item_ref(data)
        if canonical is None and ref:
            candidates = []
            with watch_lock:
                books = list(watch.items())
            for (d, w), book in books:
                if d == desk and workerset.is_agent_id(str(w)) \
                        and len(str(w)) > 8 \
                        and ref["key"] in book.open_keys():
                    candidates.append(w)
            if len(candidates) == 1:
                canonical = candidates[0]
        if canonical is None or canonical == worker:
            return []
        specs = []
        with watch_lock:
            name_book = watch.get((desk, str(worker)))
            if name_book is not None:
                for key in name_book.open_keys():
                    lc = name_book.lifecycles.get(key) or {}
                    specs.append((key, lc.get("startedAt") or 0.0))
        refs_in = data.get("refs")
        refs = dict(refs_in) if isinstance(refs_in, dict) else {}
        refs["worker_named"] = str(worker)
        data["refs"] = refs
        data["worker"] = canonical
        alias_book[(desk, str(worker))] = canonical
        return specs

    def _watch_note(event, result) -> None:
        """Keep the watch current with one appended event,
        and judge a finish in the act. A start simply enters
        the book; a finish is _judge_finish's subject."""
        if watch is None or not result.inserted:
            return
        if statefold.norm_type(event.type) == "worker finished":
            _judge_finish(event, result)
            return
        try:
            with watch_lock:
                _watch_apply(watch, event)
        except Exception:
            pass

    def _judge_finish(event, result) -> None:
        """Flag a just-appended finish that landed with no
        standing start. Best-effort at the append point, as
        the webhook receipts are: the finish's own response
        stands whether or not the flag lands."""
        nonlocal watch
        if watch is None or not result.inserted:
            return
        data = event.to_dict()
        ref = statefold.item_ref(data)
        desk = statefold.desk_for(data, ref)
        if not desk:
            return
        try:
            with watch_lock:
                if (desk, event.worker) not in watch:
                    # A worker the book has never seen: re-read
                    # its movements from the journal before
                    # judging — the book may predate them. The
                    # re-read stops before this finish's own
                    # sequence: the finish is the act being
                    # judged, not evidence standing before it.
                    fresh = _build_watch(before_seq=result.seq)
                    if fresh is None:
                        return
                    watch = fresh
                reading = _watch_apply(watch, event)
            if reading is None or reading["standing_start"]:
                return
            append_and_signal(orphan_finish_event(
                event, form=reading["form"] or "orphan",
                finish_seq=result.seq, desk=desk, now=time.time()))
        except Exception:
            pass

    # The viewer samples (GR #1260): every public read notes
    # its viewer count with its moment, and the state form's
    # Users series reads them back (the last sample at or
    # before a point, else the first). Samples older than the
    # feed window plus an hour are pruned on each note — the
    # long series' reach is the window, and the prune keeps
    # the log the window's size, not the deployment's age.
    viewer_samples: list = []
    samples_lock = threading.Lock()

    def note_viewers(identity: str, now: float) -> int:
        watching = viewers.note(identity, now)
        with samples_lock:
            viewer_samples.append((now, watching))
            floor = now - FEED_WINDOW_SECONDS - 3600.0
            while viewer_samples and viewer_samples[0][0] < floor:
                viewer_samples.pop(0)
        return watching

    def samples_snapshot() -> list:
        with samples_lock:
            return list(viewer_samples)

    # The state cache (GR #1260): a record is a fold of the
    # window, keyed by the journal sequence it stands at. The
    # head record rebuilds when the head moves (or when the
    # cache has stood a minute — the window's edge moves with
    # the clock even when the journal does not); a patch's
    # cursor records are kept beside it, a small dict, so the
    # standing delta costs no fold at all.
    state_cache: dict = {"head": None, "record": None, "built": 0.0}
    cursor_cache: dict = {}
    state_lock = threading.Lock()

    def window_pairs(served_at: float):
        return journal.read_window(served_at - FEED_WINDOW_SECONDS).events

    def head_seq() -> int:
        top = journal.tail(1)
        return top.events[0][0] if top.events else 0

    def _count_at(seq: int) -> int | None:
        """The journal's length as it stood at a sequence:
        the count of its entries at or below it — the journal
        figure's primary for a record standing at that head
        (GR #1542). A read that fails names no count."""
        try:
            total = 0
            from_seq = 1
            while True:
                page = journal.read(from_seq=from_seq, limit=4096)
                if not page.events:
                    break
                for s, _ev in page.events:
                    if s <= seq:
                        total += 1
                    else:
                        return total
                from_seq = page.events[-1][0] + 1
                if len(page.events) < 4096:
                    break
            return total
        except Exception:
            return None

    def record_at(pairs: list, seq: int, served_at: float, *,
                  full: bool) -> dict:
        """The state record standing at a journal sequence:
        the fold over the window's events at or below it.
        ``full`` carries the figures and the default series;
        a cursor record carries the subjects alone."""
        below = [(s, ev) for s, ev in pairs if s <= seq]
        return statefold.build_record(
            below, now=served_at, samples=samples_snapshot(),
            subjects_only=not full, journal_total=_count_at(seq))

    def head_record(pairs: list, head: int, served_at: float) -> dict:
        with state_lock:
            if state_cache["record"] is not None and \
                    state_cache["head"] == head and \
                    served_at - state_cache["built"] < 60.0:
                return state_cache["record"]
        record = record_at(pairs, head, served_at, full=True)
        with state_lock:
            state_cache.update(head=head, record=record, built=served_at)
            cursor_cache[head] = record
        return record

    def cursor_record(pairs: list, seq: int, served_at: float) -> dict:
        with state_lock:
            record = cursor_cache.get(seq)
        if record is not None:
            return record
        record = record_at(pairs, seq, served_at, full=False)
        with state_lock:
            cursor_cache[seq] = record
            while len(cursor_cache) > 8:
                cursor_cache.pop(next(iter(cursor_cache)))
        return record

    # The journal-composed path (GR #1260's door, GR #1656's
    # form): on the Postgres backend the journal itself
    # composes the standing state from its standing rows —
    # state_record returns it whole, the record and the head
    # it stands at together — and the endpoint serves that
    # record, so the page stands complete from its first
    # call. (The path's first form served the signal_state
    # view's rows; the view stands retired, GR #1656
    # completed by GR #1682.) The fold above remains the
    # serving path on the local backends (SQLite / JSONL)
    # and the parity fixture's judge on every backend.
    view_backed = hasattr(journal, "state_record")

    def view_head_record(served_at: float):
        """The view's record under the state cache's own
        rule (rebuilt when the head moves, or when the cache
        has stood a minute — the window's edge moves with
        the clock), with the head the record stands at."""
        head = head_seq()
        with state_lock:
            if state_cache["record"] is not None and \
                    state_cache["head"] == head and \
                    served_at - state_cache["built"] < 60.0:
                return head, state_cache["record"]
        latest, record = journal.state_record(served_at)
        with state_lock:
            state_cache.update(head=latest, record=record,
                               built=served_at)
            cursor_cache[latest] = record
        return latest, record

    def view_cursor_record(seq: int, served_at: float) -> dict:
        """A patch's other side on the view path: the
        subjects standing at the cursor, from the journal's
        own subjects function, kept in the same small cache."""
        with state_lock:
            record = cursor_cache.get(seq)
        if record is not None:
            return record
        record = journal.state_subjects(
            seq, served_at - FEED_WINDOW_SECONDS)
        with state_lock:
            cursor_cache[seq] = record
            while len(cursor_cache) > 8:
                cursor_cache.pop(next(iter(cursor_cache)))
        return record

    def note_read(identity: str, now: float) -> int:
        """One public read's viewer note: the publisher's
        count, and — on the view path — the sample noted in
        the journal, where the view's Users series reads it."""
        watching = note_viewers(identity, now)
        if view_backed:
            journal.note_viewer_sample(
                now, watching,
                now - FEED_WINDOW_SECONDS - 3600.0)
        return watching

    # The bounded records the standing answers stand on
    # (GR #1696): a patch is the diff of two bounded
    # records — the reader's cursor's and the head's — so
    # each served head's bounded record is kept beside
    # the answers that serve it, in the cursor cache's
    # own small discipline. A cursor whose bounded record
    # the serve no longer keeps is answered under reset,
    # never a wrong patch: the standing rows hold no past
    # to re-derive it from, and re-folding the log to
    # rebuild it is the form GR #1656 retired.
    bounded_cache: dict = {}

    def bounded_at(head: int, record: dict) -> dict:
        """The bounded record standing at a head, derived
        once from the head's record and kept for the
        patches that stand on it."""
        with state_lock:
            bounded = bounded_cache.get(head)
        if bounded is not None:
            return bounded
        bounded = statefold.bounded_record(record)
        with state_lock:
            bounded_cache[head] = bounded
            while len(bounded_cache) > 8:
                bounded_cache.pop(next(iter(bounded_cache)))
        return bounded

    def bounded_cursor(seq: int) -> dict | None:
        """The bounded record a reader's cursor stands
        on: the kept record for a served head; the empty
        record for the journal's foot (a cursor of zero
        holds nothing, and its patch is the present set
        whole, carried as subjects); or None where the
        serve no longer keeps the cursor's record."""
        if seq == 0:
            return {}
        with state_lock:
            return bounded_cache.get(seq)

    def standing_answer(query: dict, served_at: float) -> dict:
        """``/state`` from the standing rows (GR #1656).

        Neither route calls ``signal_record``,
        ``signal_series_json``, ``signal_facts``, or the
        host-side window fold. The patch form (GR #1696)
        is the diff of the bounded records its two ends
        stand on — the subjects the window changed, the
        removals for the rows it closed — never the head
        record's whole held set under a patch label.
        """
        def param(name):
            values = query.get(name)
            if not values:
                return None
            try:
                return int(values[0])
            except ValueError:
                return None

        head, record = journal.standing_record(served_at)
        if query.get("initial", [None])[0] is not None:
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "initial": True,
                "initial_age": 0,
                "state": bounded_at(head, record),
            }
        if query.get("series", [None])[0] == "long":
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "series": journal.standing_series(),
            }
        at_raw = query.get("at", [None])[0]
        if at_raw is not None:
            try:
                at = float(at_raw)
            except ValueError:
                at = None
            if at is not None:
                counts = journal.standing_counts_at(at)
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "at": at,
                    "desks": counts["desks"],
                    "workers": counts["workers"],
                }
        from_seq = param("from_seq")
        if from_seq is not None:
            wait = param("wait") or 0
            wait = max(0, min(wait, 30))
            if wait and head <= from_seq:
                snapshot = append_count[0]
                with append_cond:
                    append_cond.wait_for(
                        lambda: append_count[0] != snapshot,
                        timeout=wait)
                head, record = journal.standing_record(served_at)
            if from_seq > head:
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "reset": True,
                    "from": from_seq,
                    "to": head,
                    "state": bounded_at(head, record),
                }
            bounded = bounded_at(head, record)
            old = bounded_cursor(from_seq)
            if old is None:
                # A cursor whose bounded record the serve
                # no longer keeps (GR #1696): the answer
                # is a fresh bounded record under reset,
                # never a patch computed against a record
                # the reader never stood on.
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "reset": True,
                    "from": from_seq,
                    "to": head,
                    "state": bounded,
                }
            subjects, removals = statefold.diff_records(old, bounded)
            read = journal.read(from_seq=from_seq + 1, limit=200)
            transients = [
                statefold.served_event(ev, seq)
                for seq, ev in read.events
            ]
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "patch": True,
                "from": from_seq,
                "to": head,
                "subjects": subjects,
                "removals": removals,
                "figures": record.get("figures"),
                "counts": record.get("counts"),
                "windowEvents": record.get("windowEvents"),
                "journal": record.get("journal"),
                "transients": transients,
            }
        return {
            "envelope": statefold.STATE_ENVELOPE,
            "served_at": served_at,
            "latest": head,
            "state": bounded_at(head, record),
        }

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # the journal is the log
            pass

        def _send(self, code: int, payload: dict, cors_origin: str = "*") -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            # Browser fetches arrive from other origins (see the
            # module docstring): CORS opens the transport. The feed
            # route names the demo's origin, as the settlement
            # stated; the token routes stay open.
            self.send_header("Access-Control-Allow-Origin", cors_origin)
            self.end_headers()
            self.wfile.write(body)

        def _send_page(self) -> None:
            # The deployment's own page (GR #1556, page.py):
            # the one HTML answer the endpoint gives, the
            # guided walk's last verification — the chain its
            # operator stood up, rendered from this serve's
            # own /state by the page itself.
            body = PAGE_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802 - the server's own naming
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _agent(self) -> str | None:
            header = self.headers.get("Authorization", "")
            if header.startswith("Bearer "):
                return tokens.verify(header[len("Bearer "):].strip())
            return None

        def _viewer_identity(self) -> str:
            # The source identity the transport forwards: the
            # first X-Forwarded-For entry when a proxy set one
            # (the Funnel does, measured on #951), else the peer
            # address — which behind a same-host proxy is the
            # proxy's own loopback, and every unforwarded reader
            # shares it. That collapse is the stated form's
            # named limit, not a defect to paper over.
            forwarded = self.headers.get("X-Forwarded-For", "")
            if forwarded.strip():
                return forwarded.split(",")[0].strip()
            return self.client_address[0]

        def _body(self) -> bytes:
            length = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(length) if length else b""

        def do_POST(self) -> None:  # noqa: N802 - the server's own naming
            if self.path == "/deliveries/ack":
                # Delivery is a row (GR #1565): the wake's
                # carrier acknowledges the rows it carried by
                # marking them delivered in the store — the
                # read-back is a select in the same store, and
                # no file changes hands.
                agent = self._agent()
                if agent is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                try:
                    data = json.loads(self._body() or b"{}")
                    ids = [int(x) for x in data.get("ids", [])]
                except (ValueError, TypeError):
                    self._send(400, {"error": "the body must be a JSON object with an ids list"})
                    return
                if store is None:
                    self._send(404, {"error": "no typed store stands bound to this serve"})
                    return
                marked = store.mark_delivered(ids, time.time())
                self._send(200, {"marked": marked})
                return
            if self.path == "/events":
                agent = self._agent()
                if agent is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                try:
                    data = json.loads(self._body() or b"{}")
                except ValueError:
                    self._send(400, {"error": "the body must be a JSON object"})
                    return
                if not isinstance(data, dict):
                    self._send(400, {"error": "the body must be a JSON object"})
                    return
                missing = [key for key in ("type", "source_key") if not data.get(key)]
                if missing:
                    self._send(400, {
                        "error": "missing required field(s): " + ", ".join(missing)
                        + " — source_key is the event's dedupe identity (see the setup steps)",
                    })
                    return
                # Server-side defaults for the envelope fields a raw
                # publisher may omit; source_key has no safe default
                # and is required above. ingress and observed_at are
                # always the server's own stamps.
                data.setdefault("occurred_at", time.time())
                data.setdefault("provenance", "reported")
                data.setdefault("source_hash", "")
                data["ingress"] = agent
                data["observed_at"] = time.time()
                # Presence is automatic (GR #1323): an event
                # naming a worker but no desk stands under
                # its publisher's own name — the token's
                # agent identity is the emission's desk name
                # until a deployment names it otherwise. A
                # publisher never has to declare a desk for
                # its workers to stand on the board, and an
                # event carrying a desk keeps its own.
                if data.get("worker") and not data.get("sub_contact"):
                    data["sub_contact"] = agent
                alias_specs = _canonicalize_event(data, agent)
                try:
                    event = Event.from_dict(data)
                except Exception as exc:  # a malformed event is refused, never half-appended
                    self._send(400, {"error": f"the event body is not a valid envelope: {exc}"})
                    return
                result = append_and_signal(event)
                if result.inserted:
                    named = (event.refs or {}).get("worker_named") or ""
                    for item_key, started_at in alias_specs:
                        correction = alias_finish_event(
                            desk=event.sub_contact or agent,
                            emitted=named, canonical=event.worker,
                            item_key=item_key, started_at=started_at,
                            now=time.time())
                        corr_result = append_and_signal(correction)
                        _watch_note(correction, corr_result)
                _watch_note(event, result)
                self._send(202, {"seq": result.seq, "inserted": result.inserted, "event_id": event.event_id})
                return
            if self.path == "/webhooks/github":
                raw = self._body()
                signature = self.headers.get("X-Hub-Signature-256", "")
                expected = "sha256=" + hmac.new(
                    webhook_secret.encode("utf-8"), raw, hashlib.sha256
                ).hexdigest()
                if not hmac.compare_digest(signature, expected):
                    # The refusal itself is journaled (GR #1173),
                    # latched per reason: an unverified delivery
                    # carries no trusted repo, so the receipt
                    # names none. The receipt is best-effort at
                    # the refusal point — the refusal's response
                    # stands whether or not it lands.
                    now = time.time()
                    suppressed = refusals.earn("signature", now)
                    if suppressed is not None:
                        detail = ("a delivery's signature did not "
                                  "verify; the delivery was refused "
                                  "and nothing it carried was read")
                        if suppressed:
                            detail += (f"; {suppressed} more refused "
                                       "inside the latch's hour")
                        try:
                            append_and_signal(webhook_receipt(
                                outcome="refused", detail=detail,
                                summary=("GitHub webhook: a delivery "
                                         "was refused — its signature "
                                         "did not verify."),
                                source_key=("trigger:webhook:refused:"
                                            f"signature:{int(now // 3600)}"),
                                now=now))
                        except Exception:
                            pass
                    self._send(401, {"error": "webhook signature does not verify"})
                    return
                try:
                    payload = json.loads(raw or b"{}")
                except ValueError as exc:
                    now = time.time()
                    suppressed = refusals.earn("unparseable", now)
                    if suppressed is not None:
                        detail = ("a delivery's payload did not "
                                  "parse; the delivery was refused")
                        if suppressed:
                            detail += (f"; {suppressed} more refused "
                                       "inside the latch's hour")
                        try:
                            append_and_signal(webhook_receipt(
                                outcome="refused", detail=detail,
                                summary=("GitHub webhook: a delivery "
                                         "was refused — its payload "
                                         "did not parse."),
                                source_key=("trigger:webhook:refused:"
                                            f"unparseable:{int(now // 3600)}"),
                                now=now))
                        except Exception:
                            pass
                    self._send(400, {"error": f"unparseable payload: {exc}"})
                    return
                event_name = self.headers.get("X-GitHub-Event", "")
                # Conversion is the boundary registry's act
                # (GR #1565): the serve invokes the one
                # registered converter for the delivery kind,
                # and the delivery's board facts stand tabled
                # in the typed store in the same act — no
                # derivation stage stands between the door and
                # the journal. The settled-green wake's holder
                # read (GR #1538) rides the same conversion
                # through the same seam.
                events = convert("github.webhook", config, event_name, payload,
                                 observed_at=time.time(),
                                 checks_reader=checks_reader,
                                 holder_reader=holder_reader)
                if store is not None:
                    try:
                        table_webhook_payload(store, event_name, payload)
                    except Exception as exc:
                        # Tabling is the store's currency, not
                        # the delivery's acceptance: the events
                        # stand appended below on their own
                        # merits — and the failure is recorded
                        # in the store's evaluation health
                        # (component boundary-tabling), never
                        # swallowed. If the store cannot take
                        # even the record, the appends below
                        # are the record of last resort.
                        try:
                            store.record_evaluation(
                                "boundary-tabling", at=time.time(),
                                outcome="failed",
                                detail=f"{event_name}: {exc}")
                        except Exception:
                            pass
                results = [append_and_signal(event) for event in events]
                # A verified delivery that carries no movement
                # the journal records leaves no receipt (GR
                # #1728, the receipts rule): the delivery fired
                # and completed its action — there was nothing
                # to record — and a successful firing is not
                # tracked. GR #1173's quiet receipt, and GR
                # #1514's latch that bounded it (24,556 quiet
                # receipts in the 2026-12-20 window count, 92.8%
                # of them check_run residue), retire with the
                # rule: the intake journals its failures — the
                # refusals above — and its successes stand in
                # db history, not in standing receipts.
                self._send(200, {"appended": sum(1 for r in results if r.inserted),
                                  "duplicates": sum(1 for r in results if not r.inserted),
                                  "seqs": [r.seq for r in results]})
                return
            self._send(404, {"error": "no such route"})

        def _feed_events(self, query: dict, served_at: float):
            """The feed's reads (GR #1223): the whole window, or
            one of the staged forms the query names — the newest
            slice, a backfill stage below a seq, or the delta
            after a cursor, with its wait. Every form returns
            (seq, event) pairs inside the same 24-hour window,
            and the journal's head seq as it stands after the
            read. The delta's wait stands on the append signal:
            it returns the moment this endpoint's appends land
            new events past the cursor, or when the wait lapses
            (appends from other processes are found by the
            re-read at the lapse, never lost)."""
            window_start = served_at - FEED_WINDOW_SECONDS

            def head_seq() -> int:
                top = journal.tail(1)
                return top.events[0][0] if top.events else 0

            def in_window(pairs):
                return [(s, ev) for s, ev in pairs
                        if ev.occurred_at >= window_start]

            def param(name):
                values = query.get(name)
                if not values:
                    return None
                try:
                    return int(values[0])
                except ValueError:
                    return None

            from_seq = param("from_seq")
            if from_seq is not None:
                wait = param("wait") or 0
                wait = max(0, min(wait, 30))

                def delta():
                    return in_window(
                        journal.read(from_seq=from_seq + 1).events)

                pairs = delta()
                if not pairs and wait:
                    snapshot = append_count[0]
                    with append_cond:
                        append_cond.wait_for(
                            lambda: append_count[0] != snapshot,
                            timeout=wait)
                    pairs = delta()
                return pairs, head_seq()
            before_seq = param("before_seq")
            limit = param("limit")
            if before_seq is not None and limit:
                # The K newest events below the cursor: seqs are
                # the journal's own order, so the K below N stand
                # inside the read from N-K.
                read = journal.read(from_seq=max(1, before_seq - limit))
                pairs = [(s, ev) for s, ev in read.events
                         if s < before_seq][-limit:]
                return in_window(pairs), head_seq()
            if limit:
                read = journal.tail(limit)
                return in_window(read.events), head_seq()
            read = journal.read_window(window_start)
            return list(read.events), head_seq()

        def _state(self, query: dict, served_at: float):
            """The state form's reads (GR #1260): the full
            record; the patch since a cursor, with its wait;
            the long series; the point read. On the Postgres
            backend every form is the journal's own SQL view
            and its functions (stateview.py) — one query
            returning the standing state whole; on the local
            backends the same forms are computed from the
            window read the feed serves, folded by statefold
            — the page's own fold, host-side."""
            if hasattr(journal, "standing_record"):
                return standing_answer(query, served_at)

            def param(name):
                values = query.get(name)
                if not values:
                    return None
                try:
                    return int(values[0])
                except ValueError:
                    return None

            window_start = served_at - FEED_WINDOW_SECONDS
            samples_floor = window_start - 3600.0
            if query.get("initial", [None])[0] is not None:
                # The bounded initial read (GR #1354): the
                # first paint's slice of the standing state,
                # inside the Author's bar — "The initial view
                # should be like... 0.5 seconds. Tops." On
                # the view path the answer is the maintained
                # cache's row alone (the pump refreshes it on
                # the append cadence; a cold cache refreshes
                # once here), so the read's cost is the
                # present's size, never the journal's. On the
                # local backends the same slice is derived
                # from the head record the fold computes.
                # The whole record follows behind the paint
                # over the standing forms, unbroken.
                if view_backed:
                    seq, bounded, computed_at = \
                        journal.state_initial()
                    if not bounded:
                        journal.refresh_initial(served_at)
                        seq, bounded, computed_at = \
                            journal.state_initial()
                    return {
                        "envelope": statefold.STATE_ENVELOPE,
                        "served_at": served_at,
                        "latest": seq,
                        "initial": True,
                        "initial_age": (served_at - computed_at
                                        if computed_at else None),
                        "state": bounded,
                    }
                pairs = window_pairs(served_at)
                head = head_seq()
                record = head_record(pairs, head, served_at)
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "initial": True,
                    "state": statefold.bounded_record(record),
                }
            if query.get("series", [None])[0] == "long":
                if view_backed:
                    series = journal.state_long_series(
                        head_seq(), window_start, served_at,
                        samples_floor)
                    samples = journal.state_samples(samples_floor)
                    return {
                        "envelope": statefold.STATE_ENVELOPE,
                        "served_at": served_at,
                        "latest": head_seq(),
                        "users_from": samples[0][0] if samples else None,
                        "series": series,
                    }
                pairs = window_pairs(served_at)
                ordered = statefold.order_events(pairs)
                series = statefold.long_series(
                    ordered, served_at * 1000.0, samples_snapshot())
                samples = samples_snapshot()
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head_seq(),
                    "users_from": samples[0][0] if samples else None,
                    "series": series,
                }
            at_raw = query.get("at", [None])[0]
            if at_raw is not None:
                try:
                    at = float(at_raw)
                except ValueError:
                    at = None
                if at is not None:
                    if view_backed:
                        counts = journal.state_counts_at(
                            head_seq(), window_start, at,
                            samples_floor)
                        return {
                            "envelope": statefold.STATE_ENVELOPE,
                            "served_at": served_at,
                            "latest": head_seq(),
                            "at": at,
                            "desks": counts["desks"],
                            "workers": counts["workers"],
                        }
                    pairs = window_pairs(served_at)
                    ordered = statefold.order_events(pairs)
                    counts = statefold.point_counts(ordered, at * 1000.0)
                    return {
                        "envelope": statefold.STATE_ENVELOPE,
                        "served_at": served_at,
                        "latest": head_seq(),
                        "at": at,
                        "desks": counts["desks"],
                        "workers": counts["workers"],
                    }
            from_seq = param("from_seq")
            if from_seq is not None:
                wait = param("wait") or 0
                wait = max(0, min(wait, 30))
                if wait and head_seq() <= from_seq:
                    snapshot = append_count[0]
                    with append_cond:
                        append_cond.wait_for(
                            lambda: append_count[0] != snapshot,
                            timeout=wait)
                if view_backed:
                    # The view's snapshot serves the whole
                    # answer the same way: the record and the
                    # head it stands at are one statement's
                    # read, and the transients are read below
                    # that head.
                    head, record = view_head_record(served_at)
                    first_seq = journal.state_window_first_seq(
                        window_start)
                    if from_seq > head or (
                            first_seq is not None and
                            from_seq < first_seq - 1):
                        return {
                            "envelope": statefold.STATE_ENVELOPE,
                            "served_at": served_at,
                            "latest": head,
                            "reset": True,
                            "from": from_seq,
                            "to": head,
                            "state": record,
                        }
                    old = view_cursor_record(from_seq, served_at)
                    subjects, removals = statefold.diff_records(
                        old, record)
                    read = journal.read(from_seq=from_seq + 1)
                    transients = [statefold.served_event(ev, seq)
                                  for seq, ev in read.events
                                  if ev.occurred_at >= window_start
                                  and seq <= head]
                    transients.sort(key=lambda e: (
                        statefold.ts_ms(e.get("occurred_at")),
                        e.get("seq") or 0))
                    return {
                        "envelope": statefold.STATE_ENVELOPE,
                        "served_at": served_at,
                        "latest": head,
                        "patch": True,
                        "from": from_seq,
                        "to": head,
                        "subjects": subjects,
                        "removals": removals,
                        "figures": record["figures"],
                        "counts": record["counts"],
                        "series": record["series"],
                        "windowEvents": record["windowEvents"],
                        "journal": record["journal"],
                        "transients": transients,
                    }
                # One window read serves the whole answer — the
                # record, the reset test and the transients all
                # stand on the same read, so no transient can
                # ride past the head the record stands at.
                pairs = window_pairs(served_at)
                head = head_seq()
                record = head_record(pairs, head, served_at)
                first_seq = pairs[0][0] if pairs else None
                if from_seq > head or (
                        first_seq is not None and
                        from_seq < first_seq - 1):
                    # A cursor the host cannot honor: the patch
                    # would be computed against a fold the reader
                    # never stood on. The answer is a fresh full
                    # record under reset, never a wrong patch.
                    return {
                        "envelope": statefold.STATE_ENVELOPE,
                        "served_at": served_at,
                        "latest": head,
                        "reset": True,
                        "from": from_seq,
                        "to": head,
                        "state": record,
                    }
                old = cursor_record(pairs, from_seq, served_at)
                subjects, removals = statefold.diff_records(old, record)
                transients = [statefold.served_event(ev, seq)
                              for seq, ev in pairs
                              if seq > from_seq]
                transients.sort(key=lambda e: (
                    statefold.ts_ms(e.get("occurred_at")),
                    e.get("seq") or 0))
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "patch": True,
                    "from": from_seq,
                    "to": head,
                    "subjects": subjects,
                    "removals": removals,
                    "figures": record["figures"],
                    "counts": record["counts"],
                    "series": record["series"],
                    "windowEvents": record["windowEvents"],
                        "journal": record["journal"],
                    "transients": transients,
                }
            if view_backed:
                head, record = view_head_record(served_at)
                return {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "latest": head,
                    "state": record,
                }
            pairs = window_pairs(served_at)
            head = head_seq()
            record = head_record(pairs, head, served_at)
            return {
                "envelope": statefold.STATE_ENVELOPE,
                "served_at": served_at,
                "latest": head,
                "state": record,
            }

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/" or self.path == "/page":
                self._send_page()
                return
            if self.path == "/state" or self.path.startswith("/state?"):
                served_at = time.time()
                watching = note_read(self._viewer_identity(), served_at)
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                payload = self._state(query, served_at)
                payload = privacy.censor_state_payload(
                    payload, current_marks())
                payload["viewers"] = watching
                payload["view_scope"] = (
                    list(view_scope) if view_scope else None)
                self._send(200, payload, cors_origin=PAGE_ORIGIN)
                return
            if self.path == "/feed" or self.path.startswith("/feed?"):
                served_at = time.time()
                watching = note_read(self._viewer_identity(), served_at)
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                pairs, latest = self._feed_events(query, served_at)
                marks = current_marks()
                pairs = sorted(pairs, key=lambda pair: pair[1].occurred_at)
                self._send(200, {
                    "envelope": FEED_ENVELOPE,
                    "served_at": served_at,
                    "viewers": watching,
                    "latest": latest,
                    "journalTotal": journal.count(),
                    "events": [privacy.censor_event(
                                   _served_event(ev, seq), marks)
                               for seq, ev in pairs],
                }, cors_origin=PAGE_ORIGIN)
                return
            if self.path.startswith("/deliveries"):
                # The deliveries read (GR #1565): the rows
                # standing undelivered for one desk — the wake
                # form's one question to the store, served.
                # Token-gated like the tail; the desk is the
                # query's own parameter, and a read names only
                # the rows it returns.
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                desk = (query.get("desk") or [""])[0]
                if store is None:
                    self._send(404, {"error": "no typed store stands bound to this serve"})
                    return
                self._send(200, {"deliveries": store.undelivered(desk or None)})
                return
            if self.path.startswith("/claims"):
                # The claims read, composed (GR #1729): one
                # request, the answer composed here from the
                # journal's claim derivation — see the module
                # docstring. Token-gated like the tail; a
                # journal that cannot answer the derivation
                # refuses named, in the health answer's form.
                # A repo standing under the deployment's
                # privacy marks contributes no claim rows:
                # the claim names its holder, and a marked
                # repo's movements are not served in any form.
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                try:
                    claims, span = _claims_answer(journal)
                except Exception as exc:
                    self._send(503, {
                        "error": f"the claims read cannot be composed: {exc}",
                    })
                    return
                marks = current_marks()
                claims = [
                    claim for claim in claims
                    if not marks.marks_repo(claim["repo"])
                ]
                span = {**span, "standing_claims": len(claims)}
                self._send(200, {
                    "claims": claims,
                    "span": span,
                    "latest": span["derived_through"],
                })
                return
            if self.path.startswith("/tail"):
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                # A lower seq and a limit. The SQL stops at the
                # limit. The default call is the head's page,
                # not a read from seq 1 through the head.
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                limit = 50
                if query.get("limit"):
                    try:
                        limit = int(query["limit"][0])
                    except ValueError:
                        limit = 50
                limit = max(1, min(limit, 1000))
                if query.get("from"):
                    try:
                        from_seq = int(query["from"][0])
                    except ValueError:
                        from_seq = 1
                    read = journal.read(from_seq=from_seq, limit=limit)
                else:
                    read = journal.tail(limit)
                marks = current_marks()
                self._send(200, {
                    "events": [{"seq": seq, "event": privacy.censor_event(_served_event(ev), marks)} for seq, ev in read.events],
                    "dead_letters": read.dead_letters,
                    "latest": journal.count(),
                })
                return
            if self.path == "/pr-verdict" or self.path.startswith("/pr-verdict?"):
                # The pr-verdict read (GR #1698): one PR's
                # verdict composed from the journal at the
                # serve (prverdict.py), in pr-verify's
                # standing output form — the route a seat
                # asks instead of polling GitHub. Open like
                # the state and feed reads; a repo standing
                # under the deployment's privacy marks is
                # refused whole, since the verdict's lines
                # are the repo's content in derived form and
                # cannot be censored piecemeal.
                served_at = time.time()
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                repo = (query.get("repo") or [""])[0]
                pr_raw = (query.get("pr") or [""])[0]
                issue_raw = (query.get("issue") or [""])[0]
                parts = repo.split("/")
                if len(parts) != 2 or not all(parts):
                    self._send(400, {"error": "the read names no repo — pass repo=OWNER/REPO"})
                    return
                try:
                    pr_number = int(pr_raw)
                    if pr_number <= 0:
                        raise ValueError
                except ValueError:
                    self._send(400, {"error": "the read names no PR — pass pr=N, the PR's number"})
                    return
                issue_number = None
                if issue_raw:
                    try:
                        issue_number = int(issue_raw)
                        if issue_number <= 0:
                            raise ValueError
                    except ValueError:
                        self._send(400, {"error": "the read's issue is not a number — pass issue=N or omit it"})
                        return
                if current_marks().marks_repo(repo):
                    self._send(403, {
                        "error": f"the repo {repo} stands under the deployment's "
                                 "privacy marks — its verdict is not served"
                    })
                    return
                answer = prverdict.verdict_for(
                    journal, repo, pr_number, issue_number)
                answer["served_at"] = served_at
                self._send(200, answer, cors_origin=PAGE_ORIGIN)
                return
            if self.path == "/health":
                try:
                    health = journal.health()
                except Exception as exc:
                    # The store does not answer its bounded probe:
                    # say so, as a refusal — a slow yes the
                    # consumers' deadlines turn into a no anyway
                    # is the worse lie (GR #1346).
                    self._send(503, {
                        "error": f"the journal does not answer: {exc}",
                        "chain_ok": False,
                    })
                    return
                payload = {
                    "events": health.events,
                    "chain_ok": health.chain_ok,
                    "chain_verified_through": health.chain_verified_through,
                    "chain_verified_at": health.chain_verified_at,
                    "chain_first_bad_seq": health.chain_first_bad_seq,
                    "store": health.store_state,
                    "store_detail": health.store_detail,
                }
                if store is not None:
                    # The evaluations' health (GR #1562's
                    # carried need): the last evaluation of
                    # each named component, from the store —
                    # a dead or refused evaluation stands in
                    # the health answer, not in a silence.
                    # The key stands only once an evaluation
                    # stands recorded, so the health form
                    # GR #1346 pinned is unchanged until the
                    # chain has an evaluation to report.
                    evaluations = {}
                    for component in ("staffing", "boundary-tabling"):
                        last = store.last_evaluation(component)
                        if last is not None:
                            evaluations[component] = last
                    if evaluations:
                        payload["evaluations"] = evaluations
                self._send(200, payload)
                return
            self._send(404, {"error": "no such route"})

    return Handler


def _verification_pump(journal, stop: threading.Event) -> None:
    """Keep the chain frontier at the journal's head (GR #1346):
    the audit catches up here, in bounded chunks, never on a
    health answer's path. A full chunk means more may stand
    behind it — press on; a short one means the frontier stands
    at the head — rest until new rows land. A store that raises
    is rested on, not spun against: the health path's own probe
    is where its state is reported."""
    from .journal import PUMP_ADVANCE_CHUNK

    while not stop.is_set():
        try:
            moved = journal.advance_verification(PUMP_ADVANCE_CHUNK)
        except Exception:
            moved = 0
            stop.wait(1.0)
            continue
        stop.wait(0.05 if moved >= PUMP_ADVANCE_CHUNK else 0.5)


def _initial_pump(journal, stop: threading.Event) -> None:
    """Keep the bounded initial record at the journal's
    head (GR #1354): refresh when the head has moved past
    the cached record, on a short cadence — the refresh is
    the whole record's one computation, done here, never
    on an initial read's path. A store that raises is
    rested on, not spun against."""
    while not stop.is_set():
        try:
            seq, _record, _at = journal.state_initial()
            top = journal.tail(1)
            head = top.events[0][0] if top.events else 0
            if head != seq:
                journal.refresh_initial(time.time())
        except Exception:
            stop.wait(1.0)
            continue
        stop.wait(1.0)


def _store_watch(journal, server: ThreadingHTTPServer, stop: threading.Event) -> None:
    """The serve's own watch over its store's connection
    (GR #1535): while the store's recovery stands inside its
    bound the serve serves on; the moment the store declares
    the connection lost for good, the watch stops the server,
    and ``serve`` ends the process on the same word — so the
    deployment's restart-on-failure supervision can do its
    one job, instead of a live process serving nothing. No
    second supervisor stands here: the watch is the serve
    reading its own store's state, beside the pumps that
    already read it."""
    while not stop.wait(1.0):
        if journal.connection_fatal():
            server.shutdown()
            return


def serve(journal_path: str, tokens_path: str, webhook_secret: str, host: str, port: int,
          config: AdapterConfig | None = None,
          view_scope: tuple[str, ...] | None = None,
          privacy_marks_path: str | None = None, checks_reader=None,
          holder_reader=None, store=None) -> None:
    """The journal serve: the old system's own process,
    whole. A deployment that has not cut over runs this —
    it opens its journal, stands its projection, runs its
    pumps and its watch, and serves the journal form. The
    domain serve is a separate composition
    (:func:`serve_domain`); no parameter of this function
    stands it up, and no branch in it reaches it."""
    # The journal opener is imported here, at its one call
    # site (GR #1837): the module also carries the domain
    # composition, and that process pays no journal import
    # for a call it never makes.
    from .journal import open_journal

    journal = open_journal(journal_path)
    if store is None:
        # The typed store stands in the journal's own
        # database (GR #1565): the serve binds it by default,
        # so the deliveries routes and the boundary's tabling
        # stand wherever the re-derived serve runs.
        from .typedstore import open_typed_store

        store = open_typed_store(journal_path)
        store.seed_components()
    tokens = TokenStore(tokens_path)
    # The privacy marks (GR #1471): a MarksFile over the
    # deployment's derived marks, re-read as the census
    # refresh rewrites it. No path, no censorship.
    marks = privacy.MarksFile(privacy_marks_path) \
        if privacy_marks_path else None
    server = ThreadingHTTPServer(
        (host, port),
        make_handler(journal, tokens, webhook_secret, config, view_scope,
                     privacy_marks=marks, checks_reader=checks_reader,
                     holder_reader=holder_reader, store=store))
    stop = threading.Event()
    pump = threading.Thread(
        target=_verification_pump, args=(journal, stop),
        daemon=True, name="signal-chain-verifier",
    )
    pump.start()
    if hasattr(journal, "refresh_initial"):
        initial_pump = threading.Thread(
            target=_initial_pump, args=(journal, stop),
            daemon=True, name="signal-initial-refresh",
        )
        initial_pump.start()
    if hasattr(journal, "connection_fatal"):
        watch = threading.Thread(
            target=_store_watch, args=(journal, server, stop),
            daemon=True, name="signal-store-watch",
        )
        watch.start()
    try:
        server.serve_forever()
    finally:
        stop.set()
        journal.close()
    if hasattr(journal, "connection_fatal") and journal.connection_fatal():
        # The store's word is final (GR #1535): the serve ends,
        # nonzero, so the supervision that already exists —
        # the deployment's restart-on-failure — fires. A serve
        # that stayed live on a lost journal is the hang this
        # issue files.
        raise SystemExit(
            "the journal's connection could not be re-established "
            "inside its bound; the serve ends so its supervision "
            "restarts it (GR #1535)")


def make_domain_handler(domain: DomainServe, tokens: TokenStore, webhook_secret: str,
                        config: AdapterConfig | None = None,
                        view_scope: tuple[str, ...] | None = None,
                        privacy_marks=None):
    """The domain serve's handler (GR #1769; the separate
    composition is GR #1813's cure): the domain routes
    alone, over a :class:`DomainServe`. No journal stands
    in this factory's closure and no route in it reaches
    one — the feed and tail routes answer with the
    retirement named, as a signpost, not a store. The
    privacy censorship stands: a marked repo's content
    strings never leave this process."""
    config = config or AdapterConfig()
    view_scope = tuple(view_scope) if view_scope else None

    def current_marks() -> privacy.PrivacyMarks:
        if privacy_marks is None:
            return privacy.EMPTY_MARKS
        return privacy_marks()

    viewers = ViewerWindow()
    refusals = ReceiptLatch()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # the domain rows are the log
            pass

        def _send(self, code: int, payload: dict, cors_origin: str = "*") -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", cors_origin)
            self.end_headers()
            self.wfile.write(body)

        def _send_page(self) -> None:
            # The deployment's own page (GR #1556, page.py),
            # rendered from this serve's own /state by the
            # page itself — the one HTML answer this serve
            # gives.
            body = PAGE_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802 - the server's own naming
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _agent(self) -> str | None:
            header = self.headers.get("Authorization", "")
            if header.startswith("Bearer "):
                return tokens.verify(header[len("Bearer "):].strip())
            return None

        def _viewer_identity(self) -> str:
            # The source identity the transport forwards:
            # the first X-Forwarded-For entry when a proxy
            # set one, else the peer address.
            forwarded = self.headers.get("X-Forwarded-For", "")
            if forwarded.strip():
                return forwarded.split(",")[0].strip()
            return self.client_address[0]

        def _body(self) -> bytes:
            length = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(length) if length else b""

        def _refusal_receipt(self, key: str, detail: str) -> None:
            """One refused delivery's receipt, in the
            receipts rule's domain form (GR #1769): the
            trigger fire the triggers standing derives its
            failures from, latched per reason under the one
            receipts rule. Best-effort at
            the refusal point — the refusal's response
            stands whether or not it lands."""
            now = time.time()
            suppressed = refusals.earn(key, now)
            if suppressed is None:
                return
            if suppressed:
                detail += (f"; {suppressed} more refused "
                           "inside the latch's hour")
            try:
                domain.write_refusal("webhook", detail)
            except Exception:
                pass

        def do_POST(self) -> None:  # noqa: N802 - the server's own naming
            if self.path == "/deliveries/ack":
                # The acknowledgement on the domain
                # deliveries table (GR #1769): the wake's
                # carrier marks the rows it carried delivered.
                agent = self._agent()
                if agent is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                try:
                    data = json.loads(self._body() or b"{}")
                    ids = [int(x) for x in data.get("ids", [])]
                except (ValueError, TypeError):
                    self._send(400, {"error": "the body must be a JSON object with an ids list"})
                    return
                self._send(200, {"marked": domain.ack_deliveries(ids)})
                return
            if self.path == "/events":
                agent = self._agent()
                if agent is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                try:
                    data = json.loads(self._body() or b"{}")
                except ValueError:
                    self._send(400, {"error": "the body must be a JSON object"})
                    return
                if not isinstance(data, dict):
                    self._send(400, {"error": "the body must be a JSON object"})
                    return
                missing = [key for key in ("type", "source_key") if not data.get(key)]
                if missing:
                    self._send(400, {
                        "error": "missing required field(s): " + ", ".join(missing)
                        + " — source_key is the event's dedupe identity (see the setup steps)",
                    })
                    return
                data.setdefault("occurred_at", time.time())
                data.setdefault("provenance", "reported")
                data.setdefault("source_hash", "")
                data["ingress"] = agent
                data["observed_at"] = time.time()
                # Presence is automatic (GR #1323): an
                # event naming a worker but no desk stands
                # under its publisher's own name.
                if data.get("worker") and not data.get("sub_contact"):
                    data["sub_contact"] = agent
                # The domain layer's publications
                # (GR #1769): routed to the domain writers
                # by type (see DomainServe) — the answer
                # names the writes performed and any type
                # that stands with no domain home.
                try:
                    writes, unmapped = domain.route_event(data)
                except Exception as exc:
                    self._send(503, {
                        "error": f"the domain write refused the "
                                 f"publication: {exc}"})
                    return
                self._send(202, {"writes": writes,
                                 "unmapped": unmapped})
                return
            if self.path == "/webhooks/github":
                raw = self._body()
                signature = self.headers.get("X-Hub-Signature-256", "")
                expected = "sha256=" + hmac.new(
                    webhook_secret.encode("utf-8"), raw, hashlib.sha256
                ).hexdigest()
                if not hmac.compare_digest(signature, expected):
                    # The refusal itself is recorded
                    # (GR #1173), in the domain form: a
                    # trigger fire, latched per reason. An
                    # unverified delivery carries no trusted
                    # repo, so the receipt names none.
                    self._refusal_receipt(
                        "signature",
                        "a delivery's signature did not verify; "
                        "the delivery was refused and nothing "
                        "it carried was read")
                    self._send(401, {"error": "webhook signature does not verify"})
                    return
                try:
                    payload = json.loads(raw or b"{}")
                except ValueError as exc:
                    self._refusal_receipt(
                        "unparseable",
                        "a delivery's payload did not parse; "
                        "the delivery was refused")
                    self._send(400, {"error": f"unparseable payload: {exc}"})
                    return
                event_name = self.headers.get("X-GitHub-Event", "")
                # The domain layer's intake (GR #1769): the
                # delivery writes through the domain write
                # side and stands on its rows alone — no
                # conversion, no typed tabling, no derived
                # wake. A write the layer refuses is answered
                # as a refusal, and its receipt lands as a
                # trigger fire in the receipts rule's form.
                if event_name == "ping":
                    self._send(200, {"ok": True,
                                     "zen": payload.get("zen")})
                    return
                try:
                    writes = domain.write_webhook(
                        event_name, payload, config)
                except Exception as exc:
                    try:
                        domain.write_refusal(
                            "webhook",
                            f"the domain write refused the "
                            f"{event_name} delivery: {exc}")
                    except Exception:
                        pass
                    self._send(503, {
                        "error": f"the domain write refused the "
                                 f"delivery: {exc}"})
                    return
                self._send(200, {"writes": writes})
                return
            self._send(404, {"error": "no such route"})

        def do_GET(self) -> None:  # noqa: N802 - the server's own naming
            if self.path == "/" or self.path == "/page":
                self._send_page()
                return
            if self.path == "/state" or self.path.startswith("/state?"):
                # The prepared document (GR #1769): the
                # read layer's standing state, served as it
                # stands — the panels hold the document
                # whole and discriminate by its shape (the
                # GR #1732 page form). The sample lands in
                # the domain samples table. A repo under the
                # deployment's privacy marks has its rows'
                # titles withheld by the privacy censorship.
                served_at = time.time()
                watching = viewers.note(
                    self._viewer_identity(), served_at)
                document = domain.read_state()
                presentation = dict(document["presentation"])
                refreshed_at = presentation.get("refreshed_at")
                if refreshed_at is not None and not isinstance(
                        refreshed_at, str):
                    presentation["refreshed_at"] = (
                        refreshed_at.isoformat())
                marks = current_marks()
                for panel in ("issues", "pull_requests"):
                    for row in document["state"].get(panel) or []:
                        repo = (f"{row.get('repo_owner')}/"
                                f"{row.get('repo_name')}")
                        if marks.marks_repo(repo):
                            row["title"] = ""
                payload = {
                    "envelope": statefold.STATE_ENVELOPE,
                    "served_at": served_at,
                    "state": document["state"],
                    "presentation": presentation,
                    "viewers": watching,
                    "view_scope": (
                        list(view_scope) if view_scope else None),
                    # The sibling series read (GR #1818,
                    # the truth pass): the samples series
                    # beside the composed document, never
                    # inside it — the monitors' serving
                    # reads the layer's derived table, not
                    # a page-side accumulation.
                    "series": domain.read_series(served_at),
                }
                domain.note_sample(served_at, watching, document)
                self._send(200, payload, cors_origin=PAGE_ORIGIN)
                return
            if self.path == "/feed" or self.path.startswith("/feed?"):
                # The feed is the retired journal layer's
                # read (GR #1769): this deployment stands on
                # the domain layer, whose reads are /state
                # and /pr-verdict. The refusal names the
                # retirement rather than serving a stale
                # fold — a signpost, not a store: no journal
                # stands in this process to read.
                self._send(410, {
                    "error": "the feed reads the retired journal "
                             "layer — this deployment stands on "
                             "the domain layer, whose reads are "
                             "/state and /pr-verdict (GR #1769)"})
                return
            if self.path.startswith("/deliveries"):
                # The outbox read on the domain deliveries
                # table (GR #1769): the rows standing
                # undelivered for one desk — the wake form's
                # one question. Token-gated.
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                desk = (query.get("desk") or [""])[0]
                self._send(200, {
                    "deliveries": domain.deliveries(desk or None)})
                return
            if self.path.startswith("/claims"):
                # The claims read on the settled tables
                # (GR #1769): the read layer's issue
                # standing, composed at the serve — the
                # GR #1729 derivation on its new home. A
                # repo standing under the deployment's
                # privacy marks contributes no claim rows.
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                claims = domain.claims()
                marks = current_marks()
                claims = [
                    claim for claim in claims
                    if not marks.marks_repo(claim["repo"])
                ]
                self._send(200, {
                    "claims": claims,
                    "span": {"standing_claims": len(claims)},
                })
                return
            if self.path.startswith("/tail"):
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                # The tail is the retired journal layer's
                # read (GR #1769) — see the feed's refusal.
                self._send(410, {
                    "error": "the tail reads the retired journal "
                             "layer — this deployment stands on "
                             "the domain layer, whose reads are "
                             "/state and /pr-verdict (GR #1769)"})
                return
            if self.path == "/pr-verdict" or self.path.startswith("/pr-verdict?"):
                # The pr-verdict read (GR #1698, GR #1769):
                # one PR's verdict composed from the read
                # layer — the pull request row's checks, in
                # pr-verify's standing output form. Open like
                # the state read; a repo standing under the
                # deployment's privacy marks is refused
                # whole.
                served_at = time.time()
                query = urllib.parse.parse_qs(
                    urllib.parse.urlparse(self.path).query)
                repo = (query.get("repo") or [""])[0]
                pr_raw = (query.get("pr") or [""])[0]
                issue_raw = (query.get("issue") or [""])[0]
                parts = repo.split("/")
                if len(parts) != 2 or not all(parts):
                    self._send(400, {"error": "the read names no repo — pass repo=OWNER/REPO"})
                    return
                try:
                    pr_number = int(pr_raw)
                    if pr_number <= 0:
                        raise ValueError
                except ValueError:
                    self._send(400, {"error": "the read names no PR — pass pr=N, the PR's number"})
                    return
                # An ``issue=`` parameter names the journal
                # form's issue walk, which does not stand
                # in this composition: the read layer's
                # verdict is composed whole from the PR's
                # own row. The parameter is refused in
                # plain words (GR #1837) — never accepted
                # and silently unused, the compat form the
                # landed domain branch carried.
                if issue_raw:
                    self._send(400, {
                        "error": "this serve composes the verdict "
                                 "from the PR's own row — issue= "
                                 "names the journal form's walk, "
                                 "which does not stand here; pass "
                                 "repo= and pr="})
                    return
                if current_marks().marks_repo(repo):
                    self._send(403, {
                        "error": f"the repo {repo} stands under the deployment's "
                                 "privacy marks — its verdict is not served"
                    })
                    return
                answer = domain.pr_verdict(
                    parts[0], parts[1], pr_number)
                answer["served_at"] = served_at
                self._send(200, answer, cors_origin=PAGE_ORIGIN)
                return
            if self.path == "/health":
                # The domain layer's standing alone
                # (GR #1813): this serve holds no journal,
                # so its health states the live layer — its
                # tables' presence and its presentation's
                # generation. A layer that does not answer
                # its bounded probe is refused named, in
                # GR #1346's form.
                try:
                    standing = domain.health()
                except Exception as exc:
                    self._send(503, {
                        "error": f"the domain layer does not answer: {exc}",
                    })
                    return
                self._send(200, {"domain": standing})
                return
            self._send(404, {"error": "no such route"})

    return Handler


def serve_domain(dsn: str, tokens_path: str, webhook_secret: str, host: str, port: int,
                 config: AdapterConfig | None = None,
                 view_scope: tuple[str, ...] | None = None,
                 privacy_marks_path: str | None = None) -> None:
    """The domain serve (GR #1769; the separate composition
    is GR #1813's cure): a :class:`DomainServe` on the
    deployment's Postgres database, the presentation
    refresher standing in its process, and the domain
    handler. No journal is opened here — the old system
    does not stand in this process in any form: no event
    store, no projection, no pumps over a retired store,
    and no watch that could end this serve on a retired
    store's word. A deployment that has not cut over runs
    the journal serve (:func:`serve`) instead; the choice
    is the deployment's declaration, made at the command
    surface, and this process contains no road back."""
    domain = DomainServe(dsn)
    tokens = TokenStore(tokens_path)
    # The privacy marks (GR #1471): a MarksFile over the
    # deployment's derived marks, re-read as the census
    # refresh rewrites it.
    marks = privacy.MarksFile(privacy_marks_path) \
        if privacy_marks_path else None
    server = ThreadingHTTPServer(
        (host, port),
        make_domain_handler(domain, tokens, webhook_secret, config,
                            view_scope, privacy_marks=marks))
    stop = threading.Event()
    domain.start_refresher(stop)
    try:
        server.serve_forever()
    finally:
        stop.set()
        domain.close()


def publish_event(base_url: str, token: str, event: dict) -> dict:
    """The wrapper's client: publish one event to a deployment's
    endpoint. The server stamps the ingress from the token."""
    request = urllib.request.Request(
        base_url.rstrip("/") + "/events",
        data=json.dumps(event).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))
