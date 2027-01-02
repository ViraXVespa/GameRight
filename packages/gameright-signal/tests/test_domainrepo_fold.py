"""The repositories record's fold and its resolution
(GR #3180): the malformed partition — a bare name
landed as an owner with an empty name — folds into
the canonical row of the same repository, its
dependents re-pointed whole, and every consumer
of the record resolves a stated name through the
record's own resolution: a full name exact, a bare
name to the one standing row of that name, a bare
name creating nothing.

The class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
server the run may create a scratch database on;
elsewhere it skips with the reason named, in the
domain tests' standing form.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainpool, domainschema  # noqa: E402
from gameright.signal.domainwrite import (  # noqa: E402
    DomainWriter, ensure_repository, repository_for_ref,
    resolve_repository,
)
from gameright.signal.worktreepool import PoolChange  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
CANON = "ViraXVespa/GameRight"


def _fold_statements() -> tuple[str, ...]:
    from gameright.signal.domainschema import (
        migrations_repository_fold as fold,
    )
    return fold.STATEMENTS


class RepositoryFoldWorld(unittest.TestCase):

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
                f"the named Postgres server does not "
                f"answer: {exc}")
        import uuid

        cls._scratch = f"gr_fold_test_{uuid.uuid4().hex[:12]}"
        maint.execute(
            psycopg.sql.SQL("CREATE DATABASE {}").format(
                psycopg.sql.Identifier(cls._scratch)))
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
            (cls._scratch,))
        maint.execute(
            psycopg.sql.SQL("DROP DATABASE {}").format(
                psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        domainschema.apply_schema(self.db)
        self.db.commit()
        self.canon_id = ensure_repository(self.db, CANON)
        # The malformed partition, landed as the
        # GR #2143 minting landed it: the whole
        # shorthand in the owner, the name empty.
        self.short_id = int(self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('GameRight', '') RETURNING id",
        ).fetchone()[0])
        self.db.commit()

    def tearDown(self):
        self.db.rollback()
        for table in ("worktree_queue", "issues",
                      "pull_requests", "pushes",
                      "repo_documents", "assignments"):
            self.db.execute(f"DELETE FROM {table}")
        self.db.execute(
            "DELETE FROM repositories WHERE id <> %s",
            (self.canon_id,))
        self.db.execute(
            "DELETE FROM repositories WHERE id = %s",
            (self.canon_id,))
        self.db.commit()
        self.db.close()

    def _queue_row(self, repo_id: int, path: str,
                   state: str = "prepped") -> int:
        taken = ", taken_at" if state != "prepped" else ""
        stamp = ", now()" if state != "prepped" else ""
        return int(self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, state"
            f"{taken}) VALUES (%s, %s, %s, %s{stamp})"
            " RETURNING id",
            (Path(path).name, path, repo_id, state),
        ).fetchone()[0])

    def _run_fold(self):
        for statement in _fold_statements():
            self.db.execute(statement)
        self.db.commit()

    # -- the resolution

    def test_the_resolution_answers_both_forms(self):
        self.assertEqual(
            resolve_repository(self.db, CANON),
            (self.canon_id, "ViraXVespa", "GameRight"))
        self.assertEqual(
            resolve_repository(self.db, "GameRight"),
            (self.canon_id, "ViraXVespa", "GameRight"))
        self.assertIsNone(
            resolve_repository(self.db, "Nobody/Nothing"))
        self.assertIsNone(resolve_repository(self.db, "Nothing"))

    def test_a_bare_name_creates_nothing(self):
        with self.assertRaises(ValueError):
            ensure_repository(self.db, "GameRight")
        self.db.rollback()
        self.assertIsNone(repository_for_ref(self.db, "Nothing"))
        self.assertEqual(
            repository_for_ref(self.db, "GameRight"),
            self.canon_id)
        rows = self.db.execute(
            "SELECT count(*) FROM repositories").fetchone()[0]
        self.assertEqual(rows, 2)  # the canon and the
        # malformed specimen — nothing minted

    def test_an_ambiguous_bare_name_refuses_in_plain_words(self):
        ensure_repository(self.db, "Other/GameRight")
        self.db.commit()
        with self.assertRaises(ValueError) as caught:
            resolve_repository(self.db, "GameRight")
        self.assertIn("ViraXVespa/GameRight",
                      str(caught.exception))
        self.assertIn("Other/GameRight", str(caught.exception))
        self.db.rollback()

    # -- the fold

    def test_the_fold_repoints_and_retires(self):
        held = self._queue_row(self.short_id, "/trees/a")
        taken = self._queue_row(
            self.short_id, "/trees/b", state="taken")
        canon_row = self._queue_row(self.canon_id, "/trees/c")
        self.db.commit()
        self._run_fold()
        rows = self.db.execute(
            "SELECT id, owner, name FROM repositories"
            " ORDER BY id").fetchall()
        self.assertEqual(
            rows, [(self.canon_id, "ViraXVespa", "GameRight")])
        landed = dict(self.db.execute(
            "SELECT id, repository_id FROM worktree_queue"
        ).fetchall())
        self.assertEqual(
            landed, {held: self.canon_id,
                     taken: self.canon_id,
                     canon_row: self.canon_id})
        # The fold is idempotent: a second running
        # changes nothing that stands.
        self._run_fold()
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM repositories"
            ).fetchone()[0], 1)

    def test_the_fold_leaves_a_collision_standing_whole(self):
        ensure = "INSERT INTO issues (repository_id, number)"
        self.db.execute(
            ensure + " VALUES (%s, 7)", (self.canon_id,))
        self.db.execute(
            ensure + " VALUES (%s, 7)", (self.short_id,))
        held = self._queue_row(self.short_id, "/trees/a")
        self.db.commit()
        self._run_fold()
        # The malformed row stands whole — no partial
        # fold, no silent loss: its queue row still
        # names it, and both issue rows stand.
        self.assertEqual(
            self.db.execute(
                "SELECT repository_id FROM worktree_queue"
                " WHERE id = %s", (held,)).fetchone()[0],
            self.short_id)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM repositories"
            ).fetchone()[0], 2)
        self.db.rollback()

    def test_the_fold_leaves_a_nameless_row_standing(self):
        orphan = int(self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('Orphan', '') RETURNING id").fetchone()[0])
        self.db.commit()
        self._run_fold()
        ids = {r[0] for r in self.db.execute(
            "SELECT id FROM repositories").fetchall()}
        self.assertIn(orphan, ids)  # no canonical
        # namesake stands — not this fold's to judge
        self.assertNotIn(self.short_id, ids)

    # -- the consumers on the resolution

    def test_read_queue_reads_the_one_partition(self):
        held = self._queue_row(self.short_id, "/trees/a")
        canon_row = self._queue_row(self.canon_id, "/trees/c")
        self.db.commit()
        by_full = domainpool.read_queue(self.db, CANON)
        self.assertEqual(
            {r["id"] for r in by_full}, {canon_row})
        self._run_fold()
        for form in (CANON, "GameRight"):
            rows = domainpool.read_queue(self.db, form)
            self.assertEqual(
                {r["id"] for r in rows}, {held, canon_row})
            self.assertTrue(
                all(r["repo"] == CANON for r in rows))
        self.assertEqual(
            domainpool.read_queue(self.db, "Nobody/Nothing"),
            [])

    def test_a_movement_under_a_bare_name_no_longer_mints(self):
        writer = DomainWriter(self.db)
        with self.assertRaises(ValueError):
            writer.worktree_movement(PoolChange(
                action="prepared", repo="GameRight",
                path="/trees/x", at=1.0))
        self.db.rollback()
        rows = self.db.execute(
            "SELECT count(*) FROM repositories"
            " WHERE name = ''").fetchone()[0]
        self.assertEqual(rows, 1)  # only the specimen


if __name__ == "__main__":
    unittest.main()
