"""The launcher (GR #1822): the house's own calls to
workers, wrapped so a worker's unexpected death is a
write, not a discovery.

The specimens: a wrapped process that exits clean
writes finished into its worker row and closes its
Job; a process that exits with a code, dies by a
signal, or cannot be started at all writes died with
the exit state standing on the row and its Job closed
under the death's own outcome — the death the result,
never an exception; a row already standing open is
adopted as the identity it was handed, not re-opened;
a launch that names no worker or no call refuses in
plain words. The write side's own proofs (the claims'
clear, the NOTIFY, the twins) stand in
test_domainwrite; this suite proves the wrapping.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainlaunch, domainschema  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"


def _dsn_for(database: str) -> str:
    base = os.environ[DSN_ENV]
    head, _, _tail = base.rpartition("/")
    return f"{head}/{database}"


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} unset — the launcher suite needs scratch Postgres",
)
class DomainLaunchPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg

        cls._maint_dsn = os.environ[DSN_ENV]
        cls._scratch = f"gr_signal_launch_{os.getpid()}"
        cls.dsn = _dsn_for(cls._scratch)
        maint = psycopg.connect(cls._maint_dsn, autocommit=True)
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s",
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
        self.launcher = domainlaunch.DomainLauncher(self.db)

    def tearDown(self):
        self.db.close()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _row(self, worker):
        return self._one(
            "SELECT standing, exit_state FROM workers WHERE name = %s",
            (worker,))

    def test_a_clean_exit_writes_finished(self):
        result = self.launcher.run(
            "gr-wrapped", [sys.executable, "-c", "pass"])
        self.assertFalse(result.died)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.exit_state, "exit code 0")
        self.assertEqual(self._row("gr-wrapped"), ("finished", None))

    def test_a_code_exit_writes_died_with_the_code(self):
        result = self.launcher.run(
            "gr-wrapped",
            [sys.executable, "-c", "import sys; sys.exit(3)"])
        self.assertTrue(result.died)
        self.assertEqual(result.returncode, 3)
        self.assertEqual(self._row("gr-wrapped"),
                         ("died", "exit code 3"))

    def test_a_signal_death_writes_died_with_the_signal(self):
        result = self.launcher.run(
            "gr-wrapped",
            [sys.executable, "-c",
             "import os, signal;"
             " os.kill(os.getpid(), signal.SIGKILL)"])
        self.assertTrue(result.died)
        self.assertEqual(result.returncode, -9)
        self.assertEqual(self._row("gr-wrapped"),
                         ("died", "signal 9 (SIGKILL)"))

    def test_an_unstartable_call_writes_died_as_that(self):
        result = self.launcher.run(
            "gr-wrapped", ["/nonexistent/gr-no-such-binary"])
        self.assertTrue(result.died)
        self.assertIsNone(result.returncode)
        row = self._row("gr-wrapped")
        self.assertEqual(row[0], "died")
        self.assertTrue(
            row[1].startswith("the process could not be started"))

    def test_a_tracked_call_opens_and_closes_its_job(self):
        repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 1822, 'The noticing')",
            (repo,))
        self.db.commit()
        result = self.launcher.run(
            "gr-wrapped",
            [sys.executable, "-c", "import sys; sys.exit(3)"],
            repo=REPO, issue_ref=f"{REPO}#1822", desk="GameRight",
            door="signal.reconcile")
        self.assertTrue(result.died)
        self.assertIn("work_record.opened", result.writes)
        job = self._one(
            "SELECT outcome, proof, finished_at IS NOT NULL"
            " FROM work_records")
        self.assertEqual(job, ("died", "exit code 3", True))

    def test_a_standing_open_row_is_adopted_not_reopened(self):
        self.launcher.writer.worker_event({
            "type": "worker.started", "worker": "gr-wrapped",
            "occurred_at": 1000.0, "repo": "", "refs": {}})
        result = self.launcher.run(
            "gr-wrapped", [sys.executable, "-c", "pass"])
        self.assertNotIn("worker.opened", result.writes)
        self.assertEqual(
            self._one("SELECT count(*) FROM workers"
                      " WHERE name = 'gr-wrapped'"), (1,))
        self.assertEqual(self._row("gr-wrapped"), ("finished", None))

    def test_a_launch_names_its_worker_and_its_call(self):
        with self.assertRaises(ValueError):
            self.launcher.run("", [sys.executable, "-c", "pass"])
        with self.assertRaises(ValueError):
            self.launcher.run("gr-wrapped", [])


if __name__ == "__main__":
    unittest.main()
