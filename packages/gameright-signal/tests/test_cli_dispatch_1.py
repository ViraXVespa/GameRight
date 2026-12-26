from __future__ import annotations
from clidispatchkit import *  # noqa: F401,F403
import threading
from pathlib import Path
import unittest
import tempfile
from clidispatchkit import R, _free_port, _run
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
        # The deployment dir stands by hand: the specimen's
        # subject is the publish command's parsing, and the
        # token file is the only setup output it reads —
        # the stand-up's own domain form (GR #2037) is
        # judged in the setup suites.
        root.mkdir(parents=True)

        store = TokenStore(root / "tokens.json")
        token = store.issue("orchestrator")
        draws = 0
        while not token.startswith("-"):
            token = store.issue("orchestrator")
            draws += 1
            assert draws < 10000, "issuance never drew a leading-dash token"

        # The serve the publish lands on is the domain
        # composition (GR #2024: the journal serve is
        # retired), stood in-process over the domainserve
        # kit's stub writer. The specimen's subject is the
        # publish command's own parsing, driven through
        # the real CLI below; the serve is its vehicle.
        from http.server import ThreadingHTTPServer

        from domainservekit import _StubWriter, _bare_serve
        from gameright.signal import publish as publish_pkg
        from gameright.signal.githubadapter import AdapterConfig

        writer = _StubWriter()
        handler = publish_pkg.make_domain_handler(
            _bare_serve(writer), TokenStore(root / "tokens.json"),
            "test-secret", AdapterConfig())
        port = _free_port()
        server = ThreadingHTTPServer(("127.0.0.1", port), handler)
        serve_thread = threading.Thread(
            target=server.serve_forever, daemon=True)
        serve_thread.start()
        base = f"http://127.0.0.1:{port}"
        try:
            code, out = _run(
                ["signal", "publish", "worker.started",
                 "--summary", "published with a leading-dash token",
                 "--url", base, "--token", token],
                logs,
            )
            assert code == 0 and "published:" in out
            assert ("worker_event", "worker.started") in writer.calls
        finally:
            server.shutdown()
            server.server_close()
