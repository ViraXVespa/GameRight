from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part12:
    def test_the_composed_document_table_does_not_stand(self):
        # GR #2776: the maintained projection's table
        # stands retired — the read layer's apply drops
        # it where a layer still carries it, and no
        # public document answers from a store: the
        # page's state is the bindings' read.
        row = self.db.execute(
            "SELECT to_regclass('presentation_public_state')"
        ).fetchone()
        self.assertIsNone(row[0])
        self.assertFalse(hasattr(domainread, "read_public_state"))
        self.assertFalse(hasattr(domainread, "store_public_state"))

    def test_the_page_state_reads_the_bindings_in_their_shapes(self):
        # The page's state, read from the bindings
        # (GR #2776): each member the rows of the view
        # its picture binds, in the view's own shape —
        # the binding's columns named, no panel field
        # the picture does not read, and the standing
        # generation beside them.
        page = domainread.read_page_state(self.db)
        state = page["state"]
        self.assertEqual(set(state), {
            "workers", "issues", "pull_requests", "flag_stops",
            "triggers", "queue", "work_records", "conditions",
            "condition_kinds", "corrections", "correction_kinds",
            "figures", "extents", "flow",
            "enrolments", "surface_activity", "presence",
            "notices",
        })
        # The presence binding (GR #3018): the record's
        # owner, from the repositories' own owner login,
        # with the newest principal act the wake record
        # carries — the fixture stands none, so the act
        # fields stand empty and the row states its
        # source: a last known place is the record's to
        # state or to leave unstated, never the page's
        # to invent.
        self.assertEqual(len(state["presence"]), 1)
        self.assertEqual(state["presence"][0]["user"],
                         "ViraXVespa")
        self.assertEqual(state["presence"][0]["source"], "wake")
        self.assertIsNone(state["presence"][0]["last_act"])
        self.assertIsInstance(page["presentation"]["generation"], str)
        self.assertEqual(
            {w["name"] for w in state["workers"]},
            {"GameRight", "gr-1767-read-seat"})
        self.assertEqual(set(state["workers"][0]), {
            "id", "name", "kind", "standing", "parent_id",
            "desk_name", "current_item", "last_movement", "stale",
            "stale_since", "quiet_kind", "quiet_object", "door",
            "assignment_steps", "assignment_routing",
        })
        self.assertEqual(
            {i["number"] for i in state["issues"]},
            {1767, 1950, 1951})
        for row in state["issues"]:
            self.assertEqual(set(row), {
                "id", "repo_owner", "repo_name", "number", "title",
                "state", "milestone", "is_claimed", "claimed_by",
                "claimed_by_name", "claimed_by_desk_name",
                "claimed_at",
            })
        self.assertEqual(
            [p["number"] for p in state["pull_requests"]], [1771])
        # The extent states the standing classes once
        # (GR #3016): the fixture's seat stands under
        # an open flag stop, so the working class is
        # empty and the seat counts as stopped, the
        # desk as a desk — not two workers standing.
        self.assertEqual(
            state["extents"],
            {"workers": 0, "desks": 1, "stopped": 1})
        self.assertEqual(len(state["flag_stops"]), 1)
        self.assertEqual(state["flag_stops"][0]["species"], "approval")
        self.assertEqual(len(state["work_records"]), 1)
        self.assertEqual(state["work_records"][0]["number"], 1771)
        self.assertEqual(
            [t["name"] for t in state["triggers"]], ["size-sweep"])
        kinds = {k["condition"] for k in state["condition_kinds"]}
        self.assertTrue(
            all(c["condition"] in kinds for c in state["conditions"]))

    def test_the_bindings_bound_the_page_answer(self):
        # The cap's specimen (GR #2776): a layer whose
        # finished work and closed issues stand in the
        # thousands reads a page answer whose bounded
        # members stand at their bounds — the completed
        # window at a hundred, the Board's member at
        # its open population — and the whole answer
        # under the Author's 500 KB ceiling.
        import json

        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " door, started_at, finished_at, outcome)"
            " SELECT %s, %s, 'GameRight', 'signal.page',"
            " '2026-12-22T08:00:00Z', '2026-12-22T09:00:00Z',"
            " 'finished' FROM generate_series(1, 3000)",
            (self.seat, self.issue))
        self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " SELECT %s, 100000 + n, 'a closed row', 'closed'"
            " FROM generate_series(1, 3000) AS n",
            (self.repo,))
        self.db.commit()
        page = domainread.read_page_state(self.db)
        self.assertEqual(len(page["state"]["work_records"]), 100)
        self.assertEqual(len(page["state"]["issues"]), 3)
        self.assertLess(
            len(json.dumps(page, default=str).encode("utf-8")),
            500_000)

    def test_the_read_layer_still_stands_after_the_bindings(self):
        report = domainread.apply_read_layer(self.db)
        self.assertTrue(report["standing"])
        row = self.db.execute(
            "SELECT to_regclass('presentation_public_state')"
        ).fetchone()
        self.assertIsNone(row[0])

    def test_no_layer_marks_record_stands_before_a_derivation(self):
        # GR #2580: the layer's marks record is the
        # derivation's to write — a layer no derivation
        # has written reads as no record, never as an
        # empty one.
        row = self.db.execute(
            "SELECT to_regclass('presentation_privacy_marks')"
        ).fetchone()
        self.assertEqual(row[0], "presentation_privacy_marks")
        self.assertIsNone(domainread.read_layer_marks(self.db))

    def test_the_layer_marks_record_round_trips_and_replaces_whole(self):
        # Every repo the derivation read stands on the
        # record, in the marks file's own form; a later
        # derivation replaces the record whole — a repo
        # made public leaves the marked set, and a repo
        # no longer read leaves the record.
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        marks, read_at = domainread.read_layer_marks(self.db)
        self.assertEqual(read_at, 1000.0)
        self.assertTrue(marks.marks_repo("ViraXVespa/isekai-time"))
        self.assertFalse(marks.marks_repo("ViraXVespa/GameRight"))
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": False,
        }, read_at=2000.0)
        self.db.commit()
        marks, read_at = domainread.read_layer_marks(self.db)
        self.assertEqual(read_at, 2000.0)
        self.assertFalse(marks)
        count = self.db.execute(
            "SELECT count(*) FROM presentation_privacy_marks"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_an_all_public_derivation_leaves_a_standing_record(self):
        # The record stands with empty marks — the form
        # that tells a derived layer from an underived
        # one at the composer's refusal seam.
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
        }, read_at=3000.0)
        self.db.commit()
        standing = domainread.read_layer_marks(self.db)
        self.assertIsNotNone(standing)
        marks, read_at = standing
        self.assertFalse(marks)
        self.assertEqual(read_at, 3000.0)
