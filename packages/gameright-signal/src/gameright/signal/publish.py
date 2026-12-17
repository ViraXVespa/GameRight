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
  names the demo's origin.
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
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .envelope import Event
from .githubadapter import AdapterConfig
from .github_webhook import events_from_webhook
from .journal import open_journal
from .tokens import TokenStore

FEED_ENVELOPE = "signaling-journal/1"
FEED_WINDOW_SECONDS = 24 * 60 * 60
FEED_ORIGIN = "https://viraxvespa.github.io"


def make_handler(journal, tokens: TokenStore, webhook_secret: str, config: AdapterConfig | None = None):
    config = config or AdapterConfig()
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
                read = journal.read_window(served_at - FEED_WINDOW_SECONDS)
                events = sorted(
                    (ev for _, ev in read.events), key=lambda ev: ev.occurred_at
                )
                self._send(200, {
                    "envelope": FEED_ENVELOPE,
                    "served_at": served_at,
                    "events": [ev.to_dict() for ev in events],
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
                    "events": [{"seq": seq, "event": ev.to_dict()} for seq, ev in read.events],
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
