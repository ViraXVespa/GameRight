from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadPostgres_part4:
    def test_a_write_refreshes_the_prepared_state_by_record(self):
        before = domainread.read_state(self.db)
        generation = before["presentation"]["generation"]
        self.assertIsNotNone(generation)
        refresher = self._refresher()
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-new-seat', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        record = self._await_refresh(refresher)
        self.assertIn("workers", record["keys"])
        self.assertGreater(record["generation"], generation)
        after = domainread.read_state(self.db)
        self.assertEqual(
            after["presentation"]["generation"], record["generation"]
        )
        names = [w["name"] for w in after["state"]["workers"]]
        self.assertIn("gr-new-seat", names)
        # No notice stands: no refresh stands to run.
        self.assertIsNone(refresher.refresh_pending())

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
        refresher = self._refresher()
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
        # The prepared state carries the stamp through:
        # the panel's row and the composed document's
        # member state it under the same name.
        self._await_refresh(refresher)
        panel = {w["name"]: w for w in
                 domainread.read_panel(self.db, "workers")}
        self.assertEqual(panel["gr-quiet-seat"]["last_movement"],
                         job_start)
        drawn = domainread.read_state(self.db)
        member = {w["name"]: w for w in drawn["state"]["workers"]}
        self.assertIn("last_movement", member["gr-quiet-seat"])
        self.assertIsNotNone(member["gr-quiet-seat"]["last_movement"])

    def test_a_deferred_refresh_keeps_its_keys_and_retries_whole(self):
        # GR #1891: a refresh cycle in flight across the
        # read layer's own re-application meets a panel
        # that does not stand at that moment. The cycle
        # defers — its record names the deferral and the
        # panel — the keys stand pending, and the retry
        # after the panel stands again recomposes whole.
        # The frozen census stood on this class ending
        # the serve's refresher thread instead.
        refresher = self._refresher()
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-deferred-seat', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        # The cascade stands in the drop (GR #2551):
        # the composition stands on the panels, so a
        # panel's loss takes the composition and its
        # panel with it — the shape the re-application
        # below recomposes whole.
        self.db.execute(
            "DROP MATERIALIZED VIEW presentation_workers CASCADE")
        self.db.commit()
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                break
        self.assertIsNotNone(record)
        self.assertEqual(record["form"], "deferred")
        self.assertIn("presentation_workers", record["deferred"])
        self.assertIn("workers", refresher.pending)
        # The panel stands again (the re-application's
        # own act), and the standing keys' retry
        # recomposes the state whole.
        domainread.apply_read_layer(self.db)
        record = refresher.refresh_pending()
        self.assertIsNotNone(record)
        self.assertEqual(record["deferred"], [])
        self.assertEqual(refresher.pending, [])
        names = [w["name"] for w in
                 domainread.read_state(self.db)["state"]["workers"]]
        self.assertIn("gr-deferred-seat", names)

    def test_a_draw_binds_the_prepared_state_until_refresh(self):
        refresher = self._refresher()
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-unrefreshed', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        drawn = domainread.read_state(self.db)
        names = [w["name"] for w in drawn["state"]["workers"]]
        self.assertNotIn("gr-unrefreshed", names)
        self._await_refresh(refresher)
        drawn = domainread.read_state(self.db)
        names = [w["name"] for w in drawn["state"]["workers"]]
        self.assertIn("gr-unrefreshed", names)
