"""One publish token per deployment (GR #1659).

Setup issues one bearer. ``signal token issue`` refuses, and
names the reason. The serve loads its token table once, at
start (``publish.serve`` constructs one ``TokenStore`` and
passes that object to the handler). A name written into the
file after that load is not in the table the process holds:
the handler refuses it until a new ``TokenStore`` reads the
file. This test does not start a live serve, and it does not
print a token.
"""

from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.commands import token_cmd  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.setup import ONE_TOKEN_REASON, load_deployment, run_setup  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
import unittest
import tempfile

R = "ViraXVespa/GameRight"


def _post(base: str, token: str, source_key: str) -> int:
    body = json.dumps({
        "type": "worker.started",
        "source_key": source_key,
        "summary": "a surface names itself with desk and worker",
        "sub_contact": "Grok Build",
        "worker": "grok-build-one-token",
    }).encode("utf-8")
    request = urllib.request.Request(
        base + "/events", data=body, method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


class OneTokenTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_token_issue_refuses_and_mints_nothing(self):
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                action="issue", agent="page", tokens=None, deployment=None),
            out=[])
        status, fields = token_cmd(ctx)
        assert status == "FAIL"
        assert fields["reason"] == "one publish token per deployment"
        assert "token" not in fields
        assert ctx.out == [ONE_TOKEN_REASON]
        assert not (self.tmp_path / "tokens.json").exists()

    def test_a_name_issued_after_the_table_loads_is_refused(self):
        # The serve's load: one TokenStore, read at construction,
        # held for the life of the handler. A second store is the
        # other process that writes the file after that start.
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [])
        assert found.status == "PASS"
        assert found.fields["agents"] == ["orchestrator"]
        config = load_deployment(str(root))
        loaded = TokenStore(root / "tokens.json")
        original = _bearer_from_setup(found.lines)
        assert loaded.verify(original) == "orchestrator"

        later = TokenStore(root / "tokens.json")
        minted = later.issue("page")
        assert loaded.verify(minted) is None
        assert loaded.agents() == ["orchestrator"]
        assert loaded.verify(original) == "orchestrator"

        journal = SqliteJournal(root / "journal.db")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(journal, loaded, config["webhook_secret"]))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        try:
            assert _post(base, minted, "one-token:late") == 401
            assert _post(base, original, "one-token:bearer") == 202
        finally:
            server.shutdown()
            journal.close()

        # A process that loads the table again sees the name.
        # The serve that already started does not.
        reloaded = TokenStore(root / "tokens.json")
        assert reloaded.verify(minted) == "page"
        assert reloaded.verify(original) == "orchestrator"
        journal = SqliteJournal(root / "journal.db")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(journal, reloaded, config["webhook_secret"]))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        try:
            assert _post(base, minted, "one-token:reloaded") == 202
        finally:
            server.shutdown()
            journal.close()


def _bearer_from_setup(lines: list[str]) -> str:
    for line in lines:
        if line.strip().startswith("orchestrator:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError("setup did not show the one bearer")


if __name__ == "__main__":
    unittest.main()
