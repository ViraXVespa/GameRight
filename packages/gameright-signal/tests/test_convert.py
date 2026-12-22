"""The boundary conversion registry (GR #1565): conversion
is a library at the boundary. Every intake path converts
through the registry — the serve's webhook door and the
adapter's poll alike — and the boundary tables what it read
into the typed store in the same act.

The specimens: the registry's conversion of an issue diff
and of a webhook delivery is the standing derivation's own
output, event for event; a poll read tables its records
whole (rows and claim standing); a webhook delivery tables
its issue object and folds its comment's claim.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.convert import (  # noqa: E402
    convert, kinds, table_boundary, table_webhook_payload,
)
from gameright.signal.github_webhook import events_from_webhook  # noqa: E402
from gameright.signal.githubadapter import AdapterConfig, _issue_poll_events  # noqa: E402
from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402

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


class BoundaryTablingTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = TypedStore(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.store.close()
        self._tmpdir.cleanup()

    def test_a_poll_read_tables_its_records_whole(self):
        rec = IssueRecord(
            repo=R, number=8, title="tabled", state="open",
            labels=("blocked",),
            comments=(CommentRecord(
                id="c1", author="ViraXVespa",
                body="/claim\nAgent: seat-three\nDate: 2026-12-20",
                created_at=T0, updated_at=T0),),
        ).record_dict()
        table_boundary(self.store, repo=R, issue_records=[rec])
        got = self.store.issue_record(R, 8)
        self.assertEqual(got.title, "tabled")
        self.assertIn("blocked", got.labels)
        # The record's claim comment tables no claim
        # (GR #1729): claim standing is the journal's
        # derivation, never a fold of board text at the
        # boundary.
        self.assertEqual(self.store.holders(R, 8), [])

    def test_a_webhook_delivery_tables_its_issue_and_not_its_comments_claim(self):
        payload = {
            "repository": {"full_name": R},
            "action": "created",
            "issue": {"number": 9, "title": "from a delivery", "state": "open",
                      "labels": [{"name": "priority:high"}],
                      "created_at": "2026-12-20T00:00:00Z",
                      "updated_at": "2026-12-20T01:00:00Z", "milestone": None},
            "comment": {"body": "/claim\nAgent: seat-four\nDate: 2026-12-20",
                        "user": {"login": "ViraXVespa"},
                        "created_at": "2026-12-20T01:00:00Z"},
        }
        table_webhook_payload(self.store, "issue_comment", payload)
        got = self.store.issue_record(R, 9)
        self.assertEqual(got.title, "from a delivery")
        self.assertIn("priority:high", got.labels)
        # The delivery's claim comment tables nothing
        # (GR #1729): the claim the comment derives stands
        # in the journal as its claim event, and the
        # derivation — not this boundary — is its record.
        self.assertEqual(self.store.holders(R, 9), [])

    def test_a_delivery_carrying_no_board_facts_tables_nothing(self):
        payload = {"repository": {"full_name": R}, "action": "completed",
                   "check_run": {"name": "tests"}}
        table_webhook_payload(self.store, "check_run", payload)
        self.assertTrue(self.store.issues_table_empty(R))
        self.assertEqual(self.store.standing_claims(), [])


if __name__ == "__main__":
    unittest.main()
