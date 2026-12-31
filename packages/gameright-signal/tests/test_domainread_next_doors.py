from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread  # noqa: E402


class DomainReadDoorsShapeTests(unittest.TestCase):
    """The axis's shape, no server (GR #2011): the
    standing doors view stands among the panel
    views, and the axis stands in its panel — read
    live from the view since Step 6e (GR #2993),
    no composition carrying it and no doors member
    among the page's bindings."""

    def test_the_axis_view_stands_among_the_panel_views(self):
        self.assertIn("doors", domainread.PANEL_NAMES)
        self.assertIn(
            "CREATE OR REPLACE VIEW standing_doors",
            "\n".join(domainread.READ_STATEMENTS))

    def test_the_axis_stands_in_its_panel(self):
        entry = next(
            (source, key)
            for name, source, key in domainread.PANELS
            if name == "presentation_doors")
        self.assertEqual(entry[0], "standing_doors")
        self.assertFalse(hasattr(domainread, "STANDING_STATE_VIEW"))
        self.assertFalse(hasattr(domainread, "read_state"))


class DomainReadPostgres_part15:
    def test_the_axis_stands_in_its_panel(self):
        # GR #2011: the fixtures stand a desk, its
        # seat, an assignment naming the door
        # signal.page with a seat cap of two, and the
        # seat's open Job at that door. The seat's
        # lifecycle states the door — its row carries
        # it, as the writer's fold writes it — and a
        # second seat stands parked at the same door.
        # The axis derives from that record alone.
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
        # GR #2617's ground in Step 6e's form: the
        # axis stands on the current set, read live —
        # its panel carries the row at the asking.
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
                "SELECT count(*) FROM standing_doors"
                " WHERE door = 'signal.unclaimed'").fetchone()[0],
            0)

        # The panel carries the axis whole on the
        # second read as on the first, and the worker
        # rows carry their stated doors in it.
        panel = domainread.read_panel(db, "doors")
        self.assertEqual([r["door"] for r in panel], ["signal.page"])
        self.assertEqual(panel[0]["desk_name"], "GameRight")
        self.assertEqual(panel[0]["seat_cap"], 2)
        workers = domainread.read_panel(db, "workers")
        by_name = {w["name"]: w for w in workers}
        self.assertEqual(
            by_name["gr-1767-read-seat"]["door"], "signal.page")

        # The page's binding read (GR #2776) carries
        # the worker rows with their stated doors —
        # the scene binding's columns name the field —
        # and no doors member stands among the
        # bindings: the page draws no door axis, so
        # no view carries it to the page.
        page = domainread.read_page_state(db)
        page_workers = {
            w["name"]: w for w in page["state"]["workers"]}
        self.assertEqual(
            page_workers["gr-1767-read-seat"]["door"], "signal.page")
        self.assertNotIn("doors", page["state"])
