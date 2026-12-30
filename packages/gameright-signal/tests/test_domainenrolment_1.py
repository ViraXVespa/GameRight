"""GR #2851's machinery proof: the enrolment
derivation over planted primary records, in
tonight's shape — a registry enrolment standing from
before the record (carried in by the baseline), a
store issuance derived as a renewal at its write
moment, its expiry passing uncured and derived as
expired at the expiry, a registry act stamping its
own derived row in its act, and the standing read
stating the sequence from the derivation alone. A
cloud surface's store leg reads unobserved. The
store's standings are read as moments only — no
token value stands anywhere in this test's records
but the planted file's own, and none is read back.
Against the seat's own scratch database, in the
domain suites' form."""
from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn

ENROLLED = datetime(2026, 12, 28, 5, 45, 57, tzinfo=timezone.utc)
WRITTEN = datetime(2026, 12, 30, 4, 24, 0, tzinfo=timezone.utc)
EXPIRES = WRITTEN + timedelta(hours=8)


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class EnrolmentDerivationPostgresTests(unittest.TestCase):

    _scratch = "gr_2851_test_enrolment"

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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.addCleanup(self.db.close)

    def _rows(self, surface):
        return self.db.execute(
            "SELECT standing, at, source FROM surface_enrolments"
            " WHERE surface = %s ORDER BY at, id",
            (surface,)).fetchall()

    def _plant_store(self, root, written, expires):
        from gameright.core import surfacecredential as cred

        config = Path(root) / "muse.json"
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

    def test_the_derivation_states_tonights_shape(self):
        import psycopg

        from gameright.signal import domainactivity, domainenrolment
        from gameright.signal.commands.activity import (
            _enrolment_line)
        from gameright.signal.surfaceauth.registry import (
            SurfaceRows)

        # The registry's standing row, as it stood
        # before the record: muse enrolled, its moment
        # planted — the baseline carries it in.
        from gameright.core import surfacecredential as cred

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = %s,"
            " verifier_hash = %s WHERE key = 'muse'",
            (ENROLLED, cred.verifier_hash("v-muse")))
        self.db.commit()
        writes = domainenrolment.derive_registry_baseline(self.db)
        self.assertEqual(writes, ["enrolment.enrolled"])
        self.assertEqual(
            self._rows("muse"),
            [("enrolled", ENROLLED, "registry")])
        # A re-run derives nothing twice.
        self.assertEqual(
            domainenrolment.derive_registry_baseline(self.db), [])
        self.assertEqual(len(self._rows("muse")), 1)

        with TemporaryDirectory() as tmp:
            # The store leg: the planted store's write
            # moment derives as a renewal at that
            # moment; its expiry, passed with the
            # record uncured, derives as expired at
            # the expiry.
            config = self._plant_store(tmp, WRITTEN, EXPIRES)
            standing = domainenrolment.read_store_standing(config)
            self.assertEqual(standing, (WRITTEN, EXPIRES))
            writes = domainenrolment.derive_store(
                self.db, "muse", standing, now=WRITTEN + timedelta(hours=1))
            self.assertEqual(writes, ["enrolment.renewed"])
            writes = domainenrolment.derive_store(
                self.db, "muse", standing, now=EXPIRES + timedelta(hours=1))
            self.assertEqual(writes, ["enrolment.expired"])
            self.assertEqual(
                self._rows("muse"),
                [("enrolled", ENROLLED, "registry"),
                 ("renewed", WRITTEN, "surface-store"),
                 ("expired", EXPIRES, "surface-store")])

        # The registry's own acts stamp their rows in
        # the act: an enrolment, its personas', and a
        # revocation.
        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        self.assertTrue(rows.enroll_first(
            "grok-bot", verifier_hash=cred.verifier_hash("v-grok-bot")))
        self.assertTrue(rows.enroll_personas("grok-bot"))
        bot = self._rows("grok-bot")
        self.assertEqual([row[0] for row in bot], ["enrolled"])
        self.assertEqual(bot[0][2], "registry")
        paw = self._rows("graphpaw")
        self.assertEqual([row[0] for row in paw], ["enrolled"])
        self.assertTrue(rows.revoke("grok-bot"))
        self.assertEqual(
            [row[0] for row in self._rows("grok-bot")],
            ["enrolled", "revoked"])
        self.assertEqual(
            [row[0] for row in self._rows("graphpaw")],
            ["enrolled", "revoked"])

        # The standing read states the sequence from
        # the derivation alone.
        activity = domainactivity.read_activity(self.db)
        mine = activity["enrolments"]["muse"]
        self.assertEqual(mine["standing"], "expired")
        self.assertEqual(mine["at"], EXPIRES)
        self.assertEqual(mine["source"], "surface-store")
        bot_now = activity["enrolments"]["grok-bot"]
        self.assertEqual(bot_now["standing"], "revoked")

        # The block's line: muse's standing stated with
        # its moment and source; a cloud surface's
        # store leg stated unobserved beside its
        # registry standing, and unobserved whole
        # where no row stands.
        meta = {"key": "muse", "shape": "local"}
        line = _enrolment_line(meta, mine)
        self.assertIn("expired", line)
        self.assertIn("surface-store", line)
        cloud = {"key": "grok-build", "shape": "cloud"}
        line = _enrolment_line(cloud, {
            "standing": "enrolled", "at": ENROLLED,
            "source": "registry"})
        self.assertIn("unobserved", line)
        line = _enrolment_line(cloud, None)
        self.assertIn("unobserved", line)


if __name__ == "__main__":
    unittest.main()
