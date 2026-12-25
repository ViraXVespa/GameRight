from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ..page import PAGE_HTML
from .journal_handler_posts import JournalHandlerPosts
from .journal_handler_state import JournalHandlerState
from .journal_handler_reads import JournalHandlerReads
from .journal_handler_webhook import JournalHandlerWebhook
from .journal_handler_feed import JournalHandlerFeed
from .journal_handler_answers import JournalHandlerAnswers
from .journal_handler_cursor import JournalHandlerCursor


class JournalHandler(BaseHTTPRequestHandler, JournalHandlerPosts, JournalHandlerState, JournalHandlerReads, JournalHandlerWebhook, JournalHandlerFeed, JournalHandlerAnswers, JournalHandlerCursor):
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
            return self.__class__._serve.tokens.verify(header[len("Bearer "):].strip())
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
