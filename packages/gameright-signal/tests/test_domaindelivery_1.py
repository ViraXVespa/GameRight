from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite.deliveries import write_delivery
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_delivery_test1"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class AddressedDeliveryPostgresTests(unittest.TestCase):
    """GR #2269's specimens, standing in the settled
    form since the crossing's end (GR #2271, slice
    4): the addressed delivery's standing write — a
    surface addresses one row to an enrolled surface
    or persona key, and the row stands in the
    resolved desk's pending set (delivered_at NULL,
    read by desk) in the consumers' own shape, with
    its refs standing as written. The desk-addressed
    form these specimens first stood in retired at
    the crossing's end; their cases stand carried
    by the address form. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_delivery_test1"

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

    def _address_build(self):
        self._enroll_oidc("grok-build")

    def _address_refactorer(self):
        self._enroll("grok-bot")
        self.assertTrue(self._enroll_personas_of("grok-bot"))

    def _pending(self, desk):
        return self.db.execute(
            "SELECT id, kind, summary, refs FROM deliveries"
            " WHERE desk = %s AND delivered_at IS NULL"
            " ORDER BY id", (desk,)).fetchall()

    def test_the_write_stands_in_the_addressed_desks_pending_set(self):
        self._address_build()
        row = write_delivery(
            self.db, "desk.notice",
            "Course 2 stands staged.", ["GR #2249"],
            addressee="grok-build")
        self.db.commit()
        self.assertEqual(row[1], "Grok Build")
        self.assertEqual(row[2], "desk.notice")
        self.assertIsNone(row[5])
        self.assertIsNone(row[6])
        self.assertIsNone(row[7])
        pending = self._pending("Grok Build")
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0][0], row[0])
        self.assertEqual(pending[0][2], "Course 2 stands staged.")
        self.assertEqual(pending[0][3], ["GR #2249"])
        # Another desk's pending set stays empty: the
        # row stands in exactly the desk its address
        # resolves to.
        self.assertEqual(self._pending("GameRight"), [])

    def test_the_refs_object_form_stands_as_written(self):
        self._address_refactorer()
        row = write_delivery(
            self.db, "desk.notice",
            "The harvest opens.", {"card": "GR #2271"},
            addressee="refactorer")
        self.db.commit()
        self.assertEqual(row[4], {"card": "GR #2271"})
        self.assertEqual(
            self._pending("Refactorer")[0][3],
            {"card": "GR #2271"})

    def test_the_ask_stands_in_the_row_as_written(self):
        # GR #2448's carriage: the ask the write carries
        # stands in the row and reads back whole in the
        # write's own evidence, beside the summary.
        self._address_refactorer()
        row = write_delivery(
            self.db, "desk.notice",
            "The second test's window stands open.",
            ["GR #2271"], ask="Answer on GR #2271 naming"
            " this delivery and the ask it carries.",
            addressee="refactorer")
        self.db.commit()
        self.assertEqual(
            row[7], "Answer on GR #2271 naming this"
            " delivery and the ask it carries.")
        standing = self.db.execute(
            "SELECT ask FROM deliveries WHERE id = %s",
            (row[0],)).fetchone()
        self.assertEqual(
            standing[0], "Answer on GR #2271 naming this"
            " delivery and the ask it carries.")

    def test_a_write_with_no_ask_stands_in_the_notice_form(self):
        # The notice form (GR #2448): no ask carries
        # NULL — the delivery asks for nothing and is
        # filed quietly by design, standing in the
        # pending set exactly as the ask-less rows
        # before the form stood.
        self._address_build()
        row = write_delivery(
            self.db, "desk.notice",
            "A notice, filed quietly.", {},
            addressee="grok-build")
        self.db.commit()
        self.assertIsNone(row[7])
        self.assertEqual(len(self._pending("Grok Build")), 1)

    def test_an_uncommitted_write_stands_nowhere(self):
        self._address_build()
        write_delivery(
            self.db, "desk.notice",
            "Rolled back with its transaction.", {},
            addressee="grok-build")
        self.db.rollback()
        self.assertEqual(self._pending("Grok Build"), [])
