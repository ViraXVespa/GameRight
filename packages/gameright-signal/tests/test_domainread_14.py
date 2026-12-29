from __future__ import annotations
from domainconditionskit import DSN
import json
import threading
import unittest
from gameright.signal import domainread, domainschema, domainwrite
from gameright.signal.githubadapter import parse_ts


def _fact(state="completed", conclusion="success",
          updated_at="2026-12-28T10:00:00Z", head_sha="abc1234"):
    return {"state": state, "conclusion": conclusion,
            "updated_at": updated_at, "head_sha": head_sha}


class HeadlessStaleTests(unittest.TestCase):
    """The headless lag judgement (GR #2535, leg A),
    pure over the row's carried evidence: the
    specimen's shape, and the shapes that must not
    fire."""

    def test_the_specimen_shape_reads_stale(self):
        # PR #2531's shape: the row's movements stand
        # from its opening; hours pass; no head.
        checks = [_fact(updated_at="2026-12-28T10:05:00Z")]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertTrue(domainread.headless_stale(
            checks, "2026-12-28T10:00:00Z", None, now))

    def test_a_young_row_is_not_stale(self):
        checks = [_fact(updated_at="2026-12-28T11:58:00Z")]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertFalse(domainread.headless_stale(
            checks, "2026-12-28T11:57:00Z", None, now))

    def test_the_bound_is_a_bound(self):
        checks = [_fact(updated_at="2026-12-28T11:50:00Z")]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertFalse(domainread.headless_stale(
            checks, "2026-12-28T11:50:00Z", None, now))
        self.assertTrue(domainread.headless_stale(
            checks, "2026-12-28T11:50:00Z", None, now + 1.0))

    def test_a_later_movement_does_not_rearm_the_wait(self):
        # The earliest standing moment measures: a
        # check fact landing inside the bound does not
        # restart the head's wait.
        checks = [_fact(updated_at="2026-12-28T11:59:00Z")]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertTrue(domainread.headless_stale(
            checks, "2026-12-28T10:00:00Z", None, now))

    def test_no_readable_stamp_carries_no_age(self):
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertFalse(domainread.headless_stale(
            [], None, None, now))
        self.assertFalse(domainread.headless_stale(
            [_fact(updated_at="")], "", None, now))

    def test_the_row_form_of_checks_reads_the_same(self):
        # The row's jsonb (a mapping) and the verdict's
        # carried list are the one evidence in two
        # shapes.
        checks = {"tests": _fact(
            updated_at="2026-12-28T10:05:00Z")}
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertTrue(domainread.headless_stale(
            checks, None, None, now))


class StateStaleTests(unittest.TestCase):
    """The state lag judgement (GR #2535, leg A),
    pure over the judged runs."""

    def _run(self, name, state, updated_at, conclusion=None):
        return {"name": name, "state": state,
                "conclusion": conclusion,
                "updated_at": updated_at,
                "head_sha": "abc1234"}

    def test_a_settled_old_head_reads_stale(self):
        runs = [
            self._run("tests", "completed",
                      "2026-12-28T10:00:00Z", "success"),
            self._run("prove", "completed",
                      "2026-12-28T10:02:00Z", "success"),
        ]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertTrue(domainread.state_stale(runs, now))

    def test_an_unsettled_head_is_not_a_state_lag(self):
        runs = [
            self._run("tests", "completed",
                      "2026-12-28T10:00:00Z", "success"),
            self._run("prove", "in_progress",
                      "2026-12-28T10:02:00Z"),
        ]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertFalse(domainread.state_stale(runs, now))

    def test_a_young_settlement_is_not_stale(self):
        runs = [self._run("tests", "completed",
                          "2026-12-28T11:58:00Z", "success")]
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertFalse(domainread.state_stale(runs, now))

    def test_no_runs_and_no_stamps_read_not_stale(self):
        now = parse_ts("2026-12-28T12:00:00Z")
        self.assertFalse(domainread.state_stale([], now))
        runs = [self._run("tests", "completed", "", "success")]
        self.assertFalse(domainread.state_stale(runs, now))


def _scratch14_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_read_test14"))


from gameright.signal.publish.domain_serve_reads import \
    DomainServeReads


