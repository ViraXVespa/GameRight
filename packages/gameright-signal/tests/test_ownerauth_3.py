from __future__ import annotations
import json
import os
import unittest

from domainservekit import DSN_ENV


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class OwnerNotesPostgresTests(unittest.TestCase):
    """The intake's layer acts (GR #2338): the write
    lands whole with its notice, and the homing
    consumer lands the standing notes at their homes."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed")
        dsn = os.environ[DSN_ENV]
        maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        import uuid

        cls._scratch = f"gr_owner_test_{uuid.uuid4().hex[:12]}"
        maint.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(
            psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        maint.execute(psycopg.sql.SQL("DROP DATABASE IF EXISTS {}").format(
            psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.signal import domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)

    def test_the_schema_stands_the_table(self):
        from gameright.signal import domainschema

        self.assertIn("owner_notes", domainschema.TABLE_NAMES)
        row = self.db.execute(
            "SELECT 1 FROM information_schema.tables"
            " WHERE table_name = 'owner_notes'").fetchone()
        self.assertIsNotNone(row)

    def test_the_write_lands_with_its_notice(self):
        import psycopg

        from gameright.signal.ownerauth import OwnerNotes

        listener = psycopg.connect(self.dsn, autocommit=True)
        self.addCleanup(listener.close)
        listener.execute("LISTEN gameright_domain")
        note = OwnerNotes.add(
            self.db, author="ViraXVespa", body="card: #7\nthe note",
            home={"repo": "ViraXVespa/GameRight", "issue": 7,
                  "kind": "card"})
        self.assertEqual(note["home_kind"], "card")
        notices = list(listener.notifies(timeout=2))
        self.assertTrue(any(
            json.loads(n.payload)["table"] == "owner_notes"
            and json.loads(n.payload)["id"] == note["id"]
            for n in notices))
        self.assertEqual(
            [n["id"] for n in OwnerNotes.unhomed(self.db)], [note["id"]])

    def test_the_consumer_homes_card_and_inbox_notes(self):
        from gameright.signal.domainconsume import OwnerNotesConsumer
        from gameright.signal.ownerauth import OwnerNotes

        OwnerNotes.add(
            self.db, author="ViraXVespa", body="for the card",
            home={"repo": "ViraXVespa/GameRight", "issue": 7,
                  "kind": "card"})
        OwnerNotes.add(
            self.db, author="ViraXVespa", body="for the inbox",
            home={"repo": "ViraXVespa/GameRight", "issue": None,
                  "kind": "inbox"})
        calls = []

        def run(argv, timeout=120):
            calls.append(argv)
            if argv[1:3] == ["issue", "list"]:
                return 0, "[]"
            if argv[1:3] == ["issue", "create"]:
                return 0, "https://github.com/ViraXVespa/GameRight/issues/2400"
            return 0, ("https://github.com/ViraXVespa/GameRight/issues/"
                       "2400#issuecomment-1")

        import psycopg

        listener = psycopg.connect(self.dsn)
        self.addCleanup(listener.close)
        consumer = OwnerNotesConsumer(listener, self.db, run=run)
        result = consumer._act([], [])
        self.assertEqual(len(result.homed), 2)
        self.assertEqual(result.refused, [])
        self.assertEqual(OwnerNotes.unhomed(self.db), [])
        standing = OwnerNotes.standing(self.db)
        self.assertTrue(all(n["homed_ref"] for n in standing))
        # A second cycle homes nothing: the rows stand homed.
        result = consumer._act([], [])
        self.assertEqual(result.homed, [])

    def _killing_run(self):
        def run(argv, timeout=120):
            return 0, ("https://github.com/ViraXVespa/GameRight/issues/"
                       "7#issuecomment-1")

        return run

    def _terminate(self, pid):
        import psycopg

        maint = psycopg.connect(self.dsn, autocommit=True)
        maint.execute("SELECT pg_terminate_backend(%s)", (pid,))
        maint.close()

    def test_the_consumer_restands_a_killed_listener(self):
        """GR #2443's acceptance, the listener's form:
        the connection a wake arrives on is killed
        mid-stand, and the consumer re-stands it
        without a unit restart — the same consumer
        object, a fresh backend — and homes the next
        standing row in the ordinary course."""
        from gameright.signal.domainconsume import OwnerNotesConsumer
        from gameright.signal.ownerauth import OwnerNotes

        OwnerNotes.add(
            self.db, author="ViraXVespa", body="for the card",
            home={"repo": "ViraXVespa/GameRight", "issue": 7,
                  "kind": "card"})

        import psycopg

        listener = psycopg.connect(self.dsn)
        self.addCleanup(listener.close)
        consumer = OwnerNotesConsumer(
            listener, self.db, run=self._killing_run())
        self.addCleanup(lambda: consumer.listener.db.close())
        consumer.listen()
        corpse_pid = listener.info.backend_pid
        self._terminate(corpse_pid)
        consumer.poll(timeout=5)
        result = consumer.run_pending()
        self.assertIsNotNone(result)
        self.assertEqual(len(result.homed), 1)
        self.assertEqual(OwnerNotes.unhomed(self.db), [])
        self.assertNotEqual(
            consumer.listener.db.info.backend_pid, corpse_pid)

    def test_the_consumer_restands_a_killed_acting_connection(self):
        """GR #2443's acceptance, the acting form: the
        connection a cycle runs over is killed with a
        wake already gathered, and the cycle re-stands
        it as its own act and homes the standing row."""
        from gameright.signal.domainconsume import OwnerNotesConsumer
        from gameright.signal.ownerauth import OwnerNotes

        import psycopg

        listener = psycopg.connect(self.dsn)
        self.addCleanup(listener.close)
        consumer = OwnerNotesConsumer(
            listener, self.db, run=self._killing_run())
        self.addCleanup(lambda: consumer.db.close())
        consumer.listen()
        OwnerNotes.add(
            self.db, author="ViraXVespa", body="for the card",
            home={"repo": "ViraXVespa/GameRight", "issue": 7,
                  "kind": "card"})
        consumer.poll(timeout=5)
        self.assertTrue(consumer.listener.pending)
        corpse_pid = self.db.info.backend_pid
        self._terminate(corpse_pid)
        result = consumer.run_pending()
        self.assertIsNotNone(result)
        self.assertEqual(len(result.homed), 1)
        self.assertEqual(OwnerNotes.unhomed(consumer.db), [])
        self.assertNotEqual(
            consumer.db.info.backend_pid, corpse_pid)


if __name__ == "__main__":
    unittest.main()
