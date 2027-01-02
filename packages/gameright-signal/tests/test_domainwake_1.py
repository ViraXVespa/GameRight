from __future__ import annotations
from domainwakekit import *  # noqa: F401,F403
import unittest
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainwakekit import REPO


class DomainWakeShapeTests(unittest.TestCase):
    """The surface's stated forms, no server."""

    def test_payload_is_a_key_not_a_record(self):
        self.assertEqual(
            domainwake.wake_payload(7, f"{REPO}#1855"),
            '{"id":7,"key":"ViraXVespa/GameRight#1855",'
            '"table":"wake_entries"}',
        )

    def test_channel_and_classes_are_the_stated_set(self):
        self.assertEqual(domainwake.WAKE_CHANNEL, "gameright_wake")
        self.assertEqual(
            set(domainwake.KINDS),
            {"blocker-card", "outside-pr", "worker-stopped",
             "seat-unrefilled", "grouping-discharged",
             "standing-condition", "principal-comment",
             "claim-refused", "divergence"},
        )
