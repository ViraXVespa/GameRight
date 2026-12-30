from __future__ import annotations
import io
import os
import sys
from contextlib import contextmanager
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402




@contextmanager
def _standing_in(root: Path):
    """Run the wrapped acts standing in ``root``: the wrapper
    resolves a stated door against the map of the tree it
    stands in, so a door specimen stands in its fixture tree."""
    previous = Path.cwd()
    os.chdir(root)
    try:
        yield
    finally:
        os.chdir(previous)


# A fixture tree's carried map: two doors — one dividing its
# work into jobs, one stating its work whole — in the routes
# file's own block style.
FIXTURE_ROUTES = """\
version: 1
doors:
  signal:
    file: design/signal.md
    jobs:
      journal: design/signal.md
      adapters: design/signal.md
  status:
    file: docs/status.md
    jobs: {}
"""


def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


class SpecimenServe:
    """A specimen serve for the emit carriage (GR #2820):
    stands on a real port, captures the events POSTed to
    /events in order, and answers in the domain serve's
    form (the writes it performed, the unmapped types).
    It verifies no presentation — the specimen boundary,
    stated plainly: the real serve's verification stands
    proved on its own tests; what stands proved here is
    the wrapper's carriage — the derivation in the act
    and the publish over the wire."""

    def __init__(self):
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        self.captured: list[dict] = []
        captured = self.captured

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                if self.path != "/events":
                    self.send_response(404)
                    self.end_headers()
                    return
                body = json.loads(self.rfile.read(
                    int(self.headers["Content-Length"])))
                captured.append(body)
                payload = json.dumps({
                    "writes": [str(body.get("type") or "")],
                    "unmapped": []}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self):
        self._server.shutdown()
        self._server.server_close()


def specimen_surface(root: Path, serve_url: str) -> None:
    """A specimen surface store under ``root`` (an
    XDG_CONFIG_HOME): every value a dummy in its shape,
    named specimen — a credential record standing fresh
    (its expiry in 2100), so signing never reaches the
    network. The store the wrapper's signing resolves."""
    import json

    surfaces = root / "gameright" / "surfaces"
    surfaces.mkdir(parents=True, exist_ok=True)
    (surfaces / "specimen.json").write_text(json.dumps({
        "surface": "specimen", "credential": "github-device",
        "client_id": "specimen-client-id",
        "serve_url": serve_url}), encoding="utf-8")
    (surfaces / "specimen.credential").write_text(json.dumps({
        "access_token": "specimen-access-token",
        "expires_at": 4102444800.0,
        "refresh_token": "specimen-refresh-token"}), encoding="utf-8")
    (surfaces / "specimen.verifier").write_text(json.dumps({
        "verifier": "specimen-verifier"}), encoding="utf-8")


import contextlib


@contextlib.contextmanager
def stand_carriage(tmp_root):
    """The carriage standing for one act, outside a
    TestCase: yields the specimen serve's captured list."""
    serve = SpecimenServe()
    xdg = Path(tmp_root) / "xdg"
    specimen_surface(xdg, serve.url)
    saved = os.environ.get("XDG_CONFIG_HOME")
    os.environ["XDG_CONFIG_HOME"] = str(xdg)
    try:
        yield serve.captured
    finally:
        if saved is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = saved
        serve.stop()


class CarriageFixture:
    """The emit specimen's standing ground (GR #2820): a
    specimen serve standing on a real port and a specimen
    surface store the signing resolves through
    XDG_CONFIG_HOME. ``stand_carriage`` in a test's setUp,
    ``drop_carriage`` in its tearDown; the events the
    wrapper published stand in ``self.captured``."""

    def stand_carriage(self, tmp_path: Path):
        self.serve = SpecimenServe()
        self.captured = self.serve.captured
        xdg = tmp_path / "xdg"
        specimen_surface(xdg, self.serve.url)
        self._xdg_before = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(xdg)

    def drop_carriage(self):
        if self._xdg_before is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._xdg_before
        self.serve.stop()
