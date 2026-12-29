"""The boundary conversion registry (GR #1565): conversion
is a library at the boundary. Every intake path converts
through the registry — the serve's webhook door and the
adapter's poll alike.

The specimens: the registry's conversion of an issue diff
and of a webhook delivery is the standing derivation's own
output, event for event. (The boundary's tabling specimens
— a poll read tabling its records into the typed store, a
webhook delivery tabling its issue — retired with the
typed store itself, GR #2699: the store the tabling acts
wrote to is gone, and no live construction hands the
adapter a store.)"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.convert import convert, kinds  # noqa: E402
from gameright.signal.github_webhook import events_from_webhook  # noqa: E402
from gameright.signal.githubadapter import AdapterConfig, _issue_poll_events  # noqa: E402
from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0
CONFIG = AdapterConfig(repos=(R,))


def keys(events) -> list[str]:
    return [e.dedupe_key for e in events]


class RegistryTests(unittest.TestCase):
    def test_the_standing_kinds_stand_registered(self):
        for kind in ("github.webhook", "github.issue", "github.pr", "github.comment"):
            self.assertIn(kind, kinds())

    def test_an_unregistered_kind_is_refused_in_plain_words(self):
        with self.assertRaises(ValueError) as ctx:
            convert("github.nope")
        self.assertIn("no converter stands registered", str(ctx.exception))

    def test_issue_diff_conversion_is_the_derivations_own(self):
        old = IssueRecord(repo=R, number=5, title="t", state="open").record_dict()
        new = IssueRecord(repo=R, number=5, title="t", state="closed",
                          closed_at=T0).record_dict()
        via_registry = convert("github.issue", CONFIG, R, old, new, T0)
        direct = _issue_poll_events(CONFIG, R, old, new, T0)
        self.assertEqual(keys(via_registry), keys(direct))
        self.assertEqual([e.type for e in via_registry], ["issue.closed"])

    def test_webhook_conversion_is_the_derivations_own(self):
        payload = {
            "repository": {"full_name": R},
            "action": "opened",
            "issue": {"number": 6, "title": "opened by webhook", "state": "open",
                      "labels": [], "created_at": "2026-12-20T00:00:00Z",
                      "updated_at": "2026-12-20T00:00:00Z", "milestone": None},
        }
        via_registry = convert("github.webhook", CONFIG, "issues", payload,
                               observed_at=T0)
        direct = events_from_webhook(CONFIG, "issues", payload, observed_at=T0)
        self.assertEqual(keys(via_registry), keys(direct))
        self.assertEqual([e.type for e in via_registry], ["issue.opened"])


if __name__ == "__main__":
    unittest.main()
