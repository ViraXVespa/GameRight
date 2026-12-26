from __future__ import annotations
from gameright.signal import publish


DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class _StubWriter:
    """Records the domain writer calls a routing makes."""

    def __init__(self):
        self.calls: list[tuple] = []

    def worker_event(self, event):
        self.calls.append(("worker_event", event.get("type")))
        return ["worker.stubbed"]

    def resource_transition(self, queue, record, kind, reason=""):
        self.calls.append(("resource_transition", queue, kind))
        return ["resource.stubbed"]

    def trigger_firing(self, name, outcome, detail=""):
        self.calls.append(("trigger_firing", name, outcome))
        return ["trigger.stubbed"]

    def github_webhook(self, event_name, payload, config=None):
        self.calls.append(("github_webhook", event_name))
        return ["github.stubbed"]


def _bare_serve(writer) -> publish.DomainServe:
    serve = object.__new__(publish.DomainServe)
    import threading

    serve._write_lock = threading.Lock()
    serve._writer = writer
    return serve


def _free_port() -> int:
    import socket

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class _Http:
    """Small HTTP hands for the composed classes, over a
    base URL (the composed serves bind a real port)."""

    def __init__(self, base: str, token: str | None = None):
        import json

        self._base = base
        self._token = token
        self._json = json

    def call(self, method, path, body=None):
        import urllib.error
        import urllib.request

        data = None
        headers = {}
        if body is not None:
            data = self._json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        request = urllib.request.Request(
            self._base + path, data=data, headers=headers,
            method=method)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, self._json.loads(
                    response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, self._json.loads(err.read().decode("utf-8"))

    def wait_for_health(self):
        """Poll /health until the serve answers 200, and
        return that answer."""
        import time

        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                status, answer = self.call("GET", "/health")
                if status == 200:
                    return answer
            except Exception:
                pass
            time.sleep(0.2)
        raise AssertionError("the serve did not answer /health in 30s")


class _FakeDocumentFetcher:
    """The push trigger's read seam, standing in the
    platform's place: the documents it holds, by path;
    a path it does not hold is the platform's positive
    absence; a path in ``refusing`` fails the read."""

    def __init__(self, documents=None, refusing=()):
        self.documents = documents or {}
        self.refusing = set(refusing)
        self.reads: list[str] = []

    def fetch_document(self, repo, path):
        self.reads.append(path)
        if path in self.refusing:
            raise RuntimeError("the read was refused")
        return self.documents.get(path)


def _push_payload(*, ref="refs/heads/main", commits=()):
    return {
        "ref": ref,
        "repository": {"full_name": "ViraXVespa/GameRight",
                       "default_branch": "main"},
        "commits": list(commits),
    }
