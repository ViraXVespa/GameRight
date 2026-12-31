from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadPostgres_part4:
    def test_a_write_stands_in_the_read_at_the_asking(self):
        # Since Step 6e (GR #2993) no refresh stands
        # between a write and its read: the read at
        # the asking carries the write, and the
        # generation — the layer's latest movement
        # moment — advances with it.
        from datetime import datetime

        before = domainread.read_page_state(self.db)
        generation = before["presentation"]["generation"]
        self.assertIsNotNone(generation)
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-new-seat', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        after = domainread.read_page_state(self.db)
        advanced = after["presentation"]["generation"]
        self.assertEqual(advanced, domainread.read_generation(self.db))
        self.assertGreater(
            datetime.fromisoformat(advanced),
            datetime.fromisoformat(generation))
        names = [w["name"] for w in after["state"]["workers"]]
        self.assertIn("gr-new-seat", names)

    def test_worker_rows_carry_the_last_movement_stamp(self):
        # GR #1891: the seat's last movement stands on
        # its row beside the stale flag, on every row —
        # the flag's basis, stated, so a consumer prices
        # the quiet as a duration from the stamp and
        # never as a verdict standing alone. The aged
        # seat's stamp is its Job's start (its newest
        # trace); its stale_since is that same stamp,
        # named as the flag's moment; a live seat's
        # stamp stands recent beside its unaged flag.
        db = self.db
        aged = "tstzrange(now() - interval '3 hours', NULL, '[)')"
        quiet = db.execute(
            "INSERT INTO workers (name, kind, parent_id, sys_period)"
            " VALUES ('gr-quiet-seat', 'seat', %s, " + aged + ")"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        job_start = db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " started_at) VALUES (%s, %s, 'GameRight',"
            " now() - interval '3 hours') RETURNING started_at",
            (quiet, self.issue),
        ).fetchone()[0]
        db.commit()
        rows = {
            w[0]: w for w in db.execute(
                "SELECT name, stale, stale_since, last_movement"
                " FROM standing_workers").fetchall()
        }
        self.assertTrue(rows["gr-quiet-seat"][1])
        self.assertEqual(rows["gr-quiet-seat"][3], job_start)
        self.assertEqual(rows["gr-quiet-seat"][2],
                         rows["gr-quiet-seat"][3])
        self.assertFalse(rows["gr-1767-read-seat"][1])
        self.assertIsNotNone(rows["gr-1767-read-seat"][3])
        # The stamp carries through the reads: the
        # panel's row states it under the same name.
        # The page's scene member carries the fixture
        # seat's stamp — the quiet seat itself stands
        # outside the scene, its stale flag the
        # binding's exclusion, so its stamp is the
        # panel's to state.
        panel = {w["name"]: w for w in
                 domainread.read_panel(self.db, "workers")}
        self.assertEqual(panel["gr-quiet-seat"]["last_movement"],
                         job_start)
        drawn = domainread.read_page_state(self.db)
        member = {w["name"]: w for w in drawn["state"]["workers"]}
        self.assertNotIn("gr-quiet-seat", member)
        self.assertIn("last_movement", member["gr-1767-read-seat"])
        self.assertIsNotNone(member["gr-1767-read-seat"]["last_movement"])

    def test_a_reapplication_keeps_the_read_live_whole(self):
        # The deferred refresh's retirement form
        # (GR #1891's class, Step 6e): no cycle stands
        # to defer — the read is live — and a view
        # lost under the layer is the re-application's
        # terrain: the apply re-stands it and its
        # dependents, and the read stands whole again
        # over the writes the loss spanned.
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-deferred-seat', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        # The cascade stands in the drop: the current
        # set's dependents — the scene, the extent,
        # the doors axis, the conditions — stand on
        # it, so its loss takes them with it.
        self.db.execute(
            "DROP VIEW standing_current_workers CASCADE")
        self.db.commit()
        domainread.apply_read_layer(self.db)
        panel = domainread.read_panel(self.db, "workers")
        self.assertIn(
            "gr-deferred-seat", {w["name"] for w in panel})
        drawn = domainread.read_page_state(self.db)
        self.assertEqual(
            set(drawn["state"]),
            {"workers", "issues", "pull_requests",
             "flag_stops", "triggers", "queue",
             "work_records", "conditions", "condition_kinds",
             "corrections", "correction_kinds", "figures",
             "flow", "enrolments", "surface_activity",
             "extents"})

    def test_a_draw_reads_live_no_refresh_stands_between(self):
        # The draw reads the layer as it stands at the
        # asking: a write committed a moment before
        # stands in the draw, no refresh between them.
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-unrefreshed', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        drawn = domainread.read_page_state(self.db)
        names = [w["name"] for w in drawn["state"]["workers"]]
        self.assertIn("gr-unrefreshed", names)
        panel = domainread.read_panel(self.db, "workers")
        self.assertIn("gr-unrefreshed", {w["name"] for w in panel})
