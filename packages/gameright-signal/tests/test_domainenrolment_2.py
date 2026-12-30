"""GR #2883's machinery proof: the enrolment
derivation wired into the Monitor cycle — the call
GR #2851's derivation named as its standing caller
and no code carried. A feed runner's cycle over a
scratch layer lands the registry baseline and the
standing store's renewal; a second cycle lands
nothing (the source keys hold); the sink's pass at a
stated moment lands the expiry once the moment has
passed; the Grok runner's cycle carries the same
pass; a corrupt store states the pass's failure in
the runner's log while the cycle's movements still
land; and a unit double's sink derives nothing. The
store's standings are read as moments only — the
planted token value is never read back. Against the
seat's own scratch database, in the domain suites'
form."""
from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn

ENROLLED = datetime(2026, 12, 28, 5, 45, 57, tzinfo=timezone.utc)
WRITTEN = datetime(2026, 12, 30, 4, 24, 0, tzinfo=timezone.utc)
EXPIRES = WRITTEN + timedelta(hours=8)
AGENT = "aaaaaaaa-1111-2222-3333-444444444444"
T0 = 1_700_000_000.0


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class EnrolmentWiringPostgresTests(unittest.TestCase):

    _scratch = "gr_2883_test_enrolment_wiring"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainmonitor, domainread
        from gameright.signal import domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.addCleanup(self.db.close)
        self.sink = domainmonitor.DomainSurfaceSink(self.db)
        # The host's store directory stands in a planted
        # home: the surface store's enumeration reads
        # $XDG_CONFIG_HOME/gameright/surfaces.
        self._home = TemporaryDirectory()
        self.addCleanup(self._home.cleanup)
        self._env = mock.patch.dict(
            os.environ, {"XDG_CONFIG_HOME": self._home.name})
        self._env.start()
        self.addCleanup(self._env.stop)
        self.store_dir = (
            Path(self._home.name) / "gameright" / "surfaces")
        self.store_dir.mkdir(parents=True)
        self._feed = TemporaryDirectory()
        self.addCleanup(self._feed.cleanup)
        self.feed_root = Path(self._feed.name)

    def _rows(self, surface):
        return self.db.execute(
            "SELECT standing, at, source FROM surface_enrolments"
            " WHERE surface = %s ORDER BY at, id",
            (surface,)).fetchall()

    def _plant_registry(self):
        from gameright.core import surfacecredential as cred

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = %s,"
            " verifier_hash = %s WHERE key = 'muse'",
            (ENROLLED, cred.verifier_hash("v-muse")))
        self.db.commit()

    def _plant_store(self, written, expires):
        from gameright.core import surfacecredential as cred

        config = self.store_dir / "muse.json"
        cred.write_private(config, {
            "surface": "muse", "serve_url": "http://127.0.0.1:1",
            "credential": cred.GITHUB_DEVICE,
            "client_id": "Iv1.signal"})
        record = cred.credential_path(config)
        cred.write_private(record, {
            "access_token": "planted-not-read",
            "refresh_token": "planted-not-read",
            "expires_at": expires.timestamp()})
        stamp = written.timestamp()
        os.utime(record, (stamp, stamp))
        return config

    def _feed_runner(self, lines):
        from gameright.signal.agentfeed import (
            AgentFeedMonitor, AgentFeedReader, FeedMonitorRunner)

        monitor = AgentFeedMonitor(
            AgentFeedReader(self.feed_root), sink=self.sink)
        return FeedMonitorRunner(monitor, log=lines.append)

    def test_the_feed_cycle_lands_the_baseline_and_the_store_leg(self):
        self._plant_registry()
        written = datetime.now(timezone.utc) - timedelta(hours=1)
        self._plant_store(written, written + timedelta(hours=8))
        lines = []
        runner = self._feed_runner(lines)
        # The cycle's first stand carries the pass whole:
        # the registry baseline and the store's renewal
        # land in the cycle's own act, though the feed's
        # baseline poll derives no movement.
        self.assertEqual(runner.cycle(), 0)
        rows = self._rows("muse")
        self.assertEqual(
            [(row[0], row[2]) for row in rows],
            [("enrolled", "registry"),
             ("renewed", "surface-store")])
        self.assertEqual(rows[0][1], ENROLLED)
        self.assertTrue(any(
            "the enrolment pass landed 2 row(s)" in line
            for line in lines))
        # A second cycle lands nothing: the source keys
        # hold, and the pass states no landing.
        lines.clear()
        self.assertEqual(runner.cycle(), 0)
        self.assertEqual(len(self._rows("muse")), 2)
        self.assertFalse(any(
            "the enrolment pass landed" in line
            for line in lines))

    def test_the_sink_pass_lands_expired_once_the_moment_passes(self):
        self._plant_store(WRITTEN, EXPIRES)
        writes = self.sink.derive_enrolments(
            WRITTEN + timedelta(hours=1))
        self.assertEqual(writes, ["enrolment.renewed"])
        writes = self.sink.derive_enrolments(
            EXPIRES + timedelta(hours=1))
        self.assertEqual(writes, ["enrolment.expired"])
        self.assertEqual(
            self._rows("muse"),
            [("renewed", WRITTEN, "surface-store"),
             ("expired", EXPIRES, "surface-store")])
        # The pass repeated at the same moment lands
        # nothing twice.
        self.assertEqual(
            self.sink.derive_enrolments(
                EXPIRES + timedelta(hours=1)), [])

    def test_the_grok_cycle_carries_the_pass(self):
        from gameright.signal.grokmonitor import GrokMonitorRunner
        from gameright.signal.surfacemonitor import SurfaceMonitor
        from surfacemonitorkit import BatchDriver

        self._plant_registry()
        lines = []
        monitor = SurfaceMonitor(
            BatchDriver([[]]), sink=self.sink)
        runner = GrokMonitorRunner(monitor, log=lines.append)
        self.assertEqual(runner.cycle(), 0)
        self.assertEqual(
            self._rows("muse"),
            [("enrolled", ENROLLED, "registry")])
        self.assertTrue(any(
            "grok-monitor-runner: the enrolment pass landed"
            in line for line in lines))

    def test_the_pass_failure_states_itself_and_the_cycle_stands(self):
        from gameright.core import surfacecredential as cred

        self._plant_registry()
        written = datetime.now(timezone.utc) - timedelta(hours=1)
        config = self._plant_store(
            written, written + timedelta(hours=8))
        log_path = (self.feed_root / AGENT / "exec-logs"
                    / "proc_00000001.log")
        log_path.parent.mkdir(parents=True)
        log_path.write_text("first line\n")
        os.utime(log_path, (T0, T0))
        lines = []
        runner = self._feed_runner(lines)
        runner.cycle()
        self.assertEqual(len(self._rows("muse")), 2)
        # The store's credential record corrupts; the
        # feed moves in the same cycle.
        cred.credential_path(config).write_text("{not json")
        with log_path.open("a") as handle:
            handle.write("tests: success\n")
        os.utime(log_path, (T0 + 30, T0 + 30))
        self.assertEqual(runner.cycle(), 2)
        # The cycle's movements stand in the layer...
        landed = self.db.execute(
            "SELECT count(*) FROM surface_observations"
        ).fetchone()[0]
        self.assertGreater(landed, 0)
        # ...the pass's failure stands stated in the
        # runner's log...
        self.assertTrue(any(
            "the enrolment pass failed" in line
            for line in lines))
        # ...and the enrolment record stands as the
        # last good pass left it.
        self.assertEqual(len(self._rows("muse")), 2)

    def test_a_unit_double_derives_nothing(self):
        from gameright.signal import domainmonitor

        class _Double:
            def execute(self, sql, params=None):
                raise AssertionError(
                    "a double carries no layer to derive over")

            def commit(self):
                pass

            def rollback(self):
                pass

        sink = domainmonitor.DomainSurfaceSink(_Double())
        self.assertEqual(
            sink.derive_enrolments(
                datetime.now(timezone.utc)), [])


if __name__ == "__main__":
    unittest.main()
