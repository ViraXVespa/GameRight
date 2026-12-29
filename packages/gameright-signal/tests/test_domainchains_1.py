from __future__ import annotations
from domainchainformkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainchains, domainread, domainschema  # noqa: E402
from domainchainformkit import DSN_ENV, REPO
from test_domainchains_2 import DomainChainsPostgres_part2
from test_domainchains_3 import DomainChainsPostgres_part3


class DomainChainsPostgresTests(unittest.TestCase, DomainChainsPostgres_part2, DomainChainsPostgres_part3):
    """The chain record over a real Postgres server
    (GR #2575). The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    standing form."""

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

        cls._scratch = f"gr_chains_test_{uuid.uuid4().hex[:12]}"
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
        domainread.apply_read_layer(self.db)
        self.repo = self._repo()

    def tearDown(self):
        self.db.close()

    # -- standing fixtures -------------------------

    def _repo(self):
        return self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]

    def _worker(self, name="seat-a"):
        return self.db.execute(
            "INSERT INTO workers (name) VALUES (%s) RETURNING id",
            (name,),
        ).fetchone()[0]

    def _issue(self, number, state="open", claimed=False):
        from datetime import datetime, timezone

        holder = self._worker(f"holder-{number}") if claimed else None
        taken = datetime.now(timezone.utc) if claimed else None
        return self.db.execute(
            "INSERT INTO issues"
            " (repository_id, number, title, state, claimed_by, claimed_at)"
            " VALUES (%s, %s, 'the work', %s, %s, %s)"
            " RETURNING id",
            (self.repo, number, state, holder, taken),
        ).fetchone()[0]

    def _pr(self, number, state="open", worked=False):
        worker = self._worker(f"pr-{number}") if worked else None
        return self.db.execute(
            "INSERT INTO pull_requests"
            " (repository_id, number, title, state, worker_id)"
            " VALUES (%s, %s, 'the landing', %s, %s) RETURNING id",
            (self.repo, number, state, worker),
        ).fetchone()[0]

    def _ref(self, kind, number, repo=REPO):
        return {"kind": kind, "repo": repo, "number": number}

    def _composition(self, legs, joints=(), name="the specimen chain",
                     done="every leg landed"):
        return domainchains.composition_from({
            "name": name, "desk": "GameRight",
            "done_condition": done, "source_ref": "GR #1942",
            "legs": [
                {"position": position, "name": leg_name,
                 "subject": subject, "refs": refs}
                for position, leg_name, subject, refs in legs
            ],
            "joints": [
                {"from_position": start, "to_position": end,
                 "kind": kind, "carries": carries}
                for start, end, kind, carries in joints
            ],
        })

    def _stand(self, comp):
        manifest = domainchains.stand_chain(self.db, comp)
        self.db.commit()
        return manifest

    def _three_leg_world(self):
        """Leg 1 landed whole (a closed issue and a
        merged PR), leg 2 in course (an open claimed
        issue), leg 3 unstarted (an open unclaimed
        issue and a ref the layer does not carry)."""
        self._issue(101, state="closed")
        self._pr(201, state="merged")
        self._issue(102, claimed=True)
        self._issue(103)
        self.db.commit()
        return self._composition(
            legs=[
                (1, "the first course", "stands landed",
                 [self._ref("issue", 101),
                  self._ref("pull_request", 201)]),
                (2, "the second course", "stands in course",
                 [self._ref("issue", 102)]),
                (3, "the third course", "stands unstarted",
                 [self._ref("issue", 103),
                  self._ref("issue", 999)]),
            ],
            joints=[
                (1, 2, "sequence", "the first course's landing"),
                (1, 3, "proof", "the third course judges the first"),
            ],
        )
