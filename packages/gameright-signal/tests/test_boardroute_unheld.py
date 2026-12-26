from __future__ import annotations
from boardroutekit import *  # noqa: F401,F403
import unittest
from gameright.signal.boardroute import (  # noqa: E402
    BoardRouteRefused,
    plan_deliveries,
    route_board_event,
)
from boardroutekit import DESKS, T0, ev


class BoardRouteUnheld:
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


if __name__ == "__main__":
    unittest.main()
