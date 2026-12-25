"""The domain schema (GR #1764): the settled SQL
design's tables standing in the database's own form —
typed domain tables as the record, history twins written
by the change's own trigger, the rules carried by
constraints, the derivations read from the view.

The specimens: a claim is a holder slot on the issue row
and a take against a live hold changes zero rows; an
update and a delete each close the old version into the
twin in the change's own transaction, and state-as-of is
a period query, never a replay; parentage is a relative
key and a derived level; can_claim derives through the
assignments table; a finished queue entry carries both
its timestamps and a failed one its error, because the
CHECKs say so; the figure flags stand in a closed set on
the sanitized text row, and there is no figure table,
no claims table, and no desks table to find.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainschema  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class DomainSchemaShapeTests(unittest.TestCase):
    """The statement inventory, no server: the schema
    this build stands is the design's settled form —
    the questioned components and evaluations tables
    are not in it, and neither is any claims, desks,
    checks, or figure table."""

    def test_tables_are_the_settled_set(self):
        self.assertEqual(
            set(domainschema.TABLE_NAMES),
            {
                "repositories", "workers", "issues", "issue_labels",
                "pull_requests", "pull_request_files", "repo_documents",
                "assignments", "resource_queue",
                "worktree_queue", "work_records", "triggers",
                "trigger_fires", "flag_stops", "samples",
                "sanitized_texts", "deliveries",
                "reconciler_corrections", "relay_entries",
                "wake_entries", "assignment_shadow",
                "surface_observations",
            },
        )

    def test_status_window_columns_stand_on_the_specs(self):
        """GR #1845: the packet's db read counts a window, so
        the issue and pull-request specs carry the moments,
        and a standing database is altered to match. The new
        tables are not history-twinned."""
        by_name = {spec["name"]: spec for spec in domainschema.TABLES}
        issue_cols = {name for name, _sql in by_name["issues"]["columns"]}
        self.assertTrue(
            {"opened_at", "closed_at", "body"} <= issue_cols
        )
        pr_cols = {
            name for name, _sql in by_name["pull_requests"]["columns"]
        }
        self.assertTrue({"opened_at", "merged_at"} <= pr_cols)
        self.assertFalse(by_name["pull_request_files"]["twin"])
        self.assertFalse(by_name["repo_documents"]["twin"])
        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        for statement in (
            "ALTER TABLE issues ADD COLUMN IF NOT EXISTS opened_at",
            "ALTER TABLE issues ADD COLUMN IF NOT EXISTS closed_at",
            "ALTER TABLE issues ADD COLUMN IF NOT EXISTS body",
            "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS opened_at",
            "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS merged_at",
            "ALTER TABLE issues_history ADD COLUMN IF NOT EXISTS opened_at",
            "ALTER TABLE pull_requests_history"
            " ADD COLUMN IF NOT EXISTS merged_at",
        ):
            self.assertIn(statement, whole)

    def test_no_statement_builds_a_struck_or_questioned_table(self):
        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        for absent in (
            "components", "evaluations", "claims", "desks",
            "pr_checks", "figure_hits",
        ):
            self.assertNotIn(f"CREATE TABLE IF NOT EXISTS {absent}", whole)
            self.assertNotIn(f"CREATE TABLE IF NOT EXISTS typed_{absent}", whole)

    def test_twins_stand_for_the_mutable_tables(self):
        self.assertEqual(
            set(domainschema.TWINNED),
            {"workers", "issues", "pull_requests", "assignments",
             "assignment_shadow"},
        )


class DomainSchemaPostgresTests(unittest.TestCase):
    """The domain schema over a real Postgres server:
    the constraint and trigger behaviour only that
    backend can prove. The class stands only where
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

        cls._scratch = f"gr_domain_test_{uuid.uuid4().hex[:12]}"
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

    def _worker(self, name="seat-a", parent=None):
        return self.db.execute(
            "INSERT INTO workers (name, parent_id) VALUES (%s, %s) RETURNING id",
            (name, parent),
        ).fetchone()[0]

    def _repo(self):
        return self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]

    def _issue(self, repo, number=1764):
        return self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, %s, 'the schema') RETURNING id",
            (repo, number),
        ).fetchone()[0]

    # -- the proofs ---------------------------------------

    def test_schema_stands_whole_and_restands(self):
        tables = {
            row[0]
            for row in self.db.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertTrue(set(domainschema.TABLE_NAMES) <= tables)
        self.assertTrue(set(domainschema.HISTORY_TABLES) <= tables)
        views = {
            row[0]
            for row in self.db.execute(
                "SELECT viewname FROM pg_views WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertIn("issue_claim", views)
        # An ensure against the standing schema re-states
        # the form and changes nothing that stands.
        domainschema.apply_schema(self.db)

    def test_a_died_worker_carries_its_exit_state_exactly(self):
        # The launcher's standing (GR #1822): a died row
        # carries its exit state, and the pair stands or
        # falls together — a death with no exit state,
        # and an exit state on a row that stands
        # otherwise, are both refused by the schema.
        died = self.db.execute(
            "INSERT INTO workers (name, standing, exit_state)"
            " VALUES ('seat-died', 'died', 'exit code 3') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT standing, exit_state FROM workers WHERE id = %s",
                (died,),
            ).fetchone(),
            ("died", "exit code 3"),
        )
        import psycopg

        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO workers (name, standing)"
                " VALUES ('seat-died-bare', 'died')"
            )
        self.db.rollback()
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO workers (name, standing, exit_state)"
                " VALUES ('seat-open-stated', 'open', 'exit code 0')"
            )
        self.db.rollback()
        # The twin carries the column the live row does.
        self.db.execute(
            "UPDATE workers SET current_item = 'x' WHERE id = %s", (died,)
        )
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT exit_state FROM workers_history WHERE id = %s",
                (died,),
            ).fetchone(),
            ("exit code 3",),
        )

    def test_a_standing_schema_gains_the_died_form(self):
        # The carried-forward standing: a workers table
        # stood by the earlier build's form (the two-value
        # standing check, no exit-state column) gains the
        # died form from the ensure alone, and a second
        # ensure changes nothing that stands.
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute(
            "CREATE TABLE workers ("
            " id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,"
            " name TEXT NOT NULL,"
            " kind TEXT NOT NULL DEFAULT '',"
            " standing TEXT NOT NULL DEFAULT 'open',"
            " current_item TEXT,"
            " parent_id BIGINT REFERENCES workers(id),"
            " level INTEGER NOT NULL DEFAULT 0,"
            " sys_period tstzrange NOT NULL"
            " DEFAULT tstzrange(clock_timestamp(), NULL, '[)'),"
            " CHECK (standing IN ('open', 'finished')),"
            " CHECK (parent_id IS NULL OR parent_id <> id))"
        )
        self.db.execute(
            "INSERT INTO workers (name) VALUES ('seat-standing')")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.db.execute(
            "INSERT INTO workers (name, standing, exit_state)"
            " VALUES ('seat-died', 'died', 'signal 9 (SIGKILL)')")
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers WHERE standing = 'died'"
            ).fetchone()[0],
            1,
        )
        domainschema.apply_schema(self.db)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers WHERE standing = 'died'"
            ).fetchone()[0],
            1,
        )

    def test_a_standing_schema_gains_the_discharge_wake_kind(self):
        # The carried-forward standing (GR #1890): a
        # wake table stood by the earlier build's form
        # (the four-kind check) gains the discharge kind
        # from the schema act alone, and a second act
        # changes nothing that stands.
        issue = self._issue(self._repo())
        self.db.commit()
        name = self.db.execute(
            "SELECT conname FROM pg_constraint"
            " WHERE conrelid = 'wake_entries'::regclass"
            " AND contype = 'c'"
            " AND pg_get_constraintdef(oid) LIKE '%blocker-card%'"
        ).fetchone()[0]
        self.db.execute(
            f"ALTER TABLE wake_entries DROP CONSTRAINT {name}")
        self.db.execute(
            "ALTER TABLE wake_entries ADD CONSTRAINT"
            " wake_entries_kind_check CHECK (kind IN"
            " ('blocker-card', 'outside-pr', 'worker-stopped',"
            " 'seat-unrefilled'))")
        self.db.commit()
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO wake_entries (kind, subject, issue_id)"
                " VALUES ('grouping-discharged', 'x', %s)", (issue,))
            self.db.commit()
        self.db.rollback()
        domainschema.apply_schema(self.db)
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject, issue_id)"
            " VALUES ('grouping-discharged', 'x', %s)", (issue,))
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM wake_entries"
                " WHERE kind = 'grouping-discharged'"
            ).fetchone()[0],
            1,
        )
        domainschema.apply_schema(self.db)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM wake_entries"
                " WHERE kind = 'grouping-discharged'"
            ).fetchone()[0],
            1,
        )

    def test_parentage_levels_derive_from_the_parent(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        sub = self._worker("sub-1", parent=seat)
        levels = dict(
            self.db.execute("SELECT id, level FROM workers").fetchall()
        )
        self.assertEqual(levels[root], 0)
        self.assertEqual(levels[seat], 1)
        self.assertEqual(levels[sub], 2)
        # Re-parenting re-derives.
        self.db.execute(
            "UPDATE workers SET parent_id = %s WHERE id = %s", (root, sub)
        )
        self.assertEqual(
            self.db.execute(
                "SELECT level FROM workers WHERE id = %s", (sub,)
            ).fetchone()[0],
            1,
        )

    def test_history_twin_closes_on_update_and_delete(self):
        repo = self._repo()
        pr = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number, checks)"
            " VALUES (%s, 1800, '{\"prove\": {\"state\": \"completed\"}}')"
            " RETURNING id",
            (repo,),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE pull_requests SET checks ="
            " '{\"prove\": {\"state\": \"completed\", \"conclusion\": \"success\"}}'"
            " WHERE id = %s",
            (pr,),
        )
        self.db.execute("DELETE FROM pull_requests WHERE id = %s", (pr,))
        history = self.db.execute(
            "SELECT checks, upper(sys_period) IS NOT NULL"
            " FROM pull_requests_history WHERE id = %s"
            " ORDER BY lower(sys_period)",
            (pr,),
        ).fetchall()
        self.assertEqual(len(history), 2)
        # The first closed version is the row as inserted;
        # the second is the row as updated — the past in
        # the change's own order, no replay anywhere.
        self.assertEqual(history[0][0], {"prove": {"state": "completed"}})
        self.assertEqual(
            history[1][0],
            {"prove": {"state": "completed", "conclusion": "success"}},
        )
        self.assertTrue(all(row[1] for row in history))

    def test_state_as_of_is_a_period_query(self):
        worker = self._worker()
        # A moment the first version stood at, taken on
        # the wall clock the periods run on.
        stood_at = self.db.execute("SELECT clock_timestamp()").fetchone()[0]
        self.db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (worker,),
        )
        live = self.db.execute(
            "SELECT standing FROM workers"
            " WHERE id = %s AND sys_period @> clock_timestamp()",
            (worker,),
        ).fetchone()
        self.assertEqual(live[0], "finished")
        # The closed version answers for the moment it
        # stood at, and for no moment before the row
        # existed (the transaction's own start predates
        # the insert, and now() names it).
        covered = self.db.execute(
            "SELECT standing FROM workers_history"
            " WHERE id = %s AND sys_period @> %s",
            (worker, stood_at),
        ).fetchall()
        self.assertEqual([row[0] for row in covered], ["open"])
        before = self.db.execute(
            "SELECT standing FROM workers_history"
            " WHERE id = %s AND sys_period @> now()",
            (worker,),
        ).fetchall()
        self.assertEqual(before, [])

    def test_claim_is_a_slot_and_a_take_never_displaces(self):
        repo = self._repo()
        issue = self._issue(repo)
        seat = self._worker("seat-a")
        other = self._worker("seat-b")
        take = (
            "UPDATE issues SET claimed_by = %s, claimed_at = now()"
            " WHERE id = %s AND claimed_by IS NULL"
        )
        self.assertEqual(self.db.execute(take, (seat, issue)).rowcount, 1)
        # A take against the live hold changes zero rows.
        self.assertEqual(self.db.execute(take, (other, issue)).rowcount, 0)
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            seat,
        )
        # The claim pair stands or falls together.
        import psycopg

        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "UPDATE issues SET claimed_at = NULL WHERE id = %s",
                    (issue,),
                )
        # Release closes the holding version into the
        # twin: the past holder is the twin's record.
        self.db.execute(
            "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
            " WHERE id = %s",
            (issue,),
        )
        holders = self.db.execute(
            "SELECT claimed_by FROM issues_history"
            " WHERE id = %s AND claimed_by IS NOT NULL",
            (issue,),
        ).fetchall()
        self.assertEqual([row[0] for row in holders], [seat])

    def test_can_claim_derives_through_assignments(self):
        repo = self._repo()
        issue = self._issue(repo)
        claim = (
            "SELECT is_claimed, can_claim FROM issue_claim WHERE issue_id = %s"
        )
        # No assignment relation names the issue's
        # repository: nothing may take it.
        self.assertEqual(
            self.db.execute(claim, (issue,)).fetchone(), (False, False)
        )
        root = self._worker("GameRight desk")
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id)"
            " VALUES (%s, 'GameRight', %s)",
            (root, repo),
        )
        self.assertEqual(
            self.db.execute(claim, (issue,)).fetchone(), (False, True)
        )
        # Claimed, it derives claimed and unclaimable.
        seat = self._worker("seat-a", parent=root)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = now()"
            " WHERE id = %s",
            (seat, issue),
        )
        self.assertEqual(
            self.db.execute(claim, (issue,)).fetchone(), (True, False)
        )
        # Blocked, it is unclaimable even standing open
        # and unclaimed.
        other = self._issue(repo, number=1765)
        self.db.execute(
            "UPDATE issues SET blocked_by = %s WHERE id = %s",
            (issue, other),
        )
        self.assertEqual(
            self.db.execute(claim, (other,)).fetchone(), (False, False)
        )
        # Posture-labelled, it stands outside the draw
        # (issues #1603/#1607): commissioned-form work
        # the assignment act never seats, however the
        # relation names its repository.
        for number, label in ((1603, "audit"), (1607, "blind")):
            posture = self._issue(repo, number=number)
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label) VALUES (%s, %s)",
                (posture, label),
            )
            self.assertEqual(
                self.db.execute(claim, (posture,)).fetchone(), (False, False)
            )

    def test_queue_checks_carry_the_rules(self):
        import psycopg

        insert = "INSERT INTO resource_queue (queue, state) VALUES ('gpu', %s)"
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(insert, ("finished",))
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(insert, ("failed",))
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind) VALUES ('gpu', 'job')"
            " RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "UPDATE resource_queue SET state = 'started', started_at = now()"
            " WHERE id = %s",
            (entry,),
        )
        self.db.execute(
            "UPDATE resource_queue SET state = 'finished', finished_at = now()"
            " WHERE id = %s",
            (entry,),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM resource_queue WHERE id = %s", (entry,)
            ).fetchone()[0],
            "finished",
        )

    def test_work_record_names_exactly_one_item_and_closes_whole(self):
        import psycopg

        seat = self._worker()
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "INSERT INTO work_records (worker_id) VALUES (%s)",
                    (seat,),
                )
        repo = self._repo()
        issue = self._issue(repo)
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', 'signal.system') RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        # A close stamps its moment and its outcome
        # together, or neither.
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "UPDATE work_records SET finished_at = now()"
                    " WHERE id = %s",
                    (job,),
                )
        self.db.execute(
            "UPDATE work_records SET finished_at = now(), outcome = 'landed',"
            " proof = 'PR #1801' WHERE id = %s",
            (job,),
        )

    def test_worktree_and_job_name_each_other(self):
        repo = self._repo()
        issue = self._issue(repo)
        seat = self._worker()
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, worker_id, issue_id)"
            " VALUES ('gpu', %s, %s) RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id, preparation)"
            " VALUES ('wt-1', '/tmp/wt-1', %s, 'clean tree at the base')"
            " RETURNING id",
            (repo,),
        ).fetchone()[0]
        job = self.db.execute(
            "INSERT INTO work_records"
            " (worker_id, issue_id, resource_queue_id, worktree_queue_id)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (seat, issue, entry, tree),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE worktree_queue SET state = 'taken', taken_at = now(),"
            " job_id = %s WHERE id = %s",
            (job, tree),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT job_id FROM worktree_queue WHERE id = %s", (tree,)
            ).fetchone()[0],
            job,
        )

    def test_figure_flags_stand_in_the_closed_set(self):
        import psycopg

        self.db.execute(
            "INSERT INTO sanitized_texts (source_ref, body, flags)"
            " VALUES ('entry-1', 'the condensed line', ARRAY['facepalm'])"
        )
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "INSERT INTO sanitized_texts (source_ref, body, flags)"
                    " VALUES ('entry-2', 'x', ARRAY['unlisted'])"
                )
        count = self.db.execute(
            "SELECT count(*) FROM sanitized_texts"
            " WHERE 'facepalm' = ANY(flags)"
        ).fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
