from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite.deliveries import (
    UnaddressedDelivery, write_delivery)
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(
        path="/gr_delivery_test_crossing"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class CrossingEndPostgresTests(unittest.TestCase):
    """GR #2271 slice 4's specimens: the crossing's
    end — the desk-addressed write form stands
    retired. A write naming no address refuses
    whole under the named refusal, and standing
    rows written address-less before the address
    stood stand as history, read by the desk they
    carry. Against one scratch database, in the
    domain suites' form."""

    _scratch = "gr_delivery_test_crossing"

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

    def _rows(self):
        return self.db.execute(
            "SELECT id, desk, sender, addressee"
            " FROM deliveries ORDER BY id").fetchall()

    def test_a_write_naming_no_address_is_refused_whole(self):
        with self.assertRaises(UnaddressedDelivery):
            write_delivery(
                self.db, "desk.notice",
                "A notice addressed to a desk alone.", {})
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_the_refusal_stands_with_a_sender_named(self):
        # The speaker standing enrolled does not cure
        # the missing address: the address is the
        # write's first question, and a desk is its
        # resolution, never its substitute.
        self._enroll("muse")
        with self.assertRaises(UnaddressedDelivery):
            write_delivery(
                self.db, "desk.notice",
                "Speech with nowhere addressed to go.",
                {}, sender="muse")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_standing_address_less_row_reads_as_history(self):
        import psycopg

        from gameright.signal.publish.domain_serve_reads import (
            DomainServeReads)

        class _Reads(DomainServeReads):
            def _connect(self_inner):
                return psycopg.connect(self.dsn)

        # A row written before the address stood, in
        # the consumers' own insert shape — the form
        # standing rows and the machinery's
        # derivations stand in: the pending read by
        # its desk presents it whole, its sender and
        # addressee standing None.
        self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES ('Refactorer', 'desk.notice',"
            " 'A row standing from the crossing.', '{}')")
        self.db.commit()
        pending = _Reads().deliveries("Refactorer")
        self.assertEqual(len(pending), 1)
        presented = pending[0]
        self.assertEqual(
            presented["summary"],
            "A row standing from the crossing.")
        self.assertIsNone(presented["sender"])
        self.assertIsNone(presented["addressee"])
