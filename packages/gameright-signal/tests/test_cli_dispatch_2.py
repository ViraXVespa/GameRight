from __future__ import annotations
from clidispatchkit import *  # noqa: F401,F403
import json
import threading
from clidispatchkit import R, _run


class CliDispatch_part2:
    def test_publish_reports_a_domain_answer(self):
        # Issue #1853: a domain serve answers POST /events
        # with the writes it performed and any unmapped
        # type, and that answer carries no seq. The CLI
        # used to die with KeyError after the serve had
        # already accepted the write.
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        from surfaceauthkit import signed_in

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802 - the server's own naming
                length = int(self.headers.get("Content-Length") or 0)
                self.rfile.read(length)
                body = json.dumps({
                    "writes": ["worker.opened"],
                    "unmapped": ["worker.activity"],
                }).encode()
                self.send_response(202)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt, *args):
                return

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            code, out = _run(
                ["signal", "publish", "worker.started",
                 "--summary", "domain answer",
                 "--url", f"http://127.0.0.1:{port}",
                 "--surface", signed_in(self.tmp_path, "grok-build"),
                 "--source-key", "grok-build:1853:started"],
                self.tmp_path / "_logs",
            )
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(code, 0, out)
        self.assertIn("published: worker.opened", out)
        self.assertIn("unmapped: worker.activity", out)
        self.assertIn("RESULT PASS", out)
