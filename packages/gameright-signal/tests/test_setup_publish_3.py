from __future__ import annotations
from setuppublishkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from fakejournalkit import FakeJournal  # noqa: E402


class SetupPublishDeclarationsTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_flag_receiver_is_the_deployments_declaration(self):
        # F3's cure, witnessed: flag signals route to the receiver the
        # deployment declared, not a shipped seat name.
        from gameright.signal.envelope import make_event
        from gameright.signal.router import Router

        journal = FakeJournal()
        router = Router(journal, flag_receiver="review-desk")
        journal.append(make_event(
            "flag.raised", occurred_at=1000.0, observed_at=1000.0, provenance="observed",
            source_key="flags:f-1:raised", source_record={"flag": "f-1"},
            ingress="flags", refs={"flag": "f-1", "subject": "the build", "principal_flag": True},
            summary="flag raised",
        ))
        signals = router.process_available(1000.0)
        assert [s.receiver for s in signals] == ["review-desk"]
        journal.close()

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
