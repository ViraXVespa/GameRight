from __future__ import annotations
from domainlanekit import *  # noqa: F401,F403
import json
import os
import unittest
from gameright.signal import domainread, domainschema  # noqa: E402
from gameright.signal.domainread.lane import read_lane  # noqa: E402
from domainlanekit import DSN_ENV


class DomainLanePostgresTests(unittest.TestCase):
    """The lane report's derivation over a real
    Postgres server (GR #2861). The class stands
    only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server the run may create a
    scratch database on; elsewhere it skips with
    the reason named, in the standing form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_lane_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.doc.designdb import schema as design_schema
        from gameright.doc.designdb import stateschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("SET TIME ZONE 'America/New_York'")
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute("DROP SCHEMA IF EXISTS design CASCADE")
        self.db.execute("DROP SCHEMA IF EXISTS state CASCADE")
        self.db.commit()
        domainschema.apply_schema(self.db)
        # The read layer's composed views read the
        # state schema's divergence tables (GR #3146):
        # the divergence families' own setUp form,
        # standing here since GR #3187's course found
        # this family's setUp short of it on the
        # pristine base.
        design_schema.apply(self.db)
        self.db.commit()
        stateschema.apply(self.db)
        self.db.commit()
        domainread.apply_read_layer(self.db)
        self._plant()

    def tearDown(self):
        self.db.close()

    # -- the planted population --------------------

    def _repo(self):
        return self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight')"
            " RETURNING id").fetchone()[0]

    def _issue(self, repo, number, *, parent=None, state="open",
               claimed_by=None):
        return self.db.execute(
            "INSERT INTO issues"
            " (repository_id, number, title, state, parent_id,"
            "  claimed_by, claimed_at)"
            " VALUES (%s, %s, %s, %s, %s, %s,"
            "  CASE WHEN %s::bigint IS NULL THEN NULL"
            "       ELSE '2026-12-30T00:30:00-05:00'::timestamptz"
            "       END)"
            " RETURNING id",
            (repo, number, f"card {number}", state, parent,
             claimed_by, claimed_by)).fetchone()[0]

    def _mark(self, issue, value):
        self.db.execute(
            "INSERT INTO issue_field_values (issue_id, field, value)"
            " VALUES (%s, 'Priority', %s)", (issue, value))

    def _worker(self, name):
        return self.db.execute(
            "INSERT INTO workers (name, kind, standing,"
            " sys_period)"
            " VALUES (%s, 'seat', 'finished',"
            " tstzrange('2026-12-29T00:00:00-05:00'::timestamptz,"
            " NULL))"
            " RETURNING id", (name,)).fetchone()[0]

    def _job(self, worker, issue, *, started, finished):
        self.db.execute(
            "INSERT INTO work_records"
            " (worker_id, issue_id, started_at, finished_at,"
            "  outcome)"
            " VALUES (%s, %s, %s::timestamptz,"
            "  %s::timestamptz, 'landed')",
            (worker, issue, started, finished))

    def _pr(self, repo, number, *, state, head, checks):
        return self.db.execute(
            "INSERT INTO pull_requests"
            " (repository_id, number, title, state, head, checks)"
            " VALUES (%s, %s, %s, %s, %s, %s::jsonb)"
            " RETURNING id",
            (repo, number, f"pr {number}", state, head,
             json.dumps(checks))).fetchone()[0]

    def _checks(self, head, *runs):
        return {
            name: {
                str(1000 + i): {
                    "state": "completed",
                    "suite": 1000 + i,
                    "run_id": 2000 + i,
                    "head_sha": head,
                    "conclusion": conclusion,
                    "started_at": "2026-12-30T01:00:00Z",
                    "updated_at": "2026-12-30T01:05:00Z",
                }
            }
            for i, (name, conclusion) in enumerate(runs)
        }

    def _plant(self):
        repo = self._repo()
        seat = self._worker("gr-lane-seat")
        parent = self._issue(repo, 100)
        # A landed lane card: claimed, worked, and
        # linked to its carrying PR by the landing's
        # verification entry. Its movement stands
        # latest in its session record (an
        # observation past the Job's finish), in
        # GR #2857's form.
        landed = self._issue(repo, 101, parent=parent,
                             state="closed", claimed_by=seat)
        self._mark(landed, "critical")
        self._job(seat, landed,
                  started="2026-12-30T01:00:00-05:00",
                  finished="2026-12-30T01:30:00-05:00")
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, occurred_at, source_key, observed_at)"
            " VALUES ('gr-lane-seat', 'activity',"
            "  '2026-12-30T01:45:00-05:00'::timestamptz,"
            "  'muse:GameRight:gr-lane-seat:activity:1',"
            "  '2026-12-30T01:45:00-05:00'::timestamptz)")
        green = self._pr(
            repo, 201, state="merged", head="aaa",
            checks=self._checks("aaa", ("tests", "success"),
                                ("prove", "success")))
        self.db.execute(
            "INSERT INTO issue_verifications"
            " (issue_id, pull_request_id, merge_sha)"
            " VALUES (%s, %s, 'aaa')", (landed, green))
        # A lane card standing with neither a worker
        # nor a link: both absences stand on its row.
        bare = self._issue(repo, 102, parent=parent,
                           state="closed")
        self._mark(bare, "critical")
        # A lane card whose PR stands open and red.
        red = self._issue(repo, 103, parent=parent,
                          state="open", claimed_by=seat)
        self._mark(red, "critical")
        red_pr = self._pr(
            repo, 202, state="open", head="bbb",
            checks=self._checks("bbb", ("tests", "failure"),
                                ("prove", "success")))
        self.db.execute(
            "INSERT INTO issue_verifications"
            " (issue_id, pull_request_id, merge_sha)"
            " VALUES (%s, %s, 'bbb')", (red, red_pr))
        # Not the lane: a child without the mark, a
        # marked card under another parent, and a
        # marked card standing at the root.
        plain = self._issue(repo, 104, parent=parent)
        self._mark(plain, "high")
        other_parent = self._issue(repo, 200)
        other = self._issue(repo, 105, parent=other_parent)
        self._mark(other, "critical")
        root = self._issue(repo, 106)
        self._mark(root, "critical")
        self.db.commit()

    # -- the derivation, against hand reads --------

    def _view_rows(self, parent_number=100):
        return self.db.execute(
            "SELECT number, state, worker_name,"
            " last_movement, pr_number, pr_state"
            " FROM standing_lane_cards"
            " WHERE parent_repo_name = 'GameRight'"
            " AND parent_number = %s"
            " ORDER BY number", (parent_number,)).fetchall()

    def test_the_population_is_the_marked_children(self):
        rows = self._view_rows()
        self.assertEqual([r[0] for r in rows], [101, 102, 103])

    def test_the_landed_card_states_its_whole_line(self):
        row = self._view_rows()[0]
        self.assertEqual(row[0], 101)
        self.assertEqual(row[1], "closed")
        self.assertEqual(row[2], "gr-lane-seat")
        # The movement is the session record's
        # latest act, not the Job's finish.
        self.assertEqual(row[3].hour, 1)
        self.assertEqual(row[3].minute, 45)
        self.assertEqual(row[4], 201)
        self.assertEqual(row[5], "merged")

    def test_the_bare_card_states_its_absences(self):
        row = self._view_rows()[1]
        self.assertEqual(row[0], 102)
        self.assertIsNone(row[2])
        self.assertIsNone(row[3])
        self.assertIsNone(row[4])
        self.assertIsNone(row[5])

    def test_the_read_composes_the_check_standings(self):
        lane = read_lane(self.db, "ViraXVespa", "GameRight", 100)
        self.assertEqual(lane["parent"]["number"], 100)
        cards = {c["number"]: c for c in lane["cards"]}
        self.assertEqual(sorted(cards), [101, 102, 103])
        self.assertEqual(cards[101]["verdict"]["state"], "green")
        self.assertEqual(
            cards[101]["verdict"]["fields"]["checks"], 2)
        self.assertEqual(cards[103]["verdict"]["state"], "red")
        self.assertEqual(cards[103]["verdict"]["failing"],
                         ["tests"])
        self.assertIsNone(cards[102]["verdict"])

    def test_an_unstanding_parent_answers_empty(self):
        lane = read_lane(self.db, "ViraXVespa", "GameRight", 999)
        self.assertIsNone(lane["parent"])
        self.assertEqual(lane["cards"], [])


if __name__ == "__main__":
    unittest.main()
