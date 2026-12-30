from __future__ import annotations
from domainassignkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainassign, domainschema  # noqa: E402
from domainassignkit import DSN_ENV
from test_domainassign_2 import DomainAssignPostgres_part2
from test_domainassign_3 import DomainAssignPostgres_part3
from test_domainassign_4 import DomainAssignPostgres_part4
from test_domainassign_5 import DomainAssignPostgres_part5
from test_domainassign_6 import DomainAssignPostgres_part6


class DomainAssignPostgresTests(unittest.TestCase, DomainAssignPostgres_part2, DomainAssignPostgres_part3, DomainAssignPostgres_part4, DomainAssignPostgres_part5, DomainAssignPostgres_part6):
    """The assignment act over a real Postgres server.
    The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    journal tests' standing form."""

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

        cls._scratch = f"gr_assign_test_{uuid.uuid4().hex[:12]}"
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

    def tearDown(self):
        self.db.close()

    # -- small standing fixtures -------------------------

    def _worker(self, name, parent=None):
        return self.db.execute(
            "INSERT INTO workers (name, parent_id) VALUES (%s, %s) RETURNING id",
            (name, parent),
        ).fetchone()[0]

    def _repo(self, name="GameRight"):
        return self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', %s) RETURNING id",
            (name,),
        ).fetchone()[0]

    def _issue(self, repo, number):
        return self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, %s, 'the work') RETURNING id",
            (repo, number),
        ).fetchone()[0]

    def _assign_entry(self, root, name="GameRight", repo=None,
                      door=None, cap=None):
        return self.db.execute(
            "INSERT INTO assignments"
            " (root_worker_id, name, repository_id, door, seat_cap)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (root, name, repo, door, cap),
        ).fetchone()[0]

    def _tree(self, repo, name="wt-1"):
        """A dispatch-born tree (GR #2252): its row
        stands taken from its dispatch, its Job not
        yet linked — the form the draw reads."""
        return self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, preparation, state, taken_at)"
            " VALUES (%s, %s, %s, 'clean tree at the base', 'taken',"
            " clock_timestamp()) RETURNING id",
            (name, f"/tmp/{name}", repo),
        ).fetchone()[0]

    def _desk(self, cap=None, door=None, repo_bound=True):
        """A desk root, its seat, one repo, one issue, one
        dispatch-born tree, and the assignments entry
        naming them — the smallest standing world the
        act seats into."""
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(
            root, repo=repo if repo_bound else None, door=door, cap=cap
        )
        issue = self._issue(repo, 1766)
        tree = self._tree(repo)
        self.db.commit()
        return root, seat, repo, issue, tree

    # -- the proofs ---------------------------------------

    def test_the_act_seats_claims_takes_and_opens_the_job(self):
        _root, seat, repo, issue, tree = self._desk()
        got = domainassign.assign_next(self.db, seat, door="signal.claims")
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, issue)
        self.assertEqual(got.worktree_queue_id, tree)
        self.assertIsNone(got.resource_queue_id)
        self.assertEqual(got.desk, "GameRight")
        self.assertEqual(got.door, "signal.claims")
        row = self.db.execute(
            "SELECT claimed_by, claimed_at IS NOT NULL"
            " FROM issues WHERE id = %s",
            (issue,),
        ).fetchone()
        self.assertEqual(row, (seat, True))
        self.assertEqual(
            self.db.execute(
                "SELECT state, job_id FROM worktree_queue WHERE id = %s",
                (tree,),
            ).fetchone(),
            ("taken", got.job_id),
        )
        job = self.db.execute(
            "SELECT worker_id, issue_id, desk, door,"
            " resource_queue_id, worktree_queue_id, finished_at"
            " FROM work_records WHERE id = %s",
            (got.job_id,),
        ).fetchone()
        self.assertEqual(
            job, (seat, issue, "GameRight", "signal.claims", None, tree, None)
        )
        # The claim derives claimed, and nothing else is
        # claimable by this seating act again here.
        self.assertEqual(
            self.db.execute(
                "SELECT is_claimed, can_claim FROM issue_claim"
                " WHERE issue_id = %s",
                (issue,),
            ).fetchone(),
            (True, False),
        )
        self.assertIsNone(domainassign.assign_next(self.db, seat))

    def test_no_dispatch_born_worktree_takes_no_issue(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        issue = self._issue(repo, 1766)
        self.db.commit()
        # The queue stands empty: the seating takes
        # nothing, and the issue stands unclaimed — the
        # acts stand or fall together.
        self.assertIsNone(domainassign.assign_next(self.db, seat))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records").fetchone()[0],
            0,
        )
        # A tree born at a dispatch for another
        # repository does not seat this issue either.
        other = self._repo("DepthDriver")
        self._tree(other)
        self.db.commit()
        self.assertIsNone(domainassign.assign_next(self.db, seat))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )


    def _grouping(self, repo, umbrella_number, member_numbers,
                  unready=False):
        """A grouping as the board authors it: an
        umbrella issue and its members standing under
        it by the derived parentage, the umbrella
        carrying triage's unready naming where named."""
        umbrella = self._issue(repo, umbrella_number)
        if unready:
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label)"
                " VALUES (%s, %s)",
                (umbrella, domainassign.GROUPING_UNREADY_LABEL),
            )
        members = []
        for number in member_numbers:
            member = self._issue(repo, number)
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (umbrella, member),
            )
            members.append(member)
        self.db.commit()
        return umbrella, members