class _Serve(DomainServeReads):
    """The serve's reads over the scratch database,
    in the standing serve's own shape: a connect
    factory, a writer over its own connection, and
    the write lock."""

    def __init__(self, dsn):
        import psycopg

        from gameright.signal.domainwrite import DomainWriter

        self._dsn = dsn
        self._write_lock = threading.Lock()
        self._write_db = psycopg.connect(dsn)
        self._writer = DomainWriter(self._write_db)

    def _connect(self):
        import psycopg

        return psycopg.connect(self._dsn)


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DerivedPullPostgresTests(unittest.TestCase):
    """GR #2535's specimens (leg A): the verdict
    lag's derived record — a headless row gaining
    its head through the standing upsert, a settled
    row refusing the derived write, an absent row
    created whole — and the serve's cure composing
    the verdict again from the cured record. Against
    one scratch database, in the domain suites'
    form."""

    _scratch = "gr_read_test14"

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
        self.writer = domainwrite.DomainWriter(self.db)
        self.serve = _Serve(self.dsn)
        self.addCleanup(self.db.close)
        self.addCleanup(self.serve._write_db.close)

    def _pr(self, number=2531, *, state="open", head="",
            checks=None, opened_ago="3 hours"):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at)"
            " VALUES (%s, %s, 'a specimen pull request', %s,"
            " %s, %s::jsonb,"
            " clock_timestamp() - %s::interval)"
            " RETURNING id",
            (self.repo_id, number, state, head,
             json.dumps(checks or {}), opened_ago),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _record(self, number=2531, *, state="open",
                head="abc1234", merged_at=None):
        return {
            "number": number, "title": "the live record",
            "state": state, "head": {"sha": head},
            "created_at": "2026-12-28T09:00:00Z",
            "updated_at": "2026-12-28T12:30:00Z",
            "merged_at": merged_at, "draft": False,
            "auto_merge": {"enabled_by": {"login": "seat"}},
        }

    def test_a_headless_row_gains_its_head(self):
        pr = self._pr(checks={"tests": _fact()})
        landed = self.writer.land_derived_pull(
            "ViraXVespa/GameRight", 2531, self._record(),
            parse_ts("2026-12-28T12:30:00Z"))
        self.assertEqual(landed, ["pull_request.derived"])
        row = self.db.execute(
            "SELECT head, state FROM pull_requests"
            " WHERE id = %s", (pr,)).fetchone()
        self.assertEqual(row, ("abc1234", "open"))
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 2531)
        self.assertEqual(verdict["state"], "green")

    def test_a_settled_row_refuses_the_derived_write(self):
        pr = self._pr(state="merged", head="abc1234")
        landed = self.writer.land_derived_pull(
            "ViraXVespa/GameRight", 2531,
            self._record(state="open", head="fff9999"),
            parse_ts("2026-12-28T12:30:00Z"))
        self.assertEqual(landed, [])
        row = self.db.execute(
            "SELECT head, state FROM pull_requests"
            " WHERE id = %s", (pr,)).fetchone()
        self.assertEqual(row, ("abc1234", "merged"))

    def test_a_record_naming_another_number_lands_nothing(self):
        self._pr()
        landed = self.writer.land_derived_pull(
            "ViraXVespa/GameRight", 2531,
            self._record(number=9999),
            parse_ts("2026-12-28T12:30:00Z"))
        self.assertEqual(landed, [])

    def test_an_absent_row_is_created_whole(self):
        landed = self.writer.land_derived_pull(
            "ViraXVespa/GameRight", 2560,
            self._record(number=2560, state="closed",
                         merged_at="2026-12-28T12:00:00Z"),
            parse_ts("2026-12-28T12:30:00Z"))
        self.assertEqual(landed, ["pull_request.derived"])
        row = self.db.execute(
            "SELECT head, state FROM pull_requests"
            " WHERE number = 2560").fetchone()
        self.assertEqual(row, ("abc1234", "merged"))

    def test_the_headless_answer_carries_its_evidence(self):
        self._pr(checks={"tests": _fact()})
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 2531)
        self.assertEqual(verdict["state"], "unknown")
        self.assertIsNotNone(verdict["opened_at"])

    def _patch_source(self, record):
        import gameright.signal.github_live as live

        calls = []

        class _Fake:
            def pull_for(self, repo, number):
                calls.append((repo, number))
                return record

        original = live.GhCliSource
        live.GhCliSource = _Fake
        self.addCleanup(
            setattr, live, "GhCliSource", original)
        return calls

    def test_the_serve_cures_a_headless_row(self):
        self._pr(checks={"tests": _fact()})
        self._patch_source(self._record())
        verdict = self.serve.pr_verdict(
            "ViraXVespa", "GameRight", 2531)
        self.assertEqual(verdict["state"], "green")
        self.assertTrue(any(
            "derived" in line and "2535" in line
            for line in verdict["lines"]))

    def test_the_serve_leaves_a_young_headless_row(self):
        from datetime import datetime, timezone

        young = datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
        self._pr(checks={"tests": _fact(updated_at=young)},
                 opened_ago="1 minute")
        calls = self._patch_source(self._record())
        verdict = self.serve.pr_verdict(
            "ViraXVespa", "GameRight", 2531)
        self.assertEqual(verdict["state"], "unknown")
        self.assertEqual(calls, [])

    def test_the_serve_lands_an_absent_row(self):
        self._patch_source(self._record(
            number=2560, state="closed",
            merged_at="2026-12-28T12:00:00Z"))
        verdict = self.serve.pr_verdict(
            "ViraXVespa", "GameRight", 2560)
        self.assertEqual(verdict["pr_state"], "merged")
        self.assertTrue(verdict["merged"])

    def test_a_failed_live_read_leaves_the_verdict(self):
        self._pr(checks={"tests": _fact()})
        self._patch_source(None)
        verdict = self.serve.pr_verdict(
            "ViraXVespa", "GameRight", 2531)
        self.assertEqual(verdict["state"], "unknown")
        self.assertFalse(any(
            "2535" in line for line in verdict["lines"]))

    def test_the_serve_cures_a_green_row_standing_open(self):
        checks = {"tests": _fact(
            updated_at="2026-12-28T10:00:00Z")}
        # The settlement stands hours old on the row's
        # own stamps: opened three hours ago, its one
        # fact stamped then.
        self._pr(state="open", head="abc1234", checks=checks)
        self._patch_source(self._record(
            state="closed",
            merged_at="2026-12-28T10:05:00Z"))
        verdict = self.serve.pr_verdict(
            "ViraXVespa", "GameRight", 2531)
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["pr_state"], "merged")
        self.assertTrue(verdict["merged"])
