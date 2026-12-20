"""Routing as a query (GR #1565): the router's claim
movements write through to the typed store's claims table in
the act, and the routing question — who holds this issue —
is one query over that table, read by any reader.

The specimen drives the router over a fixture board whose
issue carries a complete §4.1 claim record: the take stands
in the store when the router processes the claim event, the
release clears it, and route_query reads both states.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.router import Router, route_query  # noqa: E402
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0

CLAIM_BODY = (
    "Claimant: seat-one\n"
    "Expected next movement: the landing record on the face\n"
    "By when: 2027-01-01 00:00 UTC"
)


def claim_event(kind: str, at: float):
    return make_event(
        kind, occurred_at=at, observed_at=at, provenance="observed",
        source_key=f"test:{kind}:{at}", ingress="test", repo=R,
        refs={"issue": 7}, summary=f"{R}#7 {kind}",
    )


class RouterStoreTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp = Path(self._tmpdir.name)
        self.journal = SqliteJournal(tmp / "journal.db")
        self.store = TypedStore(tmp / "journal.db")
        gh = FixtureGitHub(now=T0)
        gh.add_issue(IssueRecord(
            repo=R, number=7, title="held work", state="open",
            comments=(CommentRecord(id="c1", author="ViraXVespa",
                                    body=CLAIM_BODY,
                                    created_at=T0, updated_at=T0),),
        ))
        self.router = Router(self.journal, github=gh, store=self.store)

    def tearDown(self):
        self.store.close()
        self.journal.close()
        self._tmpdir.cleanup()

    def test_a_take_writes_through_and_a_release_clears_it(self):
        self.journal.append(claim_event("claim.taken", T0))
        self.router.process_available(T0)
        self.assertEqual(self.store.holders(R, 7), ["seat-one"])
        answer = route_query(self.store, R, 7)
        self.assertTrue(answer["claimed"])
        self.assertEqual(answer["holders"], ["seat-one"])

        self.journal.append(claim_event("claim.released", T0 + 60))
        self.router.process_available(T0 + 60)
        self.assertEqual(self.store.holders(R, 7), [])
        self.assertFalse(route_query(self.store, R, 7)["claimed"])

    def test_a_router_without_a_store_routes_as_it_always_has(self):
        router = Router(self.journal, github=None)
        self.journal.append(claim_event("claim.taken", T0))
        signals = router.process_available(T0)
        # No store bound: nothing raises, the standing
        # in-memory form carries the movement.
        self.assertIsInstance(signals, list)


if __name__ == "__main__":
    unittest.main()
