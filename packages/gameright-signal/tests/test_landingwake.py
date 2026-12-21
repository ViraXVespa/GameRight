"""The landing wake delivers to an act successor (issue
#1519) and still delivers to an issue successor. The
count names which.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.conventions import parse_successor  # noqa: E402
from gameright.signal.landingwake import (  # noqa: E402
    DELIVERED_TO_ACT, DELIVERED_TO_ISSUE, landing_wake_count,
    landing_wake_delivery, successor_ref)

PR = 1505
MERGED = "2026-12-20T07:12:00Z"
PREDECESSOR = "GameRight#1505"
STAGING = "successor declaration"


def deliver(text, **over):
    successor = parse_successor(text)
    return landing_wake_delivery(
        pr=PR, merged_at=MERGED, predecessor=PREDECESSOR,
        successor=successor, staging_form=STAGING, **over)


class ActSuccessor(unittest.TestCase):
    def test_the_release_act_reaches_its_owner(self):
        text = ("Successor declaration (§4.2): the release act "
                "(owner: main), on-merge")
        successor = parse_successor(text)
        self.assertIsNone(successor_ref(successor))
        wake = deliver(text)
        self.assertIsNotNone(wake)
        self.assertEqual(wake["addressing"], DELIVERED_TO_ACT)
        self.assertEqual(wake["inbox"], "main")
        self.assertEqual(landing_wake_count(wake),
                         "landing-wake:delivered-to-act")
        self.assertEqual(wake["payload"], {
            "pr": PR,
            "merged_at": MERGED,
            "predecessor": PREDECESSOR,
            "successor": successor.target,
            "staging_form": STAGING,
        })

    def test_an_issue_successor_is_a_different_count(self):
        text = ("Successor declaration (§4.2): GR #1600 "
                "(owner: main), on-merge")
        wake = deliver(text, issue_holder="Grok Build")
        self.assertEqual(wake["addressing"], DELIVERED_TO_ISSUE)
        self.assertEqual(wake["inbox"], "Grok Build")
        self.assertEqual(landing_wake_count(wake),
                         "landing-wake:delivered-to-issue")
        self.assertTrue(wake["payload"]["successor"].startswith("GR #1600"))

    def test_silence_is_counted_as_none(self):
        for text in (
            "Successor declaration (§4.2): none",
            "Successor declaration (§4.2): the release act "
            "(owner: main), on-finish",
            "no declaration in this prose",
        ):
            wake = deliver(text)
            self.assertIsNone(wake, text)
            self.assertEqual(landing_wake_count(wake), "landing-wake:none")


if __name__ == "__main__":
    unittest.main()
