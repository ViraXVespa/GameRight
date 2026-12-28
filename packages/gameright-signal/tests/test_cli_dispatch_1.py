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

    def test_publish_under_a_surface_configuration_via_cli(self):
        # GR #2322: publish signs with the configured surface.
        from surfaceauthkit import registry, signed_in

        logs = self.tmp_path / "_logs"
        surfaces, _ = registry(self.tmp_path, "muse")
        from http.server import ThreadingHTTPServer

        from domainservekit import _StubWriter, _bare_serve
        from gameright.signal import publish as publish_pkg
        from gameright.signal.githubadapter import AdapterConfig

        writer = _StubWriter()
        handler = publish_pkg.make_domain_handler(
            _bare_serve(writer), surfaces,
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
                 "--summary", "published under a surface",
                 "--surface", signed_in(self.tmp_path, "muse", base)],
                logs,
            )
            assert code == 0 and "published:" in out
            assert ("worker_event", "worker.started") in writer.calls
        finally:
            server.shutdown()
            server.server_close()
