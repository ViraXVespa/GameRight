"""The board-event router's recipient derivation, in the
store form (GR #1598): the holder join as a query over
the journal's claim derivation (GR #1729), the
owning-desk default for unheld issues, and the
empty-recipient refusal at the derivation's boundary.

The specimens run the derivation end to end over a typed
store on a fixture journal database — board event in,
delivery row written, read back from the store — in the
planted-corpus form of the landed router's own suite,
whose routing outcomes these specimens hold unchanged:
the held rows name their holder and carry no default
mark; the unheld rows address the owning desk and read
as defaulted in their refs.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.boardroute import (  # noqa: E402
    BoardRouteRefused,
    plan_deliveries,
    route_board_event,
)
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
DESKS = {"GameRight": "GameRight", "DepthDriver": "DepthDriver",
         "WhatDwellsBelow": "WhatDwellsBelow"}
T0 = 2_000_000.0


def ev(kind, repo=R, refs=None, source_key="", summary=""):
    return {"type": kind, "repo": repo, "refs": refs or {},
            "source_key": source_key or f"fixture:{kind}",
            "event_id": f"eid-{kind}-{refs.get('issue', refs.get('pr', ''))}"
            if refs else f"eid-{kind}",
            "summary": summary or f"{repo} fixture {kind}",
            "occurred_at": T0}


class BoardRouteTests(unittest.TestCase):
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

    def test_an_author_comment_on_an_unheld_issue_reaches_the_owning_desk(self):
        # The #1586 specimen's shape: the Author comments on
        # an open issue no worker holds.
        event = ev("comment.created",
                   refs={"issue": 1586, "author": "ViraXVespa",
                         "url": "https://example.invalid/c1"},
                   source_key="github:comment:1",
                   summary="ViraXVespa/GameRight#1586: comment by ViraXVespa")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(disposition, "row:comment")
        self.assertEqual(len(written), 1)
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["desk"], "GameRight")
        self.assertEqual(rows[0]["chat_id"], "chat-gr")
        self.assertEqual(rows[0]["kind"], "board.comment")
        # The row reads as defaulted, in its own refs.
        self.assertEqual(rows[0]["refs"]["join"], "no-holder-fallback")
        self.assertEqual(rows[0]["refs"]["routed"], "no-holder")
        self.assertEqual(rows[0]["refs"]["author"], "ViraXVespa")

    def test_a_staging_comment_on_an_unheld_issue_reaches_the_owning_desk(self):
        # The #1595 specimen's shape: a staging record posted
        # as a comment on an unheld issue sat waking nobody.
        event = ev("comment.created",
                   refs={"issue": 1595, "author": "ViraXVespa",
                         "url": "https://example.invalid/c2"},
                   source_key="github:comment:2",
                   summary="ViraXVespa/GameRight#1595: comment by ViraXVespa")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(disposition, "row:comment")
        self.assertEqual(len(written), 1)
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["refs"]["issue_ref"], "GameRight#1595")
        self.assertEqual(rows[0]["refs"]["join"], "no-holder-fallback")

    def test_a_label_move_on_an_unheld_issue_defaults_the_same_way(self):
        event = ev("gate.changed",
                   refs={"issue": 1586, "label": "waiting-external",
                         "change": "set"},
                   source_key="fixture:gate")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(disposition, "row:label")
        self.assertEqual(len(written), 1)
        row = self.rows()[0]
        self.assertEqual(row["kind"], "board.state")
        self.assertEqual(row["refs"]["join"], "no-holder-fallback")
        self.assertEqual(row["refs"]["label"], "waiting-external")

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

    def test_a_merge_on_unheld_work_defaults_to_the_owning_desk(self):
        event = ev("pr.merged", refs={"pr": 56}, source_key="fixture:merged2")
        written, _ = route_board_event(
            self.store, event, desk_map=DESKS, at=T0,
            pr_refs=lambda repo, n: ["GameRight#10"])
        self.assertEqual(len(written), 1)
        row = self.rows()[0]
        self.assertEqual(row["refs"]["routed"], "no-holder")
        self.assertEqual(row["refs"]["join"], "no-holder-fallback")
        self.assertEqual(self.rows("orchestrator"), [])

    def test_a_pr_event_goes_to_the_owning_desk(self):
        event = ev("pr.updated", refs={"pr": 57}, source_key="fixture:pr")
        written, disposition = route_board_event(
            self.store, event, desk_map=DESKS, at=T0)
        self.assertEqual(disposition, "row:pr")
        self.assertEqual(len(written), 1)
        self.assertEqual(self.rows()[0]["kind"], "board.pr")

    # -- the events that plan nothing ---------------------

    def test_a_claim_form_comment_and_its_principal_twin_plan_nothing(self):
        claim_event = ev("comment.created", refs={"issue": 1172},
                         source_key="github:comment:9:claim.taken")
        written, disposition = route_board_event(
            self.store, claim_event, desk_map=DESKS, at=T0,
            claim_comment_keys={"github:comment:9:claim.taken"})
        self.assertEqual((written, disposition), ([], "claim-form"))
        twin = ev("principal.commented", refs={"issue": 1172},
                  source_key="github:comment:9")
        written, disposition = route_board_event(
            self.store, twin, desk_map=DESKS, at=T0)
        self.assertEqual((written, disposition), ([], "deduped"))
        self.assertEqual(self.rows(), [])

    def test_an_event_matching_no_row_is_counted_not_delivered(self):
        written, disposition = route_board_event(
            self.store, ev("worker.started"), desk_map=DESKS, at=T0)
        self.assertEqual((written, disposition), ([], "no-row"))
        self.assertEqual(self.rows(), [])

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


if __name__ == "__main__":
    unittest.main()
