from __future__ import annotations
from setuppublishkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path


class SetupPublishDeclarationsTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_display_tz_is_the_deployments_declaration(self):
        # F7's cure, witnessed: rendered times read in the configured
        # zone — UTC undeclared, the deployment's zone once configured.
        from gameright.signal.envelope import configure_display_tz, format_ts

        try:
            configure_display_tz("UTC")
            assert format_ts(0.0).endswith("UTC")
            configure_display_tz("America/Chicago")
            assert format_ts(0.0).endswith("CST")
        finally:
            configure_display_tz("UTC")
