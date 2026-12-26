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
