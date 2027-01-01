"""GR #3051's machinery proof: the detection cycle
seated as a serve-estate cycle — the retired
reconciler's firing act for the bounded
died-unexpectedly kind, re-homed beside the database
in the estate's form (GR #3040 leg 7's precedent).
The specimens stand at the estate grain, behaviour
for behaviour: the cycle derives one
standing-condition wake per bounded instance
standing — a worker open, silent past the stale age
behind the layer's movement head, pictured by the
read layer's branch — deduped against every wake
standing for the instance whatever its disposition,
in the firing pass's own dedupe form; a fresh
worker's silence inside the age earns nothing; a
movement landing clears the instance, and a new
silence standing earns a new wake under its new
instance. Against the seat's own scratch database,
in the domain suites' form."""
from __future__ import annotations

import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DetectionCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3051_test_detection_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        # Every fixture row opened four hours ago, its
        # opening carried in the row's own period at the
        # insert (an update re-opens the period at its
        # own moment — the versioning trigger's form):
        # a worker row's opening stands among its
        # movement traces, and a lineage tree's newest
        # movement stands for its members besides, so a
        # row opened at the test's moment would read as
        # just-moved whatever its observations say.
        period = "tstzrange(now() - interval '4 hours', NULL)"
        self.desk = db.execute(
            "INSERT INTO workers (name, kind, sys_period)"
            f" VALUES ('GameRight', 'desk', {period})"
            " RETURNING id"
        ).fetchone()[0]
        self.silent = db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " sys_period) VALUES ('gr-silent-seat', 'seat',"
            f" %s, {period}) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        self.fresh = db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " sys_period) VALUES ('gr-fresh-seat', 'seat',"
            f" %s, {period}) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.commit()

    # -- seeding --

    def _movement(self, worker_id, name, *, ago):
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, occurred_at, source_key)"
            " VALUES (%s, 'activity', 'an act',"
            " now() - make_interval(secs => %s), %s)",
            (name, ago, f"detection-specimen:{name}:{ago}"),
        )
        self.db.commit()

    def _wakes(self):
        return self.db.execute(
            "SELECT id, subject, worker_id, refs, disposition"
            " FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition' = 'died-unexpectedly'"
            " ORDER BY id"
        ).fetchall()

    def _cycle(self):
        return self.serve.derive_detection_cycle()

    # -- the specimens --

    def test_a_silent_open_worker_earns_one_detection_wake(self):
        # The silent seat's last movement stands three
        # hours behind the fresh seat's, which sets the
        # layer's movement head: the bounded instance
        # stands for the silent seat alone.
        self._movement(self.silent, "gr-silent-seat", ago=3 * 3600)
        self._movement(self.fresh, "gr-fresh-seat", ago=0)
        result = self._cycle()
        self.assertEqual(len(result.fired), 1)
        self.assertEqual(result.deduped, 0)
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        _id, subject, worker_id, refs, _disp = wakes[0]
        self.assertEqual(subject, "gr-silent-seat")
        self.assertEqual(worker_id, self.silent)
        self.assertEqual(refs["table"], "workers")
        self.assertEqual(refs["row_id"], self.silent)
        self.assertTrue(refs["instance"])
        self.assertIn("bounded", refs["ground"])
        # The wake routes to the worker's desk by the
        # standing derivation.
        consumer = self.db.execute(
            "SELECT consumer FROM standing_wake_entries"
            " WHERE id = %s", (_id,)).fetchone()[0]
        self.assertEqual(consumer, "GameRight")

    def test_a_second_cycle_dedupes_against_the_standing_wake(self):
        self._movement(self.silent, "gr-silent-seat", ago=3 * 3600)
        self._movement(self.fresh, "gr-fresh-seat", ago=0)
        self._cycle()
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(result.deduped, 1)
        self.assertEqual(len(self._wakes()), 1)

    def test_a_discharged_wake_does_not_refire_for_its_instance(self):
        self._movement(self.silent, "gr-silent-seat", ago=3 * 3600)
        self._movement(self.fresh, "gr-fresh-seat", ago=0)
        self._cycle()
        wake_id = self._wakes()[0][0]
        # The pull's landing, in the record's own form:
        # the wake disposed, acted, with its reason.
        self.db.execute(
            "UPDATE wake_entries SET disposition = 'acted',"
            " disposition_reason = 'the pull landed the verdict',"
            " disposed_at = now() WHERE id = %s", (wake_id,))
        self.db.commit()
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(result.deduped, 1)
        self.assertEqual(len(self._wakes()), 1)

    def test_a_movement_clears_the_instance_and_a_new_silence_refires(self):
        self._movement(self.silent, "gr-silent-seat", ago=3 * 3600)
        self._movement(self.fresh, "gr-fresh-seat", ago=0)
        self._cycle()
        first_instance = self._wakes()[0][3]["instance"]
        # The seat moves: the instance clears, and the
        # cycle fires nothing while the seat stands
        # inside the age behind the head it now sets.
        self._movement(self.silent, "gr-silent-seat", ago=0)
        result = self._cycle()
        self.assertEqual(result.fired, [])
        # The house moves on three hours; the seat does
        # not: a new instance stands under a new since,
        # and earns its own wake.
        self._movement(self.fresh, "gr-fresh-seat", ago=-3 * 3600)
        result = self._cycle()
        self.assertEqual(len(result.fired), 1)
        wakes = self._wakes()
        self.assertEqual(len(wakes), 2)
        self.assertNotEqual(wakes[1][3]["instance"], first_instance)

    def test_no_instance_no_wake(self):
        self._movement(self.silent, "gr-silent-seat", ago=0)
        self._movement(self.fresh, "gr-fresh-seat", ago=0)
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(result.deduped, 0)
        self.assertEqual(self._wakes(), [])


if __name__ == "__main__":
    unittest.main()
