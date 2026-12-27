"""The worktree queue's standing read on the domain
layer: ``domainpool.read_queue`` over a real Postgres
server and a scratch repo. The fill that stood here
(GR #1958: prepare, release, cycle — the generic
pool's tenancy) retired at GR #2246; nobody took the
prepared trees, and a course's tree is born at its
dispatch (``test_domaindispatch``). What this suite
still proves is the read the queue's list stands on:
a taken row reads back with its holding worker and
its Job's finish where they stand, and spent rows
are history the read does not return.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainpool, domainschema  # noqa: E402
from gameright.signal.domainwrite import DomainWriter  # noqa: E402
from gameright.signal.worktreepool import (  # noqa: E402
    PoolChange, PoolConfig, RepoPool,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Pool Specimen",
    "GIT_AUTHOR_EMAIL": "pool@example.invalid",
    "GIT_COMMITTER_NAME": "Pool Specimen",
    "GIT_COMMITTER_EMAIL": "pool@example.invalid",
}


def _git(*args, cwd):
    result = subprocess.run(
        ["git", *args], cwd=cwd, env=GIT_ENV,
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result


def _scratch_repo(root: Path):
    """A bare origin holding one seed commit, and a clone
    of it named for the repo the queue serves."""
    origin = root / "origin.git"
    clone = root / "GameRight"
    seed = root / "seed"
    _git("init", "--bare", str(origin), cwd=root)
    _git("init", "-b", "main", str(seed), cwd=root)
    (seed / "README.md").write_text("specimen\n")
    _git("add", "README.md", cwd=seed)
    _git("commit", "-m", "seed", cwd=seed)
    _git("push", str(origin), "main", cwd=seed)
    _git("clone", str(origin), str(clone), cwd=root)
    return origin, clone


class WorktreeQueueWorld(unittest.TestCase):
    """The queue's world over a real Postgres server: the
    class stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server the run may create a scratch
    database on; elsewhere it skips with the reason named,
    in the domain tests' standing form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server "
                f"stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres "
                "extra is the cure")
        try:
            maint = psycopg.connect(
                dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: "
                f"{exc}")
        import uuid

        cls._scratch = f"gr_pool_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(
            create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(
            cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM "
            "pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(
            drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self._tmpdir = tempfile.TemporaryDirectory()
        root = Path(self._tmpdir.name)
        self.origin, self.clone = _scratch_repo(root)
        self.pool_root = root / "worktrees" / "GameRight"
        self.config = PoolConfig(repos={
            REPO: RepoPool(
                repo=REPO, clone=str(self.clone),
                pool_root=str(self.pool_root), size=2),
        })
        self.now = time.time()

    def tearDown(self):
        self.db.close()
        self._tmpdir.cleanup()

    # -- small standing fixtures -------------------------

    def _seat_world(self):
        """A desk root, its seat, the repo's row, the
        assignments entry, one open issue — the smallest
        world a Job stands in."""
        root = self.db.execute(
            "INSERT INTO workers (name) VALUES ('GameRight desk')"
            " RETURNING id",
        ).fetchone()[0]
        seat = self.db.execute(
            "INSERT INTO workers (name, parent_id)"
            " VALUES ('seat-a', %s) RETURNING id",
            (root,),
        ).fetchone()[0]
        repo = self.db.execute(
            "SELECT id FROM repositories"
            " WHERE owner = 'ViraXVespa' AND name = 'GameRight'",
        ).fetchone()
        if repo is None:
            repo = self.db.execute(
                "INSERT INTO repositories (owner, name)"
                " VALUES ('ViraXVespa', 'GameRight') RETURNING id",
            ).fetchone()
        repo = repo[0]
        self.db.execute(
            "INSERT INTO assignments"
            " (root_worker_id, name, repository_id)"
            " VALUES (%s, 'GameRight', %s)",
            (root, repo),
        )
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2246, 'the work') RETURNING id",
            (repo,),
        ).fetchone()[0]
        self.db.commit()
        return seat, repo, issue

    def _open_job(self, seat, issue):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, door) VALUES (%s, %s, 'GameRight', '')"
            " RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        return job

    def _finish_job(self, job_id):
        self.db.execute(
            "UPDATE work_records SET finished_at = now(),"
            " outcome = 'landed' WHERE id = %s",
            (job_id,),
        )
        self.db.commit()

    def _queue_rows(self):
        return self.db.execute(
            "SELECT name, path, state FROM worktree_queue"
            " ORDER BY path, id",
        ).fetchall()

    def _movement(self, action, path, worker=""):
        DomainWriter(self.db).worktree_movement(PoolChange(
            action=action, repo=REPO, path=path,
            worker=worker, base="seed", at=self.now))


class WorktreeQueueReadTests(WorktreeQueueWorld):
    """The read the queue's list stands on."""

    def test_a_taken_row_reads_back_with_its_holder(self):
        seat, _repo, issue = self._seat_world()
        job = self._open_job(seat, issue)
        path = str(self.pool_root / "some-course")
        self._movement("prepared", path)
        self._movement("assigned", path, worker="seat-a")
        rows = domainpool.read_queue(self.db, REPO)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["state"], "taken")
        self.assertEqual(row["worker"], "seat-a")
        self.assertEqual(row["job_id"], job)
        self.assertFalse(row["job_finished"])
        self._finish_job(job)
        rows = domainpool.read_queue(self.db, REPO)
        self.assertTrue(rows[0]["job_finished"])

    def test_spent_rows_are_history_the_read_skips(self):
        seat, _repo, issue = self._seat_world()
        self._open_job(seat, issue)
        path = str(self.pool_root / "gone-course")
        self._movement("prepared", path)
        self._movement("assigned", path, worker="seat-a")
        self._movement("released", path)
        self.assertEqual(domainpool.read_queue(self.db, REPO), [])


if __name__ == "__main__":
    unittest.main()
