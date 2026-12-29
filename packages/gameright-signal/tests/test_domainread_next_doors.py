from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread  # noqa: E402
from gameright.signal.publish.page_shape import (  # noqa: E402
    project_public_state)


class DomainReadDoorsShapeTests(unittest.TestCase):
    """The axis's shape, no server (GR #2011): the
    standing doors view stands among the panel views,
    and the composition reads its panel — the axis is
    a member of the served state in the standing
    form, not a read beside it."""

    def test_the_axis_view_stands_among_the_panel_views(self):
        self.assertIn("doors", domainread.PANEL_NAMES)
        self.assertIn(
            "CREATE OR REPLACE VIEW standing_doors",
            "\n".join(domainread.READ_STATEMENTS))

    def test_the_composition_reads_the_doors_panel(self):
        self.assertIn(
            "FROM presentation_doors v",
            domainread.STANDING_STATE_VIEW)
        self.assertIn("'doors'", domainread.STANDING_STATE_VIEW)


class DomainReadPostgres_part15:
    def test_the_axis_stands_in_the_composed_state(self):
        # GR #2011: the fixtures stand a desk, its
        # seat, an assignment naming the door
        # signal.page with a seat cap of two, and the
        # seat's open Job at that door. The seat's
        # lifecycle states the door — its row carries
        # it, as the writer's fold writes it — and a
        # second seat stands parked at the same door.
        # The axis composes from that record alone.
        refresher = self._refresher()
        db = self.db
        db.execute(
            "UPDATE workers SET door = 'signal.page' WHERE id = %s",
            (self.seat,))
        parked = db.execute(
            "INSERT INTO workers (name, kind, parent_id, door)"
            " VALUES ('gr-parked-at-door', 'seat', %s, 'signal.page')"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        entry = db.execute(
            "INSERT INTO relay_entries (from_worker_id,"
            " target_worker_id, message) VALUES (%s, %s, 'which way?')"
            " RETURNING id",
            (parked, self.desk),
        ).fetchone()[0]
        db.execute(
            "UPDATE workers SET direction_relay_id = %s WHERE id = %s",
            (entry, parked))
        db.commit()

        # The current set carries the stated door on
        # the worker's own row.
        row = db.execute(
            "SELECT door FROM standing_current_workers"
            " WHERE name = 'gr-1767-read-seat'").fetchone()
        self.assertEqual(row, ("signal.page",))

        # The axis: one row for the door in its
        # desk's band — both seats standing at it, the
        # parked one named, the open Job's reference
        # waiting at it, the assignment's cap carried.
        # GR #2617: the axis stands on the prepared
        # workers panel — the refresh stands the
        # generation the axis reads, and its panel
        # carries the row, as the composed state's
        # own read below stands on it.
        domainread.refresh_presentation(refresher.db)
        axis = [
            (row["door"], row["desk_name"], row["workers"],
             row["parked"], row["jobs"], row["seat_cap"])
            for row in domainread.read_panel(db, "doors")
        ]
        self.assertEqual(len(axis), 1)
        door, desk_name, workers, parked_names, jobs, seat_cap = axis[0]
        self.assertEqual((door, desk_name), ("signal.page", "GameRight"))
        self.assertEqual(
            set(workers), {"gr-1767-read-seat", "gr-parked-at-door"})
        self.assertEqual(parked_names, ["gr-parked-at-door"])
        self.assertEqual(jobs, ["ViraXVespa/GameRight#1767"])
        self.assertEqual(seat_cap, 2)

        # A door no standing lifecycle states stands
        # nowhere in the axis: there is no derived
        # door.
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap)"
            " VALUES (%s, 'GameRight', %s, 'signal.unclaimed', 3)",
            (self.desk, self.repo))
        db.commit()
        self.assertEqual(
            db.execute(
                "SELECT count(*) FROM presentation_doors"
                " WHERE door = 'signal.unclaimed'").fetchone()[0],
            0)

        # The composed state carries the axis as its
        # doors member, and the worker rows carry
        # their stated doors.
        self._await_refresh(refresher)
        drawn = domainread.read_state(db)
        doors = drawn["state"]["doors"]
        self.assertEqual(len(doors), 1)
        self.assertEqual(doors[0]["door"], "signal.page")
        self.assertEqual(doors[0]["desk_name"], "GameRight")
        self.assertEqual(doors[0]["seat_cap"], 2)
        by_name = {w["name"]: w for w in drawn["state"]["workers"]}
        self.assertEqual(
            by_name["gr-1767-read-seat"]["door"], "signal.page")
        panel = domainread.read_panel(db, "doors")
        self.assertEqual([r["door"] for r in panel], ["signal.page"])

        # The public projection — the page's own read
        # of the state — carries the member and the
        # field through its whitelist.
        public = project_public_state({
            "state": drawn["state"],
            "presentation": drawn["presentation"]})
        self.assertEqual(len(public["state"]["doors"]), 1)
        self.assertEqual(
            public["state"]["doors"][0]["jobs"],
            ["ViraXVespa/GameRight#1767"])
        public_workers = {
            w["name"]: w for w in public["state"]["workers"]}
        self.assertEqual(
            public_workers["gr-1767-read-seat"]["door"], "signal.page")
