from __future__ import annotations
from clidispatchkit import *  # noqa: F401,F403
import json
import threading
import time
import urllib.request
from pathlib import Path
import unittest
import tempfile
from clidispatchkit import R, _free_port, _run, _token_from_output
from test_cli_dispatch_2 import CliDispatch_part2
from test_cli_dispatch_3 import CliDispatch_part3


class CliDispatchTests(unittest.TestCase, CliDispatch_part2, CliDispatch_part3):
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
        # (its behaviour over boards is test_boardstate_1.py's ground).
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
