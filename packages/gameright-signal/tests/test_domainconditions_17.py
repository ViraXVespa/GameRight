from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from datetime import datetime, timedelta, timezone
from gameright.signal import domainread, domainschema
from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


def _stamp(ago: timedelta) -> str:
    moment = datetime.now(timezone.utc) - ago
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class SupersededCheckConditionsPostgresTests(unittest.TestCase):
    """GR #2923's specimens: a completed check run
    superseded by a successor — a run of the same
    name on the same head that started after
    its completion — stands displaced in the
    layer's compositions: the conditions' failing
    sets judge standing facts alone, and the
    verdict composes the successor's word. The
    specimen pair is WDB PR #466's shape (a settled
    failure in one suite generation, its successor
    generation's success beside it in the record);
    the concurrent pair beside it — a green that
    started before the failure completed — is
    issue #865's case and displaces nothing.
    Against one scratch database, in the domain
    suites' form."""

    _scratch = "gr_conditions_test17"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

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
        self.addCleanup(self.db.close)

    def _fact(self, *, conclusion="success", suite=1,
              run_id=101, started_ago=timedelta(hours=3),
              updated_ago=timedelta(hours=2, minutes=55),
              head_sha="abc1234"):
        return {
            "state": "completed", "conclusion": conclusion,
            "suite": suite, "run_id": run_id,
            "started_at": _stamp(started_ago),
            "updated_at": _stamp(updated_ago),
            "head_sha": head_sha,
        }

    def _pair(self, *, concurrent=False):
        """The specimen record: caps under two suite
        generations — the elder generation's settled
        failure, the successor generation's success.
        In the concurrent shape the success started
        before the failure completed."""
        failure = self._fact(
            conclusion="failure", suite=111, run_id=201,
            started_ago=timedelta(hours=3),
            updated_ago=timedelta(hours=2, minutes=55)
            if not concurrent else timedelta(hours=2))
        success = self._fact(
            conclusion="success", suite=222, run_id=202,
            started_ago=timedelta(hours=2, minutes=30)
            if concurrent else timedelta(hours=2),
            updated_ago=timedelta(hours=1, minutes=55))
        return {"caps": {"111": failure, "222": success}}

    def _pr(self, number=466, *, checks=None, armed=None):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at, draft,"
            " armed, updated_at) VALUES (%s, %s, 'a specimen"
            " pull request', 'open', 'abc1234', %s::jsonb,"
            " clock_timestamp() - interval '4 hours', false,"
            " %s, clock_timestamp() - interval '4 hours')"
            " RETURNING id",
            (self.repo_id, number, json.dumps(checks or {}),
             armed),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _pictured(self, condition, row_id):
        return self.db.execute(
            "SELECT row_id FROM standing_conditions"
            " WHERE condition = %s AND row_id = %s",
            (condition, row_id),
        ).fetchall()

    # -- the conditions' failing sets --

    def test_a_superseded_failure_pictures_no_red_condition(self):
        pr = self._pr(checks=self._pair())
        self.assertEqual(self._pictured("stale-course", pr), [])
        self.assertEqual(self._pictured("pr-red-standing", pr), [])

    def test_the_unsucceeded_failure_still_pictures(self):
        failure = self._fact(conclusion="failure", suite=111,
                             run_id=201)
        pr = self._pr(checks={"caps": {"111": failure}})
        self.assertEqual(len(self._pictured("stale-course", pr)), 1)
        self.assertEqual(
            len(self._pictured("pr-red-standing", pr)), 1)

    def test_a_superseded_failure_reads_green_unlanded(self):
        pr = self._pr(checks=self._pair(), armed=True)
        self.assertEqual(
            len(self._pictured("pr-green-unlanded", pr)), 1)

    def test_a_concurrent_pair_still_pictures_red(self):
        pr = self._pr(checks=self._pair(concurrent=True))
        self.assertEqual(len(self._pictured("stale-course", pr)), 1)
        self.assertEqual(
            len(self._pictured("pr-red-standing", pr)), 1)

    # -- the verdict composition --

    def test_the_verdict_composes_the_successor(self):
        self._pr(checks=self._pair())
        out = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 466)
        self.assertEqual(out["state"], "green")
        self.assertEqual(out["failing"], [])

    def test_the_verdict_holds_a_concurrent_failure(self):
        self._pr(checks=self._pair(concurrent=True))
        out = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 466)
        self.assertEqual(out["state"], "red")
        self.assertEqual(out["failing"], ["caps"])
