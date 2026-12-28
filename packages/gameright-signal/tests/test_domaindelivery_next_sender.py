from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite.deliveries import (
    UnenrolledSender, write_delivery)
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_delivery_test_sender"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class AddressedDeliverySenderPostgresTests(unittest.TestCase):
    """GR #2271 slice 1's specimens: the sender stands
    in the delivery row — a surfaces-table key,
    resolved against the surfaces table by the write
    and refused whole when the key does not stand
    enrolled; a write naming no sender stands
    sender-less. The family's writes stand addressed
    since the crossing's end (GR #2271, slice 4):
    their sender cases stand beside an enrolled
    address, the desk in each row the address's
    resolution. Against one scratch database, in
    the domain suites' form."""

    _scratch = "gr_delivery_test_sender"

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
        self.addCleanup(self.db.close)

    def _enroll(self, key):
        # The surfaces check binds enrolment to its
        # credential's proof standing: a github-device
        # row stands enrolled only with its verifier's
        # hash standing beside the stamp.
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s WHERE key = %s",
            ("0" * 64, key))
        self.db.commit()

    def _enroll_oidc(self, key):
        # The cloud-oidc row's enrolled form: its
        # claims standing beside the stamp, as the
        # check's second alternative requires.
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " subject = 'user:1', audience = 'serve',"
            " repos = ARRAY['ViraXVespa/GameRight']"
            " WHERE key = %s",
            (key,))
        self.db.commit()

    def _enroll_personas_of(self, host):
        # The host's personas enrol by the registry's
        # own act — the stamp verify fires on the
        # host's verified presentation.
        import psycopg

        from gameright.signal.surfaceauth.registry import (
            SurfaceRows)

        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        return rows.enroll_personas(host)

    def _address_refactorer(self):
        self._enroll("grok-bot")
        self.assertTrue(self._enroll_personas_of("grok-bot"))

    def _rows(self):
        return self.db.execute(
            "SELECT id, desk, sender FROM deliveries"
            " ORDER BY id").fetchall()

    def test_a_write_with_an_enrolled_sender_stands(self):
        self._enroll("muse")
        self._address_refactorer()
        row = write_delivery(
            self.db, "desk.notice",
            "The direct talk, in its cured form.", {},
            sender="muse", addressee="refactorer")
        self.db.commit()
        self.assertEqual(row[6], "muse")
        self.assertEqual(self._rows(), [(row[0], "Refactorer", "muse")])

    def test_the_pending_read_carries_the_sender(self):
        import psycopg

        from gameright.signal.publish.domain_serve_reads import (
            DomainServeReads)

        class _Reads(DomainServeReads):
            def _connect(self_inner):
                return psycopg.connect(self.dsn)

        self._enroll("muse")
        self._address_refactorer()
        write_delivery(
            self.db, "desk.notice",
            "Who spoke stands on the row.", {},
            sender="muse", addressee="refactorer")
        write_delivery(
            self.db, "desk.notice",
            "A row standing sender-less.", {},
            addressee="refactorer")
        self.db.commit()
        pending = _Reads().deliveries("Refactorer")
        self.assertEqual(
            [row["sender"] for row in pending], ["muse", None])

    def test_an_unenrolled_key_is_refused_whole(self):
        # grok-cli stands configured by the seed and
        # unenrolled: its row stands, enrolled_at
        # does not.
        with self.assertRaises(UnenrolledSender):
            write_delivery(
                self.db, "desk.notice",
                "Speech in an unenrolled name.", {},
                sender="grok-cli", addressee="refactorer")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_key_with_no_surfaces_row_is_refused_whole(self):
        with self.assertRaises(UnenrolledSender):
            write_delivery(
                self.db, "desk.notice",
                "Speech in a name that stands nowhere.", {},
                sender="no-such-surface",
                addressee="refactorer")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_revoked_senders_key_is_refused_whole(self):
        self._enroll("muse")
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = NULL"
            " WHERE key = 'muse'")
        self.db.commit()
        with self.assertRaises(UnenrolledSender):
            write_delivery(
                self.db, "desk.notice",
                "Speech after revocation.", {}, sender="muse",
                addressee="refactorer")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_write_without_a_sender_stands_sender_less(self):
        self._enroll_oidc("grok-build")
        row = write_delivery(
            self.db, "desk.notice",
            "Addressed, and sender-less.", {},
            addressee="grok-build")
        self.db.commit()
        self.assertIsNone(row[6])
        self.assertEqual(self._rows(), [(row[0], "Grok Build", None)])

    def test_the_reference_refuses_a_sender_with_no_row(self):
        import psycopg

        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            self.db.execute(
                "INSERT INTO deliveries (desk, kind, sender)"
                " VALUES ('Refactorer', 'desk.notice', 'ghost')")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_the_fragment_stands_the_column_on_a_standing_schema(self):
        from gameright.signal.domainschema import (
            migrations_delivery_sender)

        self.db.execute(
            "ALTER TABLE deliveries"
            " DROP CONSTRAINT deliveries_sender_fk")
        self.db.execute("ALTER TABLE deliveries DROP COLUMN sender")
        self.db.commit()
        for statement in migrations_delivery_sender.STATEMENTS:
            self.db.execute(statement)
        self.db.commit()
        columns = self.db.execute(
            "SELECT column_name FROM information_schema.columns"
            " WHERE table_name = 'deliveries'"
            " AND column_name = 'sender'").fetchall()
        self.assertEqual(columns, [("sender",)])
        # The fragment stands the whole form again:
        # an enrolled sender writes, a ghost is
        # refused by the reference.
        self._enroll("muse")
        self._address_refactorer()
        row = write_delivery(
            self.db, "desk.notice",
            "The standing schema, cured whole.", {},
            sender="muse", addressee="refactorer")
        self.db.commit()
        self.assertEqual(row[6], "muse")
