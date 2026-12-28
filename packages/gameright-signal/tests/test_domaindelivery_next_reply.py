from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite.deliveries import (
    UnanswerableDelivery, UnenrolledAddress, write_delivery)
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_delivery_test_reply"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ReplyDeliveryPostgresTests(unittest.TestCase):
    """GR #2271 slice 3's specimens: the reply is a
    delivery — a return stands as a delivery addressed
    to the original delivery's sender, derived from
    its row by the write, carrying the original
    delivery's id in its refs under the reply_to key;
    an original standing as no row or standing
    sender-less refuses the reply whole. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_delivery_test_reply"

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

    def _rows(self):
        return self.db.execute(
            "SELECT id, desk, sender, addressee, refs"
            " FROM deliveries ORDER BY id").fetchall()

    def _spoken(self):
        # An addressed delivery standing with a sender:
        # grok-build speaks to muse, in its own name.
        self._enroll_oidc("grok-build")
        self._enroll("muse")
        row = write_delivery(
            self.db, None, "desk.notice",
            "Build speaks to Muse, addressed directly.",
            {"issue": "GameRight#2271"}, sender="grok-build",
            ask="Answer on the shared surface.",
            addressee="muse")
        self.db.commit()
        return row

    def test_a_reply_stands_addressed_to_the_original_sender(self):
        original = self._spoken()
        reply = write_delivery(
            self.db, None, "desk.notice",
            "Muse answers, as its own delivery.", {},
            sender="muse", reply_to=original[0])
        self.db.commit()
        # The reply's address is the original's sender,
        # derived from its row: the row stands addressed
        # to grok-build, at that row's desk, and its refs
        # carry the answered delivery's id.
        self.assertEqual(reply[1], "Grok Build")
        self.assertEqual(reply[6], "muse")
        self.assertEqual(reply[8], "grok-build")
        self.assertEqual(reply[4], {"reply_to": original[0]})
        self.assertEqual(
            self._rows()[-1],
            (reply[0], "Grok Build", "muse", "grok-build",
             {"reply_to": original[0]}))

    def test_a_reply_reads_back_whole_in_the_pending_set(self):
        import psycopg

        from gameright.signal.publish.domain_serve_reads import (
            DomainServeReads)

        class _Reads(DomainServeReads):
            def _connect(self_inner):
                return psycopg.connect(self.dsn)

        original = self._spoken()
        reply = write_delivery(
            self.db, None, "desk.notice",
            "The answer, standing in the pending set.", {},
            sender="muse", reply_to=original[0])
        self.db.commit()
        # The addressed surface's pending set presents
        # the reply as a delivery: read by the original
        # sender's key, the reply stands with its sender,
        # its addressee, and its link in refs.
        pending = _Reads().deliveries("grok-build")
        self.assertEqual([row["id"] for row in pending],
                         [reply[0]])
        presented = pending[0]
        self.assertEqual(presented["sender"], "muse")
        self.assertEqual(presented["addressee"], "grok-build")
        self.assertEqual(presented["refs"],
                         {"reply_to": original[0]})
        self.assertIsNone(presented["ask"])

    def test_a_reply_answers_a_persona_in_its_own_name(self):
        # The persona speaks (its stamp standing by its
        # host's presentation) and the answer returns to
        # the persona itself, at the relay desk.
        self._enroll("grok-bot")
        self.assertTrue(self._enroll_personas_of("grok-bot"))
        self._enroll("muse")
        original = write_delivery(
            self.db, None, "desk.notice",
            "GraphPaw speaks to Muse directly.", {},
            sender="graphpaw", addressee="muse")
        self.db.commit()
        reply = write_delivery(
            self.db, None, "desk.notice",
            "The answer, addressed back to GraphPaw.", {},
            sender="muse", reply_to=original[0])
        self.db.commit()
        self.assertEqual(reply[1], "Refactorer")
        self.assertEqual(reply[8], "graphpaw")
        self.assertEqual(reply[4], {"reply_to": original[0]})

    def test_a_reply_to_a_sender_less_delivery_is_refused(self):
        # The crossing's form: a desk-form write stands
        # sender-less, and names no surface to answer to.
        original = write_delivery(
            self.db, "Refactorer", "desk.notice",
            "The crossing's form, sender-less.", {})
        self.db.commit()
        with self.assertRaises(UnanswerableDelivery):
            write_delivery(
                self.db, None, "desk.notice",
                "An answer with nowhere to stand.", {},
                reply_to=original[0])
        self.db.rollback()
        self.assertEqual(len(self._rows()), 1)

    def test_a_reply_to_no_standing_row_is_refused(self):
        with self.assertRaises(UnanswerableDelivery):
            write_delivery(
                self.db, None, "desk.notice",
                "An answer to a delivery that never stood.",
                {}, reply_to=999999)
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_disagreeing_address_beside_a_reply_is_refused(self):
        original = self._spoken()
        with self.assertRaises(UnanswerableDelivery):
            write_delivery(
                self.db, None, "desk.notice",
                "An answer addressed somewhere else.", {},
                addressee="muse", reply_to=original[0])
        self.db.rollback()
        self.assertEqual(len(self._rows()), 1)
        # The derived address, restated beside the reply,
        # stands.
        reply = write_delivery(
            self.db, None, "desk.notice",
            "An answer addressed to its speaker.", {},
            addressee="grok-build", reply_to=original[0])
        self.db.commit()
        self.assertEqual(reply[8], "grok-build")

    def test_a_reply_whose_speaker_stood_unenrolled_refuses(self):
        original = self._spoken()
        # The original's sender is revoked after it
        # spoke: its key no longer stands enrolled, and
        # the standing address path refuses the reply.
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = NULL,"
            " verifier_hash = NULL WHERE key = 'grok-build'")
        self.db.commit()
        with self.assertRaises(UnenrolledAddress):
            write_delivery(
                self.db, None, "desk.notice",
                "An answer to a speaker no longer enrolled.",
                {}, reply_to=original[0])
        self.db.rollback()
        self.assertEqual(len(self._rows()), 1)

    def test_the_reply_carries_the_writers_own_refs_beside_the_link(self):
        original = self._spoken()
        reply = write_delivery(
            self.db, None, "desk.notice",
            "An answer carrying its own refs.", {"issue": 2271},
            reply_to=original[0])
        self.db.commit()
        self.assertEqual(
            reply[4], {"issue": 2271, "reply_to": original[0]})

    def test_the_notice_form_and_plain_writes_stand_unchanged(self):
        original = self._spoken()
        # A reply with no ask stands in the notice form.
        reply = write_delivery(
            self.db, None, "desk.notice",
            "An answer that asks for nothing.", {},
            reply_to=original[0])
        self.db.commit()
        self.assertIsNone(reply[7])
        # A plain write carries no reply link.
        plain = write_delivery(
            self.db, "Refactorer", "desk.notice",
            "The crossing's form, no answer in it.", {})
        self.db.commit()
        self.assertEqual(plain[4], {})


if __name__ == "__main__":
    unittest.main()
