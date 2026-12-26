from __future__ import annotations
from boardroutekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.boardroute import (  # noqa: E402
    BoardRouteRefused,
    plan_deliveries,
    route_board_event,
)
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402
from boardroutekit import DESKS, R, T0, ev
from test_boardroute_unheld import BoardRouteUnheld


class BoardRouteTests(unittest.TestCase, BoardRouteUnheld):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp = Path(self._tmpdir.name)
        self.journal = SqliteJournal(tmp / "journal.db")
        self.store = TypedStore(tmp / "journal.db")
        self.store.register_desk("GameRight", "chat-gr")
        self.store.register_desk("orchestrator", "chat-main")

    def tearDown(self):
        self.store.close()
        self.journal.close()
        self._tmpdir.cleanup()

    def rows(self, desk="GameRight"):
        return self.store.undelivered(desk)

    def hold(self, number, agent, at=T0):
        """An issue row, then the claim that references it
        — stood the only way a claim stands (GR #1729): a
        worker's start on the issue, appended to the
        journal this store shares its database with."""
        self.store.table_issue_row({
            "repo": R, "number": number, "title": f"issue {number}",
            "state": "open", "labels": [], "milestone": "",
            "updated_at": at, "body": "",
        })
        self.journal.append(make_event(
            "worker.started", occurred_at=at, observed_at=at,
            provenance="reported",
            source_key=f"fixture:start:{number}:{agent}",
            ingress="test", repo="GameRight", worker=agent,
            sub_contact="GameRight",
            refs={"issue_ref": f"GameRight#{number}"},
            summary=f"GameRight#{number} worker started"))

    def release(self, number, agent, at=T0 + 1):
        self.journal.append(make_event(
            "worker.finished", occurred_at=at, observed_at=at,
            provenance="reported",
            source_key=f"fixture:finish:{number}:{agent}",
            ingress="test", repo="GameRight", worker=agent,
            sub_contact="GameRight",
            refs={"issue_ref": f"GameRight#{number}"},
            summary=f"GameRight#{number} worker finished"))

    # -- the filing's specimens, in its own form ---------


    # -- held routing, unchanged --------------------------

    def test_a_comment_on_held_work_names_its_holder_and_no_default(self):
        self.hold(1172, "seat-a")
        event = ev("comment.created",
                   refs={"issue": 1172, "author": "ViraXVespa"},
                   source_key="github:comment:3")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(disposition, "row:comment")
        self.assertEqual(len(written), 1)
        row = self.rows()[0]
        self.assertEqual(row["refs"]["join"], "claims-derivation")
        self.assertEqual(row["refs"]["agent"], "seat-a")
        self.assertNotIn("routed", row["refs"])

    def test_a_released_claim_routes_by_the_default_again(self):
        self.hold(1172, "seat-a")
        self.release(1172, "seat-a")
        event = ev("comment.created", refs={"issue": 1172},
                   source_key="github:comment:4")
        route_board_event(self.store, event, desk_map=DESKS, at=T0)
        row = self.rows()[0]
        self.assertEqual(row["refs"]["join"], "no-holder-fallback")

    def test_a_prerequisite_landing_reaches_the_waiting_holder_and_the_default(self):
        self.hold(7, "seat-b")
        event = ev("issue.closed", refs={"issue": 42},
                   source_key="fixture:closed")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0,
            dependents=lambda repo, n: [7, 8])
        self.assertEqual(disposition, "row:prerequisite")
        self.assertEqual(len(written), 2)
        by_ref = {r["refs"]["issue_ref"]: r for r in self.rows()}
        held = by_ref["GameRight#7"]
        self.assertEqual(held["kind"], "board.prerequisite")
        self.assertEqual(held["refs"]["join"], "claims-derivation")
        self.assertEqual(held["refs"]["agent"], "seat-b")
        defaulted = by_ref["GameRight#8"]
        self.assertEqual(defaulted["refs"]["join"], "no-holder-fallback")
        self.assertEqual(defaulted["refs"]["prerequisite"], "GameRight#42")

    def test_a_merge_on_claimed_work_reaches_the_holder_and_the_orchestrator(self):
        self.hold(9, "seat-c")
        event = ev("pr.merged", refs={"pr": 55}, source_key="fixture:merged")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0,
            pr_refs=lambda repo, n: ["GameRight#9"])
        self.assertEqual(disposition, "row:pr")
        self.assertEqual(len(written), 2)
        holder_rows = self.rows("GameRight")
        self.assertEqual(len(holder_rows), 1)
        self.assertEqual(holder_rows[0]["refs"]["agent"], "seat-c")
        self.assertEqual(holder_rows[0]["refs"]["join"], "claims-derivation")
        orch_rows = self.rows("orchestrator")
        self.assertEqual(len(orch_rows), 1)
        self.assertEqual(orch_rows[0]["refs"]["join"], "type-case")


    # -- the events that plan nothing ---------------------


    # -- the guarantee ------------------------------------

    def test_an_empty_desk_derivation_refuses_and_writes_no_row(self):
        broken = {"GameRight": ""}
        event = ev("comment.created", refs={"issue": 1586},
                   source_key="github:comment:5")
        with self.assertRaises(BoardRouteRefused) as caught:
            plan_deliveries(self.store, event, desk_map=broken)
        self.assertIn("empty desk", str(caught.exception))
        self.assertIn("GameRight#1586", str(caught.exception))
        with self.assertRaises(BoardRouteRefused):
            route_board_event(self.store, event, desk_map=broken, at=T0)
        self.assertEqual(self.store.undelivered(), [])

    def test_a_repo_the_map_does_not_name_stands_with_the_orchestrator(self):
        event = ev("comment.created", repo="ViraXVespa/SomeRepo",
                   refs={"issue": 3}, source_key="github:comment:6")
        written, _ = route_board_event(
            self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(len(written), 1)
        rows = self.rows("orchestrator")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["refs"]["join"], "no-holder-fallback")

    def test_a_reroute_of_the_same_event_writes_no_second_row(self):
        event = ev("comment.created", refs={"issue": 1586},
                   source_key="github:comment:7")
        first, _ = route_board_event(self.store, event, desk_map=DESKS, at=T0)
        second, _ = route_board_event(self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(len(self.rows()), 1)
