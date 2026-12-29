from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch14_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test14"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class OpeningConditionsPostgresTests(unittest.TestCase):
    """GR #2534's specimens (leg 2): the opening's
    failure class standing pictured — an open pull
    request settled red on claim-check past the
    standing hour (claim-check-red), and an open,
    non-draft pull request standing unarmed past
    the standing hour from its opening (pr-unarmed)
    — each firing once through the reconciler's
    pass, in the delivery family's form. The write
    leg's fold stands proved in the write family's
    own specimens; here the rows are stood directly,
    as the layer's consumers read them. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_conditions_test14"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch14_dsn()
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

    def _pr(self, number=3056, *, state="open", head="abc1234",
            checks=None, opened_ago="3 hours", draft=False,
            armed=None, armed_ago=None):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at, draft,"
            " armed, armed_at) VALUES (%s, %s, 'a specimen"
            " pull request', %s, %s, %s::jsonb,"
            " clock_timestamp() - %s::interval, %s, %s,"
            " CASE WHEN %s::text IS NULL THEN NULL"
            " ELSE clock_timestamp() - %s::interval END)"
            " RETURNING id",
            (self.repo_id, number, state, head,
             json.dumps(checks or {}), opened_ago, draft, armed,
             armed_ago, armed_ago),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _fact(self, *, state="completed", conclusion="failure",
              updated_ago="2 hours", head_sha="abc1234"):
        from datetime import datetime, timedelta, timezone

        updated = datetime.now(timezone.utc) - timedelta(
            hours=float(updated_ago.split()[0]))
        return {"state": state, "conclusion": conclusion,
                "updated_at": updated.strftime(
                    "%Y-%m-%dT%H:%M:%SZ"),
                "head_sha": head_sha}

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
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition' = %s ORDER BY id",
            (condition,),
        ).fetchall()

    # -- claim-check-red --

    def test_a_settled_claim_red_past_the_hour_stands_pictured(self):
        row = self._pr(checks={
            "claim-check": self._fact(),
            "prove": self._fact(conclusion="success"),
        })
        pictured = self._pictured("claim-check-red")
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0], row)
        self.assertEqual(
            pictured[0][1], "ViraXVespa/GameRight#3056")
        ground = pictured[0][2]
        self.assertIn("claim-check", ground)
        self.assertIn("standing hour", ground)
        self.assertIsNotNone(pictured[0][3])

    def test_the_pass_fires_once_per_instance(self):
        # Armed, so the arming branch stands silent.
        # The pass's firing list is the whole pass's —
        # a settled-red head also stands under
        # stale-course's eye, in its own kind — so
        # this branch's once is read on its own wakes.
        row = self._pr(checks={"claim-check": self._fact()},
                       armed=True, armed_ago="2 hours")
        result = self._pass()
        self.assertIn("ViraXVespa/GameRight#3056", result.fired)
        wakes = self._wakes("claim-check-red")
        self.assertEqual(len(wakes), 1)
        self.assertEqual(
            wakes[0][1]["condition"], "claim-check-red")
        self._pass()
        self.assertEqual(len(self._wakes("claim-check-red")), 1)

    def test_a_claim_red_inside_the_hour_is_silence(self):
        self._pr(checks={
            "claim-check": self._fact(updated_ago="0.5 hours")},
            armed=True, armed_ago="1 hours")
        self.assertEqual(self._pictured("claim-check-red"), [])
        self._pass()
        self.assertEqual(self._wakes("claim-check-red"), [])

    def test_an_unsettled_head_is_silence(self):
        # The claim fact stands completed and red past
        # the hour, but another fact on the head still
        # runs: the head has not settled, and the
        # branch judges settled heads alone.
        self._pr(checks={
            "claim-check": self._fact(),
            "prove": self._fact(state="in_progress",
                                conclusion=None),
        })
        self.assertEqual(self._pictured("claim-check-red"), [])

    def test_a_cured_claim_never_pictures(self):
        self._pr(checks={
            "claim-check": self._fact(conclusion="success"),
            "prove": self._fact(conclusion="success"),
        })
        self.assertEqual(self._pictured("claim-check-red"), [])

    def test_another_heads_claim_red_is_not_this_heads(self):
        self._pr(checks={
            "claim-check": self._fact(head_sha="def5678"),
            "prove": self._fact(conclusion="success"),
        })
        self.assertEqual(self._pictured("claim-check-red"), [])

    def test_a_red_on_another_check_alone_does_not_picture(self):
        self._pr(checks={
            "prove": self._fact(),
            "tests": self._fact(conclusion="success"),
        })
        self.assertEqual(self._pictured("claim-check-red"), [])

    def test_the_kind_does_not_escalate(self):
        self._pr(checks={
            "claim-check": self._fact(updated_ago="5 hours")})
        self._pass()
        self._pass()
        wakes = self._wakes("claim-check-red")
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][1])

    # -- pr-unarmed --

    def test_an_unarmed_ready_pr_past_the_hour_stands_pictured(self):
        row = self._pr(opened_ago="3 hours", armed=False)
        pictured = self._pictured("pr-unarmed")
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0], row)
        self.assertEqual(
            pictured[0][1], "ViraXVespa/GameRight#3056")
        ground = pictured[0][2]
        self.assertIn("no auto-merge armed", ground)
        self.assertIn("not a draft", ground)
        opened = self.db.execute(
            "SELECT opened_at FROM pull_requests WHERE id = %s",
            (row,),
        ).fetchone()[0]
        self.assertEqual(pictured[0][3], opened)

    def test_an_unstated_arming_is_no_arming_standing(self):
        self._pr(opened_ago="3 hours", armed=None)
        self.assertEqual(len(self._pictured("pr-unarmed")), 1)

    def test_the_pass_fires_once_and_does_not_escalate(self):
        self._pr(opened_ago="5 hours", armed=False)
        result = self._pass()
        self.assertIn("ViraXVespa/GameRight#3056", result.fired)
        self._pass()
        wakes = self._wakes("pr-unarmed")
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][1])

    def test_an_unarmed_pr_inside_the_hour_is_silence(self):
        self._pr(opened_ago="0.5 hours", armed=False)
        self.assertEqual(self._pictured("pr-unarmed"), [])
        self._pass()
        self.assertEqual(self._wakes("pr-unarmed"), [])

    def test_a_draft_never_pictures(self):
        # The load-bearing exclusion: the house's own
        # form holds drafts across check-in spans
        # longer than the bound, unarmed by design.
        self._pr(opened_ago="5 hours", draft=True, armed=False)
        self.assertEqual(self._pictured("pr-unarmed"), [])

    def test_an_armed_pr_never_pictures(self):
        self._pr(opened_ago="5 hours", armed=True,
                 armed_ago="4 hours")
        self.assertEqual(self._pictured("pr-unarmed"), [])

    def test_a_merged_pr_never_pictures(self):
        self._pr(state="merged", opened_ago="5 hours",
                 armed=False)
        self.assertEqual(self._pictured("pr-unarmed"), [])

    # -- the write leg on a schema that already stands --

    def test_the_fragment_carries_the_columns_onto_a_standing_schema(self):
        # The schema stood by the spec, the columns
        # dropped back off both tables — the standing
        # database's form when the fragment lands —
        # and the adoption re-run: the plan's probes
        # read the absence and the fragment's ensures
        # stand the columns again, live and twin. The
        # act runs on the schema alone, in the
        # adoption's own order (the schema step
        # applies the landed schema before the read
        # layer re-states its views over it).
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.db.commit()
        self.db.execute(
            "ALTER TABLE pull_requests DROP COLUMN armed_at")
        self.db.execute(
            "ALTER TABLE pull_requests DROP COLUMN armed")
        self.db.execute(
            "ALTER TABLE pull_requests DROP COLUMN draft")
        self.db.execute(
            "ALTER TABLE pull_requests_history"
            " DROP COLUMN armed_at")
        self.db.execute(
            "ALTER TABLE pull_requests_history DROP COLUMN armed")
        self.db.execute(
            "ALTER TABLE pull_requests_history DROP COLUMN draft")
        # The standing record restated to the previous
        # build's form — the live shape of a database
        # the landed schema reaches: its record names
        # the build that stood it, not this one, so
        # the adoption takes the plan's path and the
        # probes judge each statement against the
        # standing.
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'the previous build',"
            " statements = statements - 1")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.db.commit()
        for table in ("pull_requests", "pull_requests_history"):
            cols = {r[0] for r in self.db.execute(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = %s", (table,)).fetchall()}
            self.assertTrue(
                {"draft", "armed", "armed_at"} <= cols, table)


if __name__ == "__main__":
    unittest.main()
