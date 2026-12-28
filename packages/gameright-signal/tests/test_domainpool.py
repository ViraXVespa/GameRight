"""The worktree pool's fill on the domain layer
(GR #1958): ``domainpool``'s prepare, release, and
cycle over a real Postgres server and a scratch repo —
the journal form's act specimens carried across the
re-homing GR #1506's record named. Prepare stands
``prepped`` rows on verified trees; the assignment act
itself (``domainassign.assign_next``) takes a row the
fill prepared; a release resets a dirtied tree, drops
the seat's branch, retires the taken row; the cycle
reaps a take whose Job stands finished; a tree that
cannot be reset is quarantined, never handed out.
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

from gameright.signal import domainassign, domainpool, domainschema  # noqa: E402
from gameright.signal.worktreepool import (  # noqa: E402
    PoolChange, PoolConfig, PoolRefusal, RepoPool,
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
    of it named for the repo the pool serves."""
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


class DomainPoolWorld(unittest.TestCase):
    """The fill's acts over a real Postgres server: the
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
        self.pool = domainpool.DomainPool(self.config, self.db)
        self.now = time.time()

    def tearDown(self):
        self.db.close()
        self._tmpdir.cleanup()

    # -- small standing fixtures -------------------------

    def _seat_world(self):
        """A desk root, its seat, the repo's row, the
        assignments entry, one open issue — the smallest
        world the draw seats into, its tree standing from
        the fill instead of a fixture's insert."""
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
            " VALUES (%s, 1958, 'the work') RETURNING id",
            (repo,),
        ).fetchone()[0]
        self.db.commit()
        return seat, repo, issue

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

    # -- the proofs ---------------------------------------


class DomainPoolPrepareDrawTests(DomainPoolWorld):
    """The fill stands the queue; the draw takes from it."""

    def test_prepare_stands_prepped_rows_on_verified_trees(self):
        acts = self.pool.prepare(REPO, self.now)
        self.assertEqual(
            [a["action"] for a in acts], ["prepared", "prepared"])
        rows = self._queue_rows()
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r[2] == "prepped" for r in rows))
        standing = self.pool.state(REPO)
        self.assertEqual(len(standing), 2)
        for row in standing:
            tree = Path(row["path"])
            self.assertTrue(tree.is_dir())
            out = _git("status", "--porcelain", cwd=tree)
            self.assertEqual(out.stdout.strip(), "")
        # A second prepare writes no second standing: the
        # bridge's insert no-ops where a prepped row stands.
        self.pool.prepare(REPO, self.now + 1)
        self.assertEqual(len(self._queue_rows()), 2)

    def test_prepare_stands_slots_with_their_storage(self):
        # The slot form (GR #2361): the fill's standing
        # dirs are slots — each holding its tree, its
        # install dir, and its scratch dir — and a free
        # slot's scratch is cleaned in place by the
        # fill's own acts, the dir itself standing.
        self.pool.prepare(REPO, self.now)
        standing = self.pool.state(REPO)
        self.assertEqual(
            [r["name"] for r in standing], ["slot-1", "slot-2"])
        for n in (1, 2):
            slot = self.pool_root / f"slot-{n}"
            self.assertEqual(
                standing[n - 1]["path"], str(slot / "tree"))
            self.assertTrue((slot / "venv").is_dir())
            self.assertTrue((slot / "scratch").is_dir())
        scratch = self.pool_root / "slot-1" / "scratch"
        (scratch / "leftover.txt").write_text("a prior act's\n")
        (scratch / "deep").mkdir()
        (scratch / "deep" / "x.bin").write_text("waste\n")
        self.pool.prepare(REPO, self.now + 1)
        self.assertTrue(scratch.is_dir())
        self.assertEqual(list(scratch.iterdir()), [])

    def test_prepare_adopts_a_legacy_pool_tree_into_a_slot(self):
        # The crossing: a tree standing in the pre-slot
        # form (a pool-<n> tree, its prepped row standing)
        # is adopted into a free slot by the fill's own
        # move act — the old row struck, the slot's row
        # standing, the tree verified in the slot.
        legacy = self.pool_root / "pool-1"
        _git("worktree", "add", "--detach", str(legacy),
             "origin/main", cwd=self.clone)
        self.pool.writer.worktree_movement(PoolChange(
            action="prepared", repo=REPO, path=str(legacy),
            base="specimen", at=self.now))
        acts = self.pool.prepare(REPO, self.now + 1)
        adopted = [a for a in acts if a["action"] == "adopted"]
        self.assertEqual(len(adopted), 1)
        self.assertEqual(adopted[0]["from"], str(legacy))
        self.assertFalse(legacy.exists())
        slot_tree = self.pool_root / "slot-1" / "tree"
        self.assertEqual(adopted[0]["path"], str(slot_tree))
        out = _git("status", "--porcelain", cwd=slot_tree)
        self.assertEqual(out.stdout.strip(), "")
        rows = {(r[1], r[2]) for r in self._queue_rows()}
        self.assertIn((str(slot_tree), "prepped"), rows)
        self.assertIn((str(legacy), "spent"), rows)

    def test_the_draw_takes_a_row_the_fill_prepared(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        self.assertIsNotNone(got)
        row = self.db.execute(
            "SELECT state, job_id FROM worktree_queue"
            " WHERE id = %s",
            (got.worktree_queue_id,),
        ).fetchone()
        self.assertEqual(row, ("taken", got.job_id))
        self.assertTrue(Path(got.worktree_path).is_dir())
        standing = self.pool.state(REPO)
        held = [r for r in standing if r["state"] == "taken"]
        self.assertEqual(len(held), 1)
        self.assertEqual(held[0]["worker"], "seat-a")


# The queue's later suites (the dispatch take, the
# command) name this world by the queue's own name;
# the fill's world is the same world.
WorktreeQueueWorld = DomainPoolWorld


if __name__ == "__main__":
    unittest.main()
