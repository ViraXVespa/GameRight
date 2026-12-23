"""The signal group driven through the real CLI surface.

Every command the group registers is dispatched here by its argv
pair, end to end: the shipped setup surface stands a deployment
up, serve runs (in a thread — it is a server), publish lands over
HTTP and straight into a journal, and the read commands answer
over the deployment the first steps built. The census's live path
reads live boards through gh and is exercised by its own suite
over fixtures; here its refusal — no repos named — is what the
CLI surface proves offline.
"""

from __future__ import annotations

import io
import json
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402
import unittest
import tempfile

R = "ViraXVespa/GameRight"

def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()

def _token_from_output(out: str, agent: str) -> str:
    for line in out.splitlines():
        if line.strip().startswith(f"{agent}:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"no token line for {agent} in CLI output")

def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class CliDispatchTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_signal_group_end_to_end_via_cli(self):
        logs = self.tmp_path / "_logs"
        code, out = _run(["signal", "about"], logs)
        assert code == 0 and "signal" in out

        code, out = _run(["signal", "setup"], logs)
        assert code == 0 and "RESULT INFO" in out and "steps=6" in out

        root = self.tmp_path / "deployment"
        code, out = _run(
            ["signal", "setup", "--root", str(root), "--repos", R,
             "--agents", "orchestrator"],
            logs,
        )
        assert code == 0 and "RESULT PASS" in out
        token = _token_from_output(out, "orchestrator")

        code, out = _run(["signal", "token", "list", "--deployment", str(root)], logs)
        assert code == 0 and "orchestrator" in out and "demo" not in out
        code, out = _run(
            ["signal", "token", "issue", "--deployment", str(root), "--agent", "page"], logs)
        assert code != 0 and "one publish token per deployment" in out
        assert "does not mint a token per surface" in out

        # Serve through the CLI in a thread (it is a server; the
        # thread is the test's, the port a free one it picked).
        port = _free_port()
        serve_thread = threading.Thread(
            target=_run,
            args=(["signal", "serve", "--journal", str(root / "journal.db"),
                   "--tokens", str(root / "tokens.json"), "--port", str(port)], logs),
            daemon=True,
        )
        serve_thread.start()
        base = f"http://127.0.0.1:{port}"
        deadline = time.time() + 15
        while True:
            try:
                with urllib.request.urlopen(base + "/health", timeout=2) as response:
                    health = json.loads(response.read().decode("utf-8"))
                break
            except Exception:
                if time.time() > deadline:
                    raise AssertionError("signal serve did not come up on its port")
                time.sleep(0.1)
        # The health form (GR #1346): the count, the chain's
        # standing, and the frontier's position stated in
        # numbers — and the store's own standing beside them
        # (GR #1535): ok here, named so a recovering store's
        # answer differs in kind, not in shape.
        verified_at = health.pop("chain_verified_at")
        # Health names the census. The chain walk is the
        # pump's, so the frontier may still stand at 0.
        assert verified_at >= 0
        through = health.pop("chain_verified_through")
        assert through in (0, 1)
        if through:
            assert verified_at > 0
        assert health == {"events": 1, "chain_ok": True,
                          "chain_first_bad_seq": None,
                          "store": "ok", "store_detail": ""}

        code, out = _run(
            ["signal", "publish", "worker.started", "--summary", "started via the CLI",
             "--url", base, "--token", token],
            logs,
        )
        assert code == 0 and "published at seq 2" in out

        code, out = _run(
            ["signal", "publish", "worker.finished", "--summary", "finished via the CLI",
             "--journal", str(root / "journal.db")],
            logs,
        )
        assert code == 0 and "journaled at seq 3" in out

        code, out = _run(["signal", "tail", "--deployment", str(root)], logs)
        assert code == 0 and "chain verifies: True" in out and "worker.started" in out

        code, out = _run(["signal", "metrics", "--deployment", str(root)], logs)
        assert code == 0 and "RESULT PASS" in out

        code, out = _run(["signal", "handover", "--journal", str(root / "journal.db")], logs)
        assert code == 0 and "RESULT PASS" in out

        # The census refuses plainly when no repos are named (its live
        # path is the fixture suites' ground, not this offline run's).
        code, out = _run(["signal", "census"], logs)
        assert code != 0 and "name the repos" in out

        # The board-state reconciler refuses plainly the same way
        # (its behaviour over boards is test_boardstate.py's ground).
        code, out = _run(["signal", "board-reconcile"], logs)
        assert code != 0 and "name the repos" in out

    def test_publish_with_a_leading_dash_token_via_cli(self):
        # Issue #1110: TokenStore.issue draws from the urlsafe alphabet,
        # whose tokens open with "-" one draw in ~64; argparse read
        # such a token, passed in the documented space form, as an
        # option string and died with "expected one argument" — the
        # failure that reddened main's package-independence leg
        # while the aggregated suite, drawing a luckier token,
        # stayed green. Draw on the product's own issuance until a
        # leading-dash token stands, then publish with it through
        # the real CLI: before the cure this test dies in
        # SystemExit 2; after it, the publish lands.
        from gameright.signal.tokens import TokenStore

        logs = self.tmp_path / "_logs"
        root = self.tmp_path / "deployment"
        code, out = _run(
            ["signal", "setup", "--root", str(root), "--repos", R,
             "--agents", "orchestrator"],
            logs,
        )
        assert code == 0 and "RESULT PASS" in out

        store = TokenStore(root / "tokens.json")
        token = store.issue("orchestrator")
        draws = 0
        while not token.startswith("-"):
            token = store.issue("orchestrator")
            draws += 1
            assert draws < 10000, "issuance never drew a leading-dash token"

        port = _free_port()
        serve_thread = threading.Thread(
            target=_run,
            args=(["signal", "serve", "--journal", str(root / "journal.db"),
                   "--tokens", str(root / "tokens.json"), "--port", str(port)], logs),
            daemon=True,
        )
        serve_thread.start()
        base = f"http://127.0.0.1:{port}"
        deadline = time.time() + 15
        while True:
            try:
                with urllib.request.urlopen(base + "/health", timeout=2) as response:
                    response.read()
                break
            except Exception:
                if time.time() > deadline:
                    raise AssertionError("signal serve did not come up on its port")
                time.sleep(0.1)

        code, out = _run(
            ["signal", "publish", "worker.started",
             "--summary", "published with a leading-dash token",
             "--url", base, "--token", token],
            logs,
        )
        assert code == 0 and "published at seq 2" in out

    def test_publish_reports_a_domain_answer(self):
        # Issue #1853: a domain serve answers POST /events
        # with the writes it performed and any unmapped
        # type, and that answer carries no seq. The CLI
        # used to die with KeyError after the serve had
        # already accepted the write.
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
                 "--token", "test-token",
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

    def test_figcheck_via_cli(self):
        # The figure reconciliation pass (GR #1539-#1542)
        # through the CLI surface: a report run over a fresh
        # deployment reads its figures against their
        # primaries and appends nothing; the queue primary
        # stands unconfigured in this deployment, so its
        # figures stand named unreadable in the report — and
        # under --apply the cycle's emission lands, the
        # health receipt among it.
        logs = self.tmp_path / "_logs"
        root = self.tmp_path / "deployment"
        code, out = _run(
            ["signal", "setup", "--root", str(root), "--repos", R,
             "--agents", "orchestrator"],
            logs,
        )
        assert code == 0 and "RESULT PASS" in out

        code, out = _run(
            ["signal", "figcheck", "--deployment", str(root)], logs)
        assert code == 0 and "RESULT PASS" in out
        assert "figure reconciler:" in out
        assert "queue read: unreadable" in out

        code, out = _run(
            ["signal", "figcheck", "--deployment", str(root),
             "--apply"], logs)
        assert code == 0 and "RESULT PASS" in out
        assert "appended" in out and "event(s) to the journal" in out

    def test_adapter_cycle_via_cli(self):
        # The Surface Adapter's process form (issue #1723), one
        # cycle at a time: a specimen Muse root — one agent
        # folder, one session transcript — polls into a journal
        # through the Muse drivers, and the kept cursor makes
        # the second cycle a no-op over the same ground.
        logs = self.tmp_path / "_logs"
        agents = self.tmp_path / "agents"
        sessions = agents / "agent-a-1" / "sessions"
        sessions.mkdir(parents=True)
        lines = [
            {"type": "session_header", "version": 1, "session_id": "s-1",
             "agent_id": "a-1", "created_at": "2026-12-21T00:00:00+00:00"},
            {"type": "item", "seq": 0, "source": "runtime",
             "created_at": "2026-12-21T00:00:01+00:00",
             "item": {"type": "message", "role": "user"}},
        ]
        (sessions / "s-1.jsonl").write_text(
            "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        journal = self.tmp_path / "journal.jsonl"
        state = self.tmp_path / "adapter-state.json"
        argv = ["signal", "adapter", "--surface", "muse", "--root", str(agents),
                "--journal", str(journal), "--state", str(state)]
        code, out = _run(argv, logs)
        assert code == 0 and "RESULT PASS" in out and "ingested=2" in out
        assert "surface.record" in out  # the cycle's notices print
        code, out = _run(argv, logs)
        assert code == 0 and "ingested=0" in out  # the cursor kept the frontier

    def test_staffing_refusals_via_cli(self):
        # The staffing signal's offline-provable surface (its live
        # comparison is the module suite's ground): with no pools
        # record stated it refuses plainly, and a pools record
        # that does not parse is refused with its defect named.
        logs = self.tmp_path / "_logs"
        root = self.tmp_path / "deployment"
        code, out = _run(
            ["signal", "setup", "--root", str(root), "--repos", R,
             "--agents", "orchestrator"],
            logs,
        )
        assert code == 0 and "RESULT PASS" in out

        code, out = _run(["signal", "staffing", "--deployment", str(root)], logs)
        assert code != 0 and "no pools record" in out

        bad = self.tmp_path / "pools.json"
        bad.write_text('[{"name": "P", "desk": "D", "repos": [], "order": 1}]',
                       encoding="utf-8")
        code, out = _run(
            ["signal", "staffing", "--deployment", str(root), "--pools", str(bad)], logs)
        assert code != 0 and "does not parse" in out and "names no boards" in out

    def test_signal_wake_script_refuses_an_unaddressed_desk_via_cli(self):
        # The generic wake hook (GR #1565) generates from the
        # store's desk registry: a desk the registry does not
        # address is refused in plain words at the CLI surface
        # — a hook for an unregistered desk would wake nobody.
        logs = self.tmp_path / "_logs"
        code, out = _run(
            ["signal", "wake-script", "--journal",
             str(self.tmp_path / "journal.db"), "--desk", "GameRight"],
            logs,
        )
        assert code != 0 and "names no chat" in out

    def test_queue_commands_via_cli(self):
        """The resource queue system (GR #1726) driven through
        the CLI surface: the entries listed, a job submitted,
        admitted by a runner pass, waited on to its outcome,
        the queue's face read, and the monitor's fold read off
        the journal the carriage wrote."""
        logs = self.tmp_path / "logs"
        config = self.tmp_path / "queues.json"
        config.write_text(json.dumps({"resources": [{
            "name": "gpu", "state_dir": "gpu-state", "cap": 1,
            "enforcement": "on", "classes": [{"name": "gpu"}],
            "journal": str(self.tmp_path / "journal.db")}]}),
            encoding="utf-8")
        base = ["--config", str(config), "--resource", "gpu"]

        code, out = _run(["signal", "queue-resources", "--config", str(config)], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("gpu: cap 1", out)

        code, out = _run(["signal", "queue-submit", *base, "--title", "cli job",
                          "--by", "seat", "--job-class", "gpu",
                          "--job-command", "echo carried"], logs)
        self.assertEqual(code, 0, out)
        job = next(line.split()[1] for line in out.splitlines()
                   if line.startswith("submitted "))

        code, out = _run(["signal", "queue-wait", *base, "--job", job,
                          "--timeout", "30"], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("succeeded", out)

        code, out = _run(["signal", "queue-status", *base], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("succeeded 1", out)

        code, out = _run(["signal", "queue-run", *base], logs)
        self.assertEqual(code, 0, out)

        code, out = _run(["signal", "queue-monitor", "--journal",
                          str(self.tmp_path / "journal.db"),
                          "--resource", "gpu"], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("last finished", out)

        code, out = _run(["signal", "queue-submit", *base, "--title", "bad",
                          "--by", "seat", "--job-class", "nope",
                          "--job-command", "true"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("unknown class 'nope'", out)
