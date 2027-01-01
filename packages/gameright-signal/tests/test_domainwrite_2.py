from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainschema, domainwrite  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from domainwritekit import DSN_ENV, REPO, _issue, _payload
from test_domainwrite_3 import DomainWritePostgres_part2
from test_domainwrite_4 import DomainWritePostgres_part3
from test_domainwrite_5 import DomainWritePostgres_part4
from test_domainwrite_6 import DomainWritePostgres_part5
from test_domainwrite_7 import DomainWritePostgres_part6
from test_domainwrite_8 import DomainWritePostgres_part7
from test_domainwrite_next_resourcebinding import DomainWritePostgres_part8
from test_domainwrite_next_doors import DomainWritePostgres_part9
from test_domainwrite_next_openedat import DomainWritePostgres_part10
from test_domainwrite_next_assignment import DomainWritePostgres_part11
from test_domainwrite_next_notices import DomainWritePostgres_part12


class DomainWritePostgresTests(unittest.TestCase, DomainWritePostgres_part2, DomainWritePostgres_part3, DomainWritePostgres_part4, DomainWritePostgres_part5, DomainWritePostgres_part6, DomainWritePostgres_part7, DomainWritePostgres_part8, DomainWritePostgres_part9, DomainWritePostgres_part10, DomainWritePostgres_part11, DomainWritePostgres_part12):
    """The write side over a real Postgres server, in the
    domain schema tests' standing form: the class stands
    only where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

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

        cls._scratch = f"gr_write_test_{uuid.uuid4().hex[:12]}"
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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.writer = domainwrite.DomainWriter(self.db)

    def tearDown(self):
        self.db.close()

    # -- small standing reads --

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _all(self, sql, params=()):
        return self.db.execute(sql, params).fetchall()

    def _count(self, table):
        return self._one(f"SELECT count(*) FROM {table}")[0]

    def _seed_issue(self, number=1765):
        return self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(number)))

    # -- the GitHub ingress: issues --

    def test_issue_webhook_upserts_and_redelivery_noops(self):
        self._seed_issue()
        row = self._one(
            "SELECT title, state, milestone FROM issues WHERE number = 1765")
        self.assertEqual(row, ("the write side", "open", "Signaling"))
        # The same delivery again: an update in place,
        # never a second record, never an error.
        self._seed_issue()
        self.assertEqual(self._count("issues"), 1)
        # A state change lands from its own delivery.
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(state="closed")))
        self.assertEqual(
            self._one("SELECT state FROM issues WHERE number = 1765")[0],
            "closed")

    def test_issue_labels_replace_whole(self):
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(labels=("a", "b"))))
        self.writer.github_webhook(
            "issues", _payload("labeled", issue=_issue(labels=("b", "c")),
                               label={"name": "c"}))
        labels = [r[0] for r in self.db.execute(
            "SELECT label FROM issue_labels ORDER BY label").fetchall()]
        self.assertEqual(labels, ["b", "c"])

    # -- the GitHub ingress: claims from comments --

    def _comment_payload(self, body, author="ViraXVespa", number=1765):
        return _payload(
            "created", issue=_issue(number),
            comment={"id": 4242, "body": body,
                     "user": {"login": author},
                     "created_at": "2026-12-22T08:30:00Z",
                     "html_url": f"https://github.com/{REPO}/issues/{number}#issuecomment-4242"})


    # -- the GitHub ingress: pull requests and checks --

    def _pr(self, number=1771, state="open", merged=False, sha="abc1234"):
        return {"number": number, "title": "the write side's PR",
                "state": state, "merged": merged,
                "merged_at": "2026-12-22T10:00:00Z" if merged else None,
                "merge_commit_sha": "def5678" if merged else None,
                "head": {"sha": sha}, "draft": False,
                "html_url": f"https://github.com/{REPO}/pull/{number}",
                "created_at": "2026-12-22T08:00:00Z",
                "updated_at": "2026-12-22T08:05:00Z"}


    # -- the GitHub ingress: relations as signals --


    # -- the per-surface writers --

    def _worker_event(self, kind, at, **kw):
        return make_event(
            kind, occurred_at=at, observed_at=at, provenance="observed",
            source_key=f"test:{kind}:{at}", source_record={},
            ingress="surfacemonitor", **kw)


    # -- the finish clears the worker's claims (GR #1823) --

    def _claim_for(self, worker, number):
        body = (f"Claimant: {worker}\n"
                "Expected next movement: the build lands\n"
                "By when: 2026-12-22 12:00 CST\n")
        return self.writer.github_webhook(
            "issue_comment", self._comment_payload(body, number=number))

    def _finish(self, worker="gr-seat-a", number=1765, at=2000.0):
        return self.writer.worker_event(self._worker_event(
            "worker.finished", at, worker=worker,
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#{number}",
                  "proof_ref": "PR #1825"}))


    # -- the launcher's terminal write (GR #1822) --------

    def _start_and_claim(self):
        self._seed_issue()
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""}, label="x"))
        self._claim_for("gr-seat-a", 1765)


    # -- parentage: the flat form's derivation (GR #1817) --

    def _desk_root(self, desk="GameRight"):
        """A desk root standing in the workers table: the
        desk's own start, which joins nothing — a root is
        its own, and the derivation never joins a worker
        to itself."""
        self.writer.worker_event(self._worker_event(
            "worker.started", 900.0, worker=desk, sub_contact=desk,
            refs={"issue_ref": "", "parent": ""}))
        row = self._one(
            "SELECT id, parent_id FROM workers WHERE name = %s", (desk,))
        self.assertIsNone(row[1])
        return row[0]


    # -- the Resource Monitor's writers --

    def _record(self, **kw):
        record = {"id": "job-1", "title": "the suite", "class": "suite",
                  "submitted_by": "main", "issue": f"{REPO}#1765",
                  "door": "signal.system", "status": "queued",
                  "submitted_at": "2026-12-22T08:00:00-06:00",
                  "started_at": None, "finished_at": None,
                  "exit_code": None}
        record.update(kw)
        return record


    # -- NOTIFY at commit --
