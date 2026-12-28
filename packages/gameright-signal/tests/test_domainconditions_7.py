from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from gameright.signal.domainwrite.cycle import stamp_deployment_cycle
from domainconditionskit import DSN


def _scratch7_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test7"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DeploymentCyclePostgresTests(unittest.TestCase):
    """GR #2255's specimens: the deployment cycle
    watching itself — the cycle's own stamp writes
    its standing record; a completion aged past the
    bound (900 seconds, the conditions module's own
    constant) pictures as deployment-cycle-stale
    and fires once to main; a fresh completion
    stands the picture down; and the never-stamped
    row pictures against the schema adoption's
    moment. GR #2345's specimens stand beside them:
    the failure run's clock the stamp holds, and
    the deployment-cycle-failing picture a run
    raises past the same bound while its
    completions stay fresh. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_conditions_test7"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch7_dsn()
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
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _stamp(self, result="current", head="abc123"):
        row = stamp_deployment_cycle(self.db, result, head)
        self.db.commit()
        return row

    def _age_the_stamp(self, seconds=1000):
        self.db.execute(
            "UPDATE deployment_cycle_standings"
            " SET completed_at = clock_timestamp()"
            " - (%s || ' seconds')::interval WHERE id = 1",
            (str(seconds),))
        self.db.commit()

    def _pictured(self):
        return self.db.execute(
            "SELECT \"table\", row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'deployment-cycle-stale'"
        ).fetchall()

    def _wakes(self):
        return self.db.execute(
            "SELECT id, subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition'"
            " = 'deployment-cycle-stale' ORDER BY id"
        ).fetchall()

    def _age_the_failure(self, seconds=1000):
        self.db.execute(
            "UPDATE deployment_cycle_standings"
            " SET failed_since = clock_timestamp()"
            " - (%s || ' seconds')::interval WHERE id = 1",
            (str(seconds),))
        self.db.commit()

    def _pictured_failing(self):
        return self.db.execute(
            "SELECT \"table\", row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'deployment-cycle-failing'"
        ).fetchall()

    def _wakes_failing(self):
        return self.db.execute(
            "SELECT id, subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition'"
            " = 'deployment-cycle-failing' ORDER BY id"
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    # -- the stamp ------------------------------------

    def test_the_stamp_writes_and_reads_back_its_row(self):
        row = self._stamp("updated", "def456")
        self.assertEqual(row[1], "updated")
        self.assertEqual(row[2], "def456")
        standing = self.db.execute(
            "SELECT completed_at, result, head, failed_since"
            " FROM deployment_cycle_standings WHERE id = 1"
        ).fetchone()
        self.assertEqual(standing, row)
        again = self._stamp("current", None)
        self.assertEqual(again[1], "current")
        self.assertIsNone(again[2])
        count = self.db.execute(
            "SELECT count(*) FROM deployment_cycle_standings"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    # -- the failure run's clock (GR #2345) -----------

    def test_a_failed_stamp_opens_the_run_clock(self):
        row = self._stamp("failed", "abc123")
        self.assertIsNotNone(row[3])
        again = self._stamp("failed", "abc123")
        self.assertEqual(again[3], row[3])

    def test_a_clean_stamp_clears_the_run_clock(self):
        self._stamp("failed", "abc123")
        row = self._stamp("current", "abc123")
        self.assertIsNone(row[3])
        failed = self._stamp("failed", "abc123")
        self.assertIsNotNone(failed[3])

    # -- the failing picture (GR #2345) ---------------

    def test_a_fresh_failure_run_pictures_nothing(self):
        self._stamp("failed", "abc123")
        self.assertEqual(self._pictured_failing(), [])
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes_failing(), [])

    def test_an_aged_failure_run_pictures_and_fires_once(self):
        self._stamp("failed", "abc123")
        self._age_the_failure()
        pictured = self._pictured_failing()
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0],
                         "deployment_cycle_standings")
        self.assertEqual(pictured[0][2], "deployment cycle")
        self.assertIn("stood failing", pictured[0][3])
        # The stale species stays blind to the run:
        # its completions never aged.
        self.assertEqual(self._pictured(), [])
        self._pass()
        wakes = self._wakes_failing()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], "deployment cycle")
        self._pass()
        self.assertEqual(len(self._wakes_failing()), 1)

    def test_a_clean_completion_stands_the_failure_down(self):
        self._stamp("failed", "abc123")
        self._age_the_failure()
        self.assertEqual(len(self._pictured_failing()), 1)
        self._stamp("current", "abc123")
        self.assertEqual(self._pictured_failing(), [])

    # -- the raise ------------------------------------

    def test_a_fresh_completion_pictures_nothing(self):
        self._stamp()
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes(), [])

    def test_a_stale_completion_pictures_and_fires_once(self):
        self._stamp()
        self._age_the_stamp()
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0],
                         "deployment_cycle_standings")
        self.assertEqual(pictured[0][2], "deployment cycle")
        self.assertIn("stopped completing", pictured[0][3])
        self._pass()
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], "deployment cycle")
        self._pass()
        self.assertEqual(len(self._wakes()), 1)

    def test_a_new_completion_stands_the_picture_down(self):
        self._stamp()
        self._age_the_stamp()
        self.assertEqual(len(self._pictured()), 1)
        self._stamp()
        self.assertEqual(self._pictured(), [])

    # -- the never-stamped species ---------------------

    def test_no_stamp_and_a_fresh_adoption_pictures_nothing(self):
        self.assertEqual(self._pictured(), [])

    def test_no_stamp_pictures_against_an_aged_adoption(self):
        self.db.execute(
            "UPDATE schema_standings SET applied_at"
            " = clock_timestamp()"
            " - interval '1000 seconds' WHERE id = 1")
        self.db.commit()
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        self.assertIn("no deployment cycle completion",
                      pictured[0][3])
