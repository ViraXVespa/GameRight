from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch16_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test16"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class UndatedRecordConditionsPostgresTests(unittest.TestCase):
    """GR #2583's specimens: the layer naming its own
    malformed standing record — a pull request's row
    standing without opened_at past the thirty
    minutes a lost delivery and the catch-up's heal
    run inside (pr-undated), pictured from the row's
    earliest standing fact and fired once through
    the reconciler's pass; silent inside the bound,
    and silent the moment the record stands dated.
    Against one scratch database, in the domain
    suites' form."""

    _scratch = "gr_conditions_test16"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch16_dsn()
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
        self.db.commit()
        self.repo_id = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _fact(self, updated_ago="2 hours"):
        from datetime import datetime, timedelta, timezone

        hours = float(updated_ago.split()[0])
        if updated_ago.endswith("minutes"):
            delta = timedelta(minutes=hours)
        else:
            delta = timedelta(hours=hours)
        updated = datetime.now(timezone.utc) - delta
        return {"state": "completed", "conclusion": "success",
                "updated_at": updated.strftime(
                    "%Y-%m-%dT%H:%M:%SZ"),
                "head_sha": "abc1234"}

    def _pr(self, number=2581, *, opened_at=None, checks=None,
            updated_ago=None):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at, updated_at)"
            " VALUES (%s, %s, 'a specimen pull request', 'open',"
            " 'abc1234', %s::jsonb, %s,"
            " CASE WHEN %s::text IS NULL THEN NULL"
            " ELSE clock_timestamp() - %s::interval END)"
            " RETURNING id",
            (self.repo_id, number, json.dumps(checks or {}),
             opened_at, updated_ago, updated_ago),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _pictured(self, condition):
        return self.db.execute(
            "SELECT row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = %s ORDER BY row_id",
            (condition,),
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self, condition):
        return self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE refs ->> 'condition' = %s",
            (condition,),
        ).fetchall()

    # -- pr-undated --

    def test_an_undated_record_past_the_bound_pictures(self):
        # The bare ensure row's standing form: no
        # opened_at, its first check fact two hours
        # old — PR #2581's span, in specimen form.
        pr = self._pr(checks={"prove": self._fact()})
        rows = self._pictured("pr-undated")
        self.assertEqual([row[0] for row in rows], [pr])
        self.assertIn("GameRight#2581", rows[0][1])
        self.assertIn("no opened_at", rows[0][2])
        self._pass()
        wakes = self._wakes("pr-undated")
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1]["row_id"], pr)
        # The pass fires once: a second pass stands no
        # second wake for the one instance.
        self._pass()
        self.assertEqual(len(self._wakes("pr-undated")), 1)

    def test_an_undated_record_inside_the_bound_is_silent(self):
        # The ordinary delivery race: the ensure row
        # stands minutes old, its PR delivery still
        # in flight — nothing is malformed yet.
        self._pr(checks={"prove": self._fact("10 minutes")})
        self.assertEqual(self._pictured("pr-undated"), [])

    def test_a_dated_record_never_pictures(self):
        self._pr(opened_at="2026-12-22T08:00:00Z",
                 checks={"prove": self._fact()})
        self.assertEqual(self._pictured("pr-undated"), [])

    def test_an_undated_record_with_only_its_updated_at_pictures(self):
        # The fold-era row form: no checks standing,
        # the record's own updated_at the earliest
        # fact it carries.
        self._pr(updated_ago="2 hours")
        rows = self._pictured("pr-undated")
        self.assertEqual(len(rows), 1)

    def test_the_picture_dissolves_when_the_record_stands_dated(self):
        pr = self._pr(checks={"prove": self._fact()})
        self.assertEqual(len(self._pictured("pr-undated")), 1)
        self.db.execute(
            "UPDATE pull_requests SET opened_at ="
            " '2026-12-22T08:00:00Z'::timestamptz WHERE id = %s",
            (pr,))
        self.db.commit()
        self.assertEqual(self._pictured("pr-undated"), [])
