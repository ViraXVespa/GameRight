from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from datetime import timedelta
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402
from gameright.signal.domainwrite.interactions import (  # noqa: E402
    SubjectRefused)
from domainscratchkit import (  # noqa: E402
    base_dsn, create_scratch, drop_scratch, scratch_dsn)
from domainwritekit import DSN_ENV


class UserInteractionsPostgresTests(unittest.TestCase):
    """A user's interactions, landed (GR #3039): the
    landing's own record, its ingress refusal, its
    dedupe, the presence derivation over it, and the
    presence expectation's condition — over a real
    Postgres server. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    standing form.

    The scratch registry carries the owner identity
    in GR #3074's ruled form — a user-kind type and
    the owner's own record under it — because that
    build's record does not stand on the live layer
    yet: this class proves the landing against the
    same shape, as the course's card states."""

    @classmethod
    def setUpClass(cls):
        import uuid

        cls._base = base_dsn()
        cls._scratch = (
            f"gr_interactions_test_{uuid.uuid4().hex[:12]}")
        create_scratch(cls._base, cls._scratch)
        cls.dsn = scratch_dsn(cls._base, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(cls._base, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._plant()
        self.writer = domainwrite.DomainWriter(self.db)
        self.now = self.db.execute(
            "SELECT clock_timestamp()").fetchone()[0]

    def tearDown(self):
        self.db.close()

    # -- the planted population --------------------

    def _plant(self):
        # The owner identity in #3074's ruled form:
        # a user kind in the types table, and the
        # owner's own record in the registry keyspace
        # under it, carrying her recorded login.
        self.db.execute(
            "INSERT INTO surface_types (name, shape)"
            " VALUES ('user', 'local')")
        self.db.execute(
            "INSERT INTO surfaces"
            " (key, shape, desk, credential, type_id, login)"
            " VALUES ('the-owner', 'local', '',"
            " 'github-device',"
            " (SELECT id FROM surface_types"
            "   WHERE name = 'user'), 'ViraXVespa')")
        self.db.commit()

    def _land(self, **over):
        call = {
            "subject": "the-owner",
            "surface": "muse",
            "desk": "GameRight",
            "acted_at": self.now - timedelta(hours=2),
            "source": "on-need-pull",
            "source_ref": "message-1",
        }
        call.update(over)
        return self.writer.user_interaction(**call)

    def _rows(self):
        return self.db.execute(
            "SELECT subject, surface, desk, acted_at,"
            " source, source_ref FROM user_interactions"
            " ORDER BY id").fetchall()

    # -- the specimens ------------------------------

    def test_a_worker_kind_subject_is_refused_at_ingress(self):
        workers_before = self.db.execute(
            "SELECT count(*) FROM workers").fetchone()[0]
        with self.assertRaises(SubjectRefused):
            self._land(subject="muse")
        with self.assertRaises(SubjectRefused):
            self._land(subject="no-such-identity")
        self.assertEqual(self._rows(), [])
        # The refusal mints nothing: no worker row
        # stands for either stated subject.
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers").fetchone()[0],
            workers_before)

    def test_a_landing_stands_with_its_metadata_alone(self):
        self.assertEqual(self._land(), ["user_interactions"])
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        subject, surface, desk, acted_at, source, ref = rows[0]
        self.assertEqual(
            (subject, surface, desk, source, ref),
            ("the-owner", "muse", "GameRight",
             "on-need-pull", "message-1"))
        self.assertEqual(acted_at, self.now - timedelta(hours=2))
        # No content column stands on the record.
        cols = {row[0] for row in self.db.execute(
            "SELECT column_name FROM information_schema.columns"
            " WHERE table_name = 'user_interactions'")}
        self.assertEqual(
            cols, {"id", "subject", "surface", "desk",
                   "acted_at", "landed_at", "source",
                   "source_ref"})

    def test_a_relanding_writes_nothing_twice(self):
        self.assertEqual(self._land(), ["user_interactions"])
        self.assertEqual(self._land(), [])
        self.assertEqual(len(self._rows()), 1)

    def test_presence_derives_from_the_record_alone(self):
        self._land()
        self._land(
            desk=None, source_ref="message-2",
            acted_at=self.now - timedelta(minutes=5))
        rows = self.db.execute(
            'SELECT "user", surface, desk, last_act, at,'
            " source FROM standing_user_presence"
            " ORDER BY at DESC").fetchall()
        self.assertEqual(len(rows), 2)
        newest = rows[0]
        self.assertEqual(newest[0], "ViraXVespa")
        self.assertEqual(newest[1], "muse")
        self.assertIsNone(newest[2])
        self.assertEqual(newest[3], "message-2")
        self.assertEqual(
            newest[4], self.now - timedelta(minutes=5))
        self.assertEqual(newest[5], "on-need-pull")

    def test_the_expectation_pictures_unmet_then_met(self):
        # No observation stands: the expectation
        # pictures unmet, its row the record's own
        # absence (row 0), its since the schema's
        # standing moment.
        rows = self.db.execute(
            "SELECT row_id, key, since FROM"
            " standing_conditions"
            " WHERE condition = 'author-presence-unmet'"
        ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], 0)
        self.assertEqual(rows[0][1], "the-owner")
        # A stale landing leaves the expectation
        # unmet, the since at the gap's opening.
        self._land()
        rows = self.db.execute(
            "SELECT row_id, key, since FROM"
            " standing_conditions"
            " WHERE condition = 'author-presence-unmet'"
        ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0][2], self.now - timedelta(hours=2))
        # A fresh landing meets it: the condition
        # clears from the set.
        self._land(
            source_ref="message-2",
            acted_at=self.now - timedelta(minutes=5))
        rows = self.db.execute(
            "SELECT count(*) FROM standing_conditions"
            " WHERE condition = 'author-presence-unmet'"
        ).fetchone()
        self.assertEqual(rows[0], 0)


if __name__ == "__main__":
    unittest.main()
