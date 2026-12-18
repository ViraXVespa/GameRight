"""The publish endpoint (§13 item 1's second half; §2's intake).

One small HTTP service, standard library only:

- ``POST /events`` — the reported-movement path. Authenticated by
  the caller's per-agent bearer token; the authenticated agent
  becomes the event's ``ingress`` (a publisher cannot claim another
  agent's name), the server stamps ``observed_at`` from its own
  clock, and the event is appended to the journal.
- ``POST /webhooks/github`` — the observed path's front door.
  Authenticated by the delivery's HMAC-SHA256 signature against the
  deployment's webhook secret; the payload maps through the GitHub
  adapter's webhook mapping and every derived event is appended.
- ``GET /tail?from=N`` — the journal, readable by token: the
  router's pull and any deployment tooling's read. The response
  carries ``latest`` (the journal's head seq) so a reader polls
  incrementally from its cursor.
- ``GET /feed`` — **the demo surface's live read** (the Author's
  requirement on #952, 2026-12-17; the route the §13 settlement
  denominated on #969). Public, no credential — a static page
  cannot hold one, and the journal carries only public-record
  movement (the §3.6 envelope carries no tokens and no private
  data). The response is the read contract the demo shell builds
  against: ``{"envelope": "signaling-journal/1", "served_at":
  <this server's clock at serve time>, "events": [<§3.6
  events>]}``, the events of the last 24 hours in occurred_at
  order, read by the journal's tail-window walk so the cost
  tracks the window, not the journal's size. The read is served
  from the same store the webhook intake appends to, so
  freshness is the intake's own (seconds, driven by deliveries
  at movement time), never an export cadence. CORS on this route
  names the demo's origin. Each served event is an **item** of
  the board and carries its viewer line where derivation
  denominates one (``lines.py``): ``line`` with ``line_source``
  (``authored`` | ``extracted``), derived at serve time from the
  stored event — the journal itself is never rewritten to hold
  a derivation. The envelope also carries
  ``viewers``: the count of distinct viewer identities that
  have read the feed inside the trailing viewer window (60
  seconds), this read included — the denomination recorded on
  #951 (2026-12-17). A static page holds no standing
  connections to count, so the number denominates *pollers of
  the feed inside a minute*: an identity is the source address
  the transport forwards (the first ``X-Forwarded-For`` entry
  when the request arrived through a proxy that sets it —
  the house deployment's Funnel does — else the peer address,
  which behind a same-host proxy is the proxy's own loopback).
  Everyone behind one forwarded address collapses into one
  identity; the field names the count, never the identities.
- ``GET /health`` — journal count and chain state.

The endpoint is transport-agnostic: the house deployment reaches it
through a Tailscale Funnel (the route the plan names sufficient);
a hosted deployment fronts the same service its own way. Nothing
here knows which.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .envelope import Event
from .githubadapter import AdapterConfig
from .github_webhook import events_from_webhook
from .journal import open_journal
from .lines import served_fields
from .tokens import TokenStore


def _served_event(event: Event) -> dict:
    """One event as a served item: the envelope's fields, with
    the derivation's viewer-line fields standing in place of the
    stored authored field. An item that carries a line carries
    ``line`` and ``line_source``; an item that carries none
    carries neither — the stored envelope's bare ``line`` field
    (the authored input, empty for most events) is an intake
    shape, not a served one."""
    data = event.to_dict()
    fields = served_fields(event)
    if fields:
        data.update(fields)
    else:
        data.pop("line", None)
    if not data.get("label"):
        data.pop("label", None)
    if not data.get("phase"):
        data.pop("phase", None)
    if not data.get("door"):
        data.pop("door", None)
    return data

FEED_ENVELOPE = "signaling-journal/1"
FEED_WINDOW_SECONDS = 24 * 60 * 60
FEED_ORIGIN = "https://viraxvespa.github.io"
VIEWER_WINDOW_SECONDS = 60.0


class ViewerWindow:
    """Who is watching the feed, denominated as pollers inside a
    window (the #951 denomination in the module docstring).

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


def make_handler(journal, tokens: TokenStore, webhook_secret: str, config: AdapterConfig | None = None):
    config = config or AdapterConfig()
    viewers = ViewerWindow()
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
            # denominated; the token routes stay open.
            self.send_header("Access-Control-Allow-Origin", cors_origin)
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
            # shares it. That collapse is the denomination's
            # named limit, not a defect to paper over.
            forwarded = self.headers.get("X-Forwarded-For", "")
            if forwarded.strip():
                return forwarded.split(",")[0].strip()
            return self.client_address[0]

        def _body(self) -> bytes:
            length = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(length) if length else b""

        def do_POST(self) -> None:  # noqa: N802 - the server's own naming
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
                try:
                    event = Event.from_dict(data)
                except Exception as exc:  # a malformed event is refused, never half-appended
                    self._send(400, {"error": f"the event body is not a valid envelope: {exc}"})
                    return
                result = journal.append(event)
                self._send(202, {"seq": result.seq, "inserted": result.inserted, "event_id": event.event_id})
                return
            if self.path == "/webhooks/github":
                raw = self._body()
                signature = self.headers.get("X-Hub-Signature-256", "")
                expected = "sha256=" + hmac.new(
                    webhook_secret.encode("utf-8"), raw, hashlib.sha256
                ).hexdigest()
                if not hmac.compare_digest(signature, expected):
                    self._send(401, {"error": "webhook signature does not verify"})
                    return
                try:
                    payload = json.loads(raw or b"{}")
                except ValueError as exc:
                    self._send(400, {"error": f"unparseable payload: {exc}"})
                    return
                event_name = self.headers.get("X-GitHub-Event", "")
                events = events_from_webhook(config, event_name, payload, observed_at=time.time())
                results = [journal.append(event) for event in events]
                self._send(200, {"appended": sum(1 for r in results if r.inserted),
                                  "duplicates": sum(1 for r in results if not r.inserted),
                                  "seqs": [r.seq for r in results]})
                return
            self._send(404, {"error": "no such route"})

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/feed" or self.path.startswith("/feed?"):
                served_at = time.time()
                watching = viewers.note(self._viewer_identity(), served_at)
                read = journal.read_window(served_at - FEED_WINDOW_SECONDS)
                events = sorted(
                    (ev for _, ev in read.events), key=lambda ev: ev.occurred_at
                )
                self._send(200, {
                    "envelope": FEED_ENVELOPE,
                    "served_at": served_at,
                    "viewers": watching,
                    "events": [_served_event(ev) for ev in events],
                }, cors_origin=FEED_ORIGIN)
                return
            if self.path.startswith("/tail"):
                if self._agent() is None:
                    self._send(401, {"error": "a valid per-agent publish token is required"})
                    return
                from_seq = 1
                if "from=" in self.path:
                    try:
                        from_seq = int(self.path.split("from=", 1)[1].split("&")[0])
                    except ValueError:
                        pass
                read = journal.read(from_seq=from_seq)
                self._send(200, {
                    "events": [{"seq": seq, "event": _served_event(ev)} for seq, ev in read.events],
                    "dead_letters": read.dead_letters,
                    "latest": journal.count(),
                })
                return
            if self.path == "/health":
                verdict = journal.verify()
                self._send(200, {"events": journal.count(), "chain_ok": verdict.ok})
                return
            self._send(404, {"error": "no such route"})

    return Handler


def serve(journal_path: str, tokens_path: str, webhook_secret: str, host: str, port: int,
          config: AdapterConfig | None = None) -> None:
    journal = open_journal(journal_path)
    tokens = TokenStore(tokens_path)
    server = ThreadingHTTPServer((host, port), make_handler(journal, tokens, webhook_secret, config))
    try:
        server.serve_forever()
    finally:
        journal.close()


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
