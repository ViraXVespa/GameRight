"""The standing conditions (GR #1945–#1948, GR #1951),
over real PostgreSQL in the domain suites' standing
form.

The slice's specimens: a heavy-cpu job standing
started past its class bound fires once through the
wake fabric, and a job inside its bound is silence
(GR #1945); the composed census standing unrefreshed
behind the domain's movement — and its workers panel
disagreeing in count past the same bound — fires
once per standing instance (GR #1946); a seat quiet
past the family's bound with no ground on its row
fires once (GR #1947, its narrowed residue role);
a seat whose end stands observed in the surface
member while its row stands open is closed by the
reconciler's own pass — standing, Job, and claims,
no desk hand in the path (GR #1951); and the
generated-class condition stands retired by GR
#1929's landing, absent from the view by design
(GR #1948). The wake table's widened checks stand
with them: a standing-condition row with no object
reference lands, where every other kind still
carries exactly one.

The pass is driven directly (``_act`` over no
notices): the wake plumbing that ordinarily wakes it
is the standing suites' ground, and these specimens
judge the pass's own acts.
"""

from __future__ import annotations

import os
import unittest

from gameright.signal import domainconsume, domainread, domainschema

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class StandingConditionsPostgresTests(unittest.TestCase):
    """The conditions' specimens against one scratch
    database, dropped and re-stood per class in the
    domain suites' form."""

    _scratch = "gr_conditions_test"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-seat-a', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.system', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " milestone) VALUES (%s, 1945, 'Conditions',"
            " 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self):
        return self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition' ORDER BY id"
        ).fetchall()

    # -- GR #1945: the heavy job's age ----------------

    def test_heavy_job_past_its_bound_fires_once(self):
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state,"
            " worker_id, started_at) VALUES ('heavy-cpu',"
            " 'suite', 'started', %s,"
            " clock_timestamp() - interval '2 hours')"
            " RETURNING id",
            (self.seat,),
        ).fetchone()[0]
        self.db.commit()
        result = self._pass()
        key = f"heavy-cpu:suite:{entry}"
        self.assertEqual(result.fired, [key])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][0], key)
        self.assertEqual(
            wakes[0][1]["condition"], "heavy-job-overrun")
        again = self._pass()
        self.assertEqual(again.fired, [])
        self.assertEqual(len(self._wakes()), 1)

    def test_heavy_job_inside_its_bound_is_silence(self):
        self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state,"
            " worker_id, started_at) VALUES ('heavy-cpu',"
            " 'suite', 'started', %s,"
            " clock_timestamp() - interval '5 minutes')",
            (self.seat,),
        )
        self.db.commit()
        result = self._pass()
        self.assertEqual(result.fired, [])
        self.assertEqual(self._wakes(), [])

    # -- GR #1946: the census against the database ----

    def test_census_disagreement_fires_once_per_instance(self):
        self.db.execute(
            "UPDATE presentation_refreshes"
            " SET refreshed_at = clock_timestamp()"
            " - interval '1 hour'")
        self.db.commit()
        result = self._pass()
        self.assertIn("presentation", result.fired)
        self.assertIn("presentation-workers", result.fired)
        again = self._pass()
        self.assertNotIn("presentation", again.fired)
        self.assertNotIn("presentation-workers", again.fired)
        self.db.execute(
            "INSERT INTO presentation_refreshes (keys, form)"
            " VALUES (%s, 'specimen')", (["catch-up"],))
        self.db.commit()
        settled = self._pass()
        self.assertNotIn("presentation", settled.fired)

    # -- GR #1947: the quiet seat's residue -----------

    def test_quiet_seat_with_no_ground_fires_once(self):
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " sys_period) VALUES ('gr-seat-quiet', 'seat', %s,"
            " tstzrange(clock_timestamp() - interval '3 hours',"
            " NULL))",
            (self.desk,),
        )
        self.db.commit()
        result = self._pass()
        self.assertEqual(result.fired, ["gr-seat-quiet"])
        again = self._pass()
        self.assertEqual(again.fired, [])

    # -- GR #1951: the machinery close ----------------

    def test_observed_end_closes_the_row_by_machinery(self):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk) VALUES (%s, %s, 'GameRight') RETURNING id",
            (self.seat, self.issue),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (self.seat, self.issue),
        )
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, source_key, occurred_at) VALUES"
            " ('gr-seat-a', 'finished', 'Seat ended.',"
            " 'specimen:gr-seat-a:finished',"
            " clock_timestamp() - interval '30 minutes')")
        self.db.commit()
        result = self._pass()
        kinds = [c.kind for c in result.corrections]
        self.assertIn("unclosed-end", kinds)
        standing = self.db.execute(
            "SELECT standing FROM workers WHERE id = %s",
            (self.seat,),
        ).fetchone()[0]
        self.assertEqual(standing, "finished")
        closed = self.db.execute(
            "SELECT outcome, finished_at IS NOT NULL"
            " FROM work_records WHERE id = %s",
            (job,),
        ).fetchone()
        self.assertEqual(closed, ("finished", True))
        claim = self.db.execute(
            "SELECT claimed_by FROM issues WHERE id = %s",
            (self.issue,),
        ).fetchone()[0]
        self.assertIsNone(claim)
        again = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in again.corrections])

    def test_no_observed_end_no_close(self):
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        standing = self.db.execute(
            "SELECT standing FROM workers WHERE id = %s",
            (self.seat,),
        ).fetchone()[0]
        self.assertEqual(standing, "open")

    # -- GR #1948: the retirement ----------------------

    def test_generated_class_condition_stands_retired(self):
        viewdef = self.db.execute(
            "SELECT pg_get_viewdef('standing_conditions')"
        ).fetchone()[0]
        self.assertNotIn("generated-red", viewdef)
        self.assertNotIn("pull_requests checks", viewdef)

    # -- the widened wake checks ------------------------

    def test_standing_condition_row_needs_no_object(self):
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject)"
            " VALUES ('standing-condition', 'presentation')")
        self.db.commit()
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO wake_entries (kind, subject,"
                " issue_id, worker_id) VALUES"
                " ('standing-condition', 'x', %s, %s)",
                (self.issue, self.seat))
            self.db.commit()
        self.db.rollback()
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO wake_entries (kind, subject)"
                " VALUES ('no-such-kind', 'x')")
            self.db.commit()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
