"""GR #3040 leg 6's machinery proof: the enrolment
derivation seated as a serve-estate cycle — the
Monitor cycle's stood-down pass (GR #2883) standing
beside the database in the serve's composition, in
the form the SQL Design desk ruled: the registry
baseline derived on the serve's write connection, the
worker-parenting write carried in the same cycle from
the layer's own records, and the cycle woken by the
registry's own notices on the read layer's channel —
no cadence under it. An enrolment moment planted with
no registry act to stamp it derives its row at the
cycle; a revocation derives its close; a re-run over
the same moments lands nothing twice; a worker row
landing no movement of its own takes the desk its
landed observations state; and a registry act landing
while the cycle stands wakes it through the channel
and derives, the test's own wait reading the row the
wake landed. The store leg stands emptied on this
host (a planted config home with no stores in it):
the leg's own specimens stand in the enrolment
suites, over the same sink pass this cycle calls.
Against the seat's own scratch database, in the
domain suites' form."""
from __future__ import annotations

import os
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn

ENROLLED = datetime(2026, 12, 28, 5, 45, 57, tzinfo=timezone.utc)
REVOKED = datetime(2026, 12, 30, 9, 15, 0, tzinfo=timezone.utc)
MOVED = datetime(2027, 1, 1, 5, 30, 0, tzinfo=timezone.utc)


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class EnrolmentCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3040_test_enrolment_cycle"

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
        self.addCleanup(self.db.close)
        # The host's store directory stands in a planted
        # home holding no stores: the cycle's store leg
        # derives nothing here, and the registry leg and
        # the parenting write stand alone under test.
        self._home = TemporaryDirectory()
        self.addCleanup(self._home.cleanup)
        self._env = mock.patch.dict(
            os.environ, {"XDG_CONFIG_HOME": self._home.name})
        self._env.start()
        self.addCleanup(self._env.stop)
        (Path(self._home.name) / "gameright" / "surfaces").mkdir(
            parents=True)
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)

    def _rows(self, surface):
        self.db.rollback()
        return self.db.execute(
            "SELECT standing, at, source FROM surface_enrolments"
            " WHERE surface = %s ORDER BY at, id",
            (surface,)).fetchall()

    def _plant_moment(self, key, enrolled_at, revoked_at=None):
        # The registry's check binds an enrolment moment
        # to its verifier: the plant carries both, in
        # the enrolment suites' form.
        from gameright.core import surfacecredential as cred

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = %s,"
            " revoked_at = %s, verifier_hash = %s"
            " WHERE key = %s",
            (enrolled_at, revoked_at,
             cred.verifier_hash(f"v-{key}"), key))
        self.db.commit()

    def test_an_enrolment_moment_derives_its_row(self):
        # A moment no registry act stamped — planted
        # directly, as the moments from before the
        # stamps stand — is the baseline's case: the
        # cycle carries it in, and a re-run over the
        # same moment lands nothing twice.
        self._plant_moment("muse", ENROLLED)
        result = self.serve.derive_enrolment_cycle()
        self.assertEqual(
            result["enrolment_writes"], ["enrolment.enrolled"])
        self.assertEqual(
            self._rows("muse"),
            [("enrolled", ENROLLED, "registry")])
        result = self.serve.derive_enrolment_cycle()
        self.assertEqual(result["enrolment_writes"], [])
        self.assertEqual(len(self._rows("muse")), 1)

    def test_a_revocation_derives_its_close(self):
        self._plant_moment("piper", ENROLLED, REVOKED)
        result = self.serve.derive_enrolment_cycle()
        self.assertEqual(
            result["enrolment_writes"],
            ["enrolment.enrolled", "enrolment.revoked"])
        self.assertEqual(
            self._rows("piper"),
            [("enrolled", ENROLLED, "registry"),
             ("revoked", REVOKED, "registry")])

    def test_a_movementless_worker_gains_its_desk_parenting(self):
        # The desk root, a worker row that lands no
        # movement of its own, and the layer's own
        # record of its desk: an observation the
        # Monitor landed stating the lineage's desk.
        # The cycle's parenting write parents the row
        # from that record; a second cycle parents
        # nothing more.
        self.db.execute(
            "INSERT INTO workers (name, kind, standing)"
            " VALUES ('GameRight', 'desk', 'open')")
        self.db.execute(
            "INSERT INTO workers (name, kind, standing)"
            " VALUES ('seat-movementless', '', 'open')")
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, label, desk, issue_ref,"
            "  occurred_at, source_key)"
            " VALUES ('seat-movementless', 'started', '', '',"
            " 'GameRight', '', to_timestamp(%s), %s)",
            (MOVED.timestamp(), "specimen:seat-movementless:1"))
        self.db.commit()
        result = self.serve.derive_enrolment_cycle()
        self.assertEqual(result["workers_parented"], 1)
        parent = self.db.execute(
            "SELECT parent_id FROM workers"
            " WHERE name = 'seat-movementless'").fetchone()[0]
        desk_id = self.db.execute(
            "SELECT id FROM workers WHERE name = 'GameRight'"
        ).fetchone()[0]
        self.assertEqual(parent, desk_id)
        result = self.serve.derive_enrolment_cycle()
        self.assertEqual(result["workers_parented"], 0)

    def test_the_cycle_wakes_on_the_registry_notice(self):
        # The standing thread: its ear on the channel,
        # named at its stand. A registry act on another
        # connection fires the registry's notice at its
        # commit; the cycle wakes on it and derives —
        # the row lands with no cycle called by hand
        # and no cadence under the wait.
        stop = threading.Event()
        self.addCleanup(stop.set)
        self.serve.start_enrolment_cycle(stop)
        deadline = time.time() + 15
        named = 0
        while time.time() < deadline:
            self.db.rollback()
            named = self.db.execute(
                "SELECT count(*) FROM pg_stat_activity"
                " WHERE application_name = 'serve-enrolments'"
            ).fetchone()[0]
            if named:
                break
            time.sleep(0.1)
        self.assertEqual(named, 1)
        self._plant_moment("toolio", ENROLLED)
        deadline = time.time() + 15
        rows = []
        while time.time() < deadline:
            rows = self._rows("toolio")
            if rows:
                break
            time.sleep(0.1)
        self.assertEqual(
            rows, [("enrolled", ENROLLED, "registry")])


if __name__ == "__main__":
    unittest.main()
