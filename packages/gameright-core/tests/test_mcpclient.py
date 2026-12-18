"""The declared-MCP wire (issue #998): one session with a declared
server, over both transports a declaration may name. The stdio
specimens ride the fixture in test_mcpproviders.py; here the
streamable-HTTP double — an in-process server speaking the same
protocol, granting a session id at initialize — and the named
transport failures.
"""
import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import mcpclient, mcpdecl
from test_mcpproviders import FixtureTree


def _answer(msg: dict) -> dict | None:
    method = msg.get("method")
    if method == "initialize":
        return {"protocolVersion": "2024-11-05", "capabilities": {},
                "serverInfo": {"name": "http-fixture", "version": "1"}}
    if method == "tools/list":
        return {"tools": [{
            "name": "ping",
            "description": "Answer with a pong.",
            "inputSchema": {"type": "object", "properties": {}},
            "annotations": {"readOnlyHint": True},
        }]}
    if method == "tools/call":
        return {"content": [{"type": "text", "text": "pong"}]}
    return None


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802 — the server's own method name
        length = int(self.headers.get("Content-Length", 0))
        try:
            msg = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            msg = {}
        if "id" not in msg:  # a notification: accepted, unanswered
            self.send_response(202)
            self.end_headers()
            return
        result = _answer(msg)
        body = json.dumps(
            {"jsonrpc": "2.0", "id": msg["id"], "result": result}
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Mcp-Session-Id", "fixture-session")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep the suite's output clean
        pass


class HttpTransportTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        port = self.server.server_address[1]
        self.provider = mcpdecl.Provider(
            name="web", owner="fake-toolset", group="look",
            transport="http", command="",
            url=f"http://127.0.0.1:{port}/mcp", path=Path("d.toml"),
        )

    def test_list_and_call_over_http(self):
        tools = mcpclient.list_tools(self.provider, timeout=10)
        self.assertEqual([t["name"] for t in tools], ["ping"])
        result = mcpclient.call_tool(self.provider, "ping", {}, timeout=10)
        self.assertEqual(result["content"][0]["text"], "pong")

    def test_an_unreachable_http_provider_refuses_named(self):
        provider = mcpdecl.Provider(
            name="down", owner="fake-toolset", group="look",
            transport="http", command="",
            url="http://127.0.0.1:1/mcp", path=Path("d.toml"),
        )
        with self.assertRaises(mcpclient.WireRefusal) as caught:
            mcpclient.list_tools(provider, timeout=5)
        self.assertIn("cannot be reached", str(caught.exception))
        self.assertIn("'down'", str(caught.exception))


class StdioTransportTests(unittest.TestCase):
    def test_list_and_call_over_stdio(self):
        tree = FixtureTree(self)
        (provider,) = tree.providers()
        tools = mcpclient.list_tools(provider, timeout=10)
        self.assertEqual(
            [t["name"] for t in tools], ["echo_text", "add"]
        )
        result = mcpclient.call_tool(
            provider, "echo_text", {"text": "wire"}, timeout=10
        )
        self.assertEqual(result["content"][0]["text"], "echo: wire")

    def test_a_command_that_never_answers_times_out_named(self):
        tree = FixtureTree(
            self, command=f"{sys.executable} -c \"import time; time.sleep(30)\""
        )
        (provider,) = tree.providers()
        with self.assertRaises(mcpclient.WireRefusal) as caught:
            mcpclient.list_tools(provider, timeout=2)
        self.assertIn("did not answer within 2s", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
