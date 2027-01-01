from __future__ import annotations
from domainrelaykit import *  # noqa: F401,F403
import os
import unittest
from pathlib import Path
from gameright.signal import domainread, domainrelay, domainschema  # noqa: E402
from domainrelaykit import DSN_ENV, SEAT


class DomainRelayShapeTests(unittest.TestCase):
    """The denomination and the path's shape, no server:
    the payload is a key in the domain form, and no
    polling stands anywhere in the module — the wait
    hangs on the channel or it does not hang at all."""

    def test_relay_payload_is_a_key_not_a_record(self):
        self.assertEqual(
            domainrelay.relay_payload(7, SEAT),
            f'{{"id":7,"key":"{SEAT}","table":"relay_entries"}}',
        )

    def test_channel_is_its_own(self):
        self.assertEqual(domainrelay.RELAY_CHANNEL, "gameright_relay")

    def test_the_relay_reads_its_home_from_the_domain_declaration(self):
        # GR #1837: the relay's DSN resolution reads a
        # deployment's declared domain database under
        # "domain" — never the journal key, in either
        # direction: a domain declaration names its home,
        # and a journal-keyed config names none here.
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest import mock

        from gameright.signal import commands
        from gameright.signal.setup import DSN_ENV

        def ctx_for(config):
            root = tempfile.mkdtemp()
            (Path(root) / "deployment.json").write_text(
                json.dumps(config), encoding="utf-8")
            return SimpleNamespace(
                args=SimpleNamespace(deployment=root, dsn=None))

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(DSN_ENV, None)
            # The discovery's standing places stand fenced
            # (GR #3076): an empty home and no declared
            # deployment place, so no env file on the
            # machine running the suite supplies a DSN —
            # this test's subject is the declaration's
            # precedence, and the discovery stands behind
            # every presence it could name.
            os.environ.pop("GAMERIGHT_SIGNAL_DEPLOYMENT", None)
            os.environ["HOME"] = tempfile.mkdtemp()
            self.assertEqual(
                commands._relay_dsn(ctx_for(
                    {"domain_init": True,
                     "domain": "postgres://example/domain"})),
                "postgres://example/domain")
            self.assertEqual(
                commands._relay_dsn(ctx_for(
                    {"journal": "postgres://example/journal"})),
                "")
            self.assertEqual(
                commands._relay_dsn(ctx_for(
                    {"domain_init": True,
                     "journal": "postgres://example/journal"})),
                "")

    def test_no_polling_and_no_outbound_reader(self):
        source = Path(domainrelay.__file__).read_text(encoding="utf-8")
        for forbidden in ("time.sleep", "subprocess", "urllib",
                          "github_live", "ghaccess"):
            self.assertNotIn(forbidden, source)
