"""The PR watcher's webhook service (issue #616):
``gameright watch serve`` — the endpoint GitHub POSTs
to, and ``watch verdict``, the one-payload replay door.

The service is a stdlib ``http.server`` process the
adopter exposes through a public HTTPS front door —
Tailscale Funnel in the documented setup (docs/watch.md
gives the reasoning and the checklist). It does three
things with each delivery and nothing more: verify the
signature against the watch secret, fold the payload
into the watch state through ``watchverdict``, and
append any settled event to the sink. It holds no
judgement of its own.

**Secret custody.** The webhook secret is the endpoint's
only authentication, so it is never in the repo, never
in the state file, and never printed: ``serve`` reads it
from ``$GAMERIGHT_WATCH_SECRET`` or a ``--secret-file``
outside the repo, and refuses to start without one —
serving unsigned would accept anyone's payload as CI
truth. The same value stands in the repo's GitHub
webhook settings, entered once by the adopter.

``handle_delivery`` is the seam the fixture tests replay
recorded deliveries through: raw bytes and headers in,
an HTTP status and the settled events out, no socket
required. The socket layer below it is plumbing.
"""
from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import watch, watchverdict

SECRET_ENV = "GAMERIGHT_WATCH_SECRET"


def handle_delivery(state, secret, event_type, body, signature, now=None):
    """One delivery, judged: (http_status, events,
    problem). A bad signature is a 401 and changes
    nothing; unparseable JSON is a 400; a verified
    payload folds into the state and returns what it
    settled."""
    if not watchverdict.verify_signature(secret, body, signature):
        return 401, [], "bad-signature"
    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, [], "bad-json"
    if not isinstance(payload, dict):
        return 400, [], "bad-json"
    return 200, watchverdict.apply_event(state, event_type, payload, now), ""


def verdict(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch verdict``: replay one
    recorded webhook payload at the core and print what
    it settles, over a throwaway state seeded from
    --repo/--pr. With --signature, the payload's raw bytes
    are verified against $GAMERIGHT_WATCH_SECRET first.
    Writes nothing."""
    payload_arg = str(getattr(ctx.args, "payload", "") or "")
    event_type = str(getattr(ctx.args, "event", "") or "").strip()
    if not payload_arg or event_type not in ("check_run", "check_suite"):
        return watch._refusal(
            ctx,
            ["watch verdict needs --payload FILE and --event check_run|check_suite. Nothing was read."],
            "bad-verdict-args",
        )
    path = Path(payload_arg).expanduser()
    try:
        raw = path.read_bytes()
        payload = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return watch._refusal(ctx, [f"watch verdict: {path} cannot be read as a JSON payload ({exc})."], "bad-payload")
    signature = str(getattr(ctx.args, "signature", "") or "")
    if signature and not watchverdict.verify_signature(os.environ.get(SECRET_ENV, ""), raw, signature):
        return watch._refusal(
            ctx,
            [f"watch verdict: the signature does not verify against ${SECRET_ENV}; the payload was not judged."],
            "bad-signature",
        )
    state = watchverdict.new_state()
    repo, pr, problem = watch._repo_pr(ctx)
    if not problem:
        destination = str(getattr(ctx.args, "destination", "") or "verdict")
        watchverdict.register(state, repo, pr, destination)
    events = watchverdict.apply_event(state, event_type, payload)
    if not events:
        ctx.out.line(
            "held: this payload settles nothing — one delivery rarely "
            "carries a whole settled state; replay the sequence to see the fire."
        )
        return "INFO", {"events": 0}
    for event in events:
        ctx.out.line(f"fires: {event['verdict']} for {event['repo']} #{event['pr']} at {event['head_sha']}")
        ctx.out.line(json.dumps(event, sort_keys=True))
    return "PASS", {"events": len(events), "verdict": events[-1]["verdict"]}


class _Service:
    """The server's held world: state, secret, sink, and
    the lock that serializes deliveries (the state is one
    document; two deliveries folding at once would race
    it)."""

    def __init__(self, state_path: Path, sink_path: Path, secret: str, state: dict):
        self.state_path = state_path
        self.sink_path = sink_path
        self.secret = secret
        self.state = state
        self.lock = threading.Lock()

    def deliver(self, event_type: str, body: bytes, signature: str | None) -> tuple[int, list]:
        with self.lock:
            status, events, _problem = handle_delivery(self.state, self.secret, event_type, body, signature)
            if status == 200:
                if events:
                    watch.append_events(self.sink_path, events)
                watch.save_state(self.state_path, self.state)
            return status, events


def build_server(service: _Service, host: str, port: int) -> ThreadingHTTPServer:
    """The HTTP plumbing over a ``_Service``: POST any
    path with a GitHub event, get the verdict's status;
    GET /health answers for the front door's sake."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - the stdlib's name
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            status, events = service.deliver(
                self.headers.get("X-GitHub-Event") or "",
                body,
                self.headers.get("X-Hub-Signature-256"),
            )
            self._answer(status, {"events": len(events)})

        def do_GET(self):  # noqa: N802 - the stdlib's name
            if self.path.rstrip("/") == "/health":
                self._answer(200, {"watch": "up"})
            else:
                self._answer(404, {"error": "not-found"})

        def _answer(self, status: int, payload: dict):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *args):  # the run's own lines are the log
            pass

    return ThreadingHTTPServer((host, port), Handler)


def serve(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch serve``: run the
    webhook endpoint until stopped. Settled events land
    in the sink as they fire; the listening line below is
    the run's own output."""
    state_path = watch.state_path(ctx)
    state, problem = watch.load_state(state_path)
    if problem:
        return watch._refusal(ctx, [f"watch serve: {problem} Nothing was served."], "bad-state")
    secret = os.environ.get(SECRET_ENV, "")
    secret_file = str(getattr(ctx.args, "secret_file", "") or "")
    if not secret and secret_file:
        try:
            secret = Path(secret_file).expanduser().read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            secret = ""
    if not secret:
        return watch._refusal(
            ctx,
            [
                f"watch serve: no watch secret — set ${SECRET_ENV} or pass "
                "--secret-file PATH (outside the repo). The secret is the "
                "endpoint's only authentication; serving without one would "
                "accept unsigned deliveries as CI truth. Nothing was served."
            ],
            "no-secret",
        )
    sink_arg = str(getattr(ctx.args, "sink", "") or "")
    sink_path = (
        Path(sink_arg).expanduser()
        if sink_arg
        else state_path.parent / "watch-events.jsonl"
    )
    host = str(getattr(ctx.args, "host", "") or "127.0.0.1")
    port = int(getattr(ctx.args, "port", 0) or 8765)
    service = _Service(state_path, sink_path, secret, state)
    server = build_server(service, host, port)
    ctx.out.line(
        f"watch serve: listening on http://{host}:{port} — state {state_path}, "
        f"sink {sink_path}, {len(state['registrations'])} registration(s). "
        "Expose this port through the front door (docs/watch.md) and point "
        "the repo's webhook at it."
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return "PASS", {"registrations": len(state["registrations"])}
