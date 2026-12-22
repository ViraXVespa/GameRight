"""The read layer (GR #1767): the settled SQL design's
composition standing where the standing projection
stood — plain views as the model-side composition, the
prepared presentation state as materialized views over
them, refreshed on the writes' notifications, and the
serve's reads answering from this layer alone.

The specimens: standing_state reads whole in one
request over a populated database, and the per-panel
views read alone; a write's notification refreshes the
prepared state, and the refresh's own record — its
generation and the keys that drove it — is the proof
the state moved, never a timing; a draw after a
write but before its refresh binds the old prepared
state, because a draw is a bind, never a computation;
the census is a query over the domain tables; one
pull request's verdict composes from its row's checks;
and the figures accounting is a count over the
sanitized_texts rows carrying the flags value — no
figure table stands to find.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainread, domainschema  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class DomainReadShapeTests(unittest.TestCase):
    """The statement inventory, no server: the layer
    this build stands is the design's settled form —
    views and materialized views over the domain
    tables, and nothing that reads a journal or a
    projection."""

    def test_panels_are_the_composed_set(self):
        self.assertEqual(
            set(domainread.PANEL_NAMES),
            {
                "workers", "issues", "pull_requests", "triggers",
                "flag_stops", "resource_entries",
                "worktree_entries", "figures", "relations", "state",
            },
        )

    def test_no_statement_reads_a_journal_or_projection(self):
        whole = "\n".join(domainread.READ_STATEMENTS).lower()
        for absent in ("from events", "journal", "standing_claims",
                       "standing_desks", "typed_"):
            self.assertNotIn(absent, whole)

    def test_no_statement_builds_a_figure_or_claims_table(self):
        whole = "\n".join(domainread.READ_STATEMENTS)
        for absent in ("figure_hits", "CREATE TABLE IF NOT EXISTS claims",
                       "CREATE TABLE IF NOT EXISTS desks"):
            self.assertNotIn(absent, whole)

    def test_every_composed_table_stands_notified(self):
        self.assertEqual(
            set(domainread.NOTIFIED_TABLES),
            {
                "repositories", "workers", "issues", "issue_labels",
                "pull_requests", "assignments", "resource_queue",
                "worktree_queue", "work_records", "triggers",
                "trigger_fires", "flag_stops", "sanitized_texts",
                "deliveries",
            },
        )


class DomainReadPostgresTests(unittest.TestCase):
    """The read layer over a real Postgres server: the
    composition, the refresh, and the serve's reads,
    proved on a scratch database the run creates. The
    class stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server; elsewhere it skips with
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

        cls._scratch = f"gr_read_test_{uuid.uuid4().hex[:12]}"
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
        self._fixtures()

    def tearDown(self):
        self.db.close()

    # -- standing fixtures -------------------------------

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-1767-read-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, 'signal.page', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title, milestone)"
            " VALUES (%s, 1767, 'The read layer', 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO issue_labels (issue_id, label)"
            " VALUES (%s, 'task:signal'), (%s, 'priority:high')",
            (self.issue, self.issue),
        )
        self.pr = db.execute(
            "INSERT INTO pull_requests (repository_id, number, title, head,"
            " worker_id, checks) VALUES (%s, 1771, 'The read layer',"
            " 'abc123', %s, %s) RETURNING id",
            (
                self.repo,
                self.seat,
                '{"prove": {"state": "completed", "conclusion": "success",'
                ' "updated_at": "2026-12-22T10:00:00Z"}}',
            ),
        ).fetchone()[0]
        trigger = db.execute(
            "INSERT INTO triggers (name) VALUES ('size-sweep') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO trigger_fires (trigger_id, error)"
            " VALUES (%s, 'the judge refused')",
            (trigger,),
        )
        db.execute(
            "INSERT INTO flag_stops (worker_id, species, act, tree)"
            " VALUES (%s, 'approval', 'push', 'seat/1')",
            (self.seat,),
        )
        db.execute(
            "INSERT INTO resource_queue (queue, kind, worker_id, issue_id)"
            " VALUES ('gpu', 'render', %s, %s)",
            (self.seat, self.issue),
        )
        db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id,"
            " preparation) VALUES ('pool-1', '/tmp/pool-1', %s, 'clean tree')",
            (self.repo,),
        )
        db.execute(
            "INSERT INTO sanitized_texts (source_ref, body, flags)"
            " VALUES ('e1', 'one', '{facepalm}'),"
            " ('e2', 'two', '{facepalm}'), ('e3', 'three', '{}')"
        )
        db.commit()

    # -- the composition ---------------------------------

    def test_standing_state_reads_whole_in_one_request(self):
        rows = self.db.execute("SELECT panel, state FROM standing_state").fetchall()
        self.assertEqual(len(rows), 1)
        state = rows[0][1]
        self.assertEqual(
            set(state),
            {"workers", "issues", "pull_requests", "triggers",
             "flag_stops", "resources", "figures", "relations"},
        )
        worker = next(w for w in state["workers"] if w["id"] == self.seat)
        self.assertEqual(worker["desk_name"], "GameRight")
        self.assertEqual(worker["desk_id"], self.desk)
        issue = state["issues"][0]
        self.assertFalse(issue["is_claimed"])
        self.assertTrue(issue["can_claim"])
        self.assertEqual(issue["labels"], ["priority:high", "task:signal"])
        self.assertEqual(state["figures"], {"facepalm": 2})
        self.assertEqual(state["relations"][0]["name"], "GameRight")
        self.assertEqual(state["triggers"][0]["failed_fires"], 1)
        self.assertTrue(state["flag_stops"][0]["open"])
        self.assertEqual(len(state["resources"]["queue"]), 1)
        self.assertEqual(len(state["resources"]["worktrees"]), 1)

    def test_per_panel_views_read_alone(self):
        for view in (
            "standing_workers", "standing_issues", "standing_pull_requests",
            "standing_triggers", "standing_flag_stops",
            "standing_resource_entries", "standing_worktree_entries",
            "standing_figures", "standing_relations",
        ):
            rows = self.db.execute(f"SELECT * FROM {view}").fetchall()
            self.assertTrue(rows, f"{view} read empty over the fixtures")

    # -- the prepared state and its refresh ---------------

    def _refresher(self):
        import psycopg

        conn = psycopg.connect(self.dsn)
        refresher = domainread.PresentationRefresher(conn)
        refresher.listen()
        self.addCleanup(conn.close)
        return refresher

    def _await_refresh(self, refresher):
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                return record
        self.fail("no notification refreshed the prepared state")

    def test_a_write_refreshes_the_prepared_state_by_record(self):
        before = domainread.read_state(self.db)
        generation = before["presentation"]["generation"]
        self.assertIsNotNone(generation)
        refresher = self._refresher()
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-new-seat', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        record = self._await_refresh(refresher)
        self.assertIn("workers", record["keys"])
        self.assertGreater(record["generation"], generation)
        after = domainread.read_state(self.db)
        self.assertEqual(
            after["presentation"]["generation"], record["generation"]
        )
        names = [w["name"] for w in after["state"]["workers"]]
        self.assertIn("gr-new-seat", names)
        # No notice stands: no refresh stands to run.
        self.assertIsNone(refresher.refresh_pending())

    def test_a_draw_binds_the_prepared_state_until_refresh(self):
        refresher = self._refresher()
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-unrefreshed', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        drawn = domainread.read_state(self.db)
        names = [w["name"] for w in drawn["state"]["workers"]]
        self.assertNotIn("gr-unrefreshed", names)
        self._await_refresh(refresher)
        drawn = domainread.read_state(self.db)
        names = [w["name"] for w in drawn["state"]["workers"]]
        self.assertIn("gr-unrefreshed", names)

    def test_read_panel_reads_the_prepared_state(self):
        # The panel binds the prepared state as it stands:
        # built over the empty schema at apply, it reads
        # empty until a refresh prepares the fixtures.
        self.assertEqual(domainread.read_panel(self.db, "figures"), [])
        refresher = self._refresher()
        record = domainread.refresh_presentation(
            refresher.db, ["sanitized_texts"]
        )
        self.assertEqual(record["keys"], ["sanitized_texts"])
        rows = domainread.read_panel(self.db, "figures")
        self.assertEqual(rows, [{"flag": "facepalm", "hits": 2}])
        with self.assertRaises(ValueError):
            domainread.read_panel(self.db, "no-such-panel")

    # -- the census and the verdict ------------------------

    def test_the_census_is_a_query(self):
        census = domainread.read_census(self.db)
        self.assertEqual(census["workers"], {"total": 2, "open": 2, "finished": 0})
        self.assertEqual(census["issues"]["claimed"], 0)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = clock_timestamp()"
            " WHERE id = %s",
            (self.seat, self.issue),
        )
        self.db.commit()
        census = domainread.read_census(self.db)
        self.assertEqual(census["issues"]["claimed"], 1)
        self.assertEqual(census["figures"], {"facepalm": 2})
        self.assertEqual(census["resource_queue"], {"queued": 1})
        self.assertEqual(census["flag_stops"]["open"], 1)

    def test_pr_verdict_composes_from_the_rows_checks(self):
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["failing"], [])
        self.assertEqual(verdict["worker"], "gr-1767-read-seat")
        # A run standing unsettled: the wait is the verdict.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"in_progress\", \"conclusion\": null,"
            " \"updated_at\": \"\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["docs"])
        # A settled failure: red, naming the run.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"completed\","
            " \"conclusion\": \"failure\","
            " \"updated_at\": \"2026-12-22T10:05:00Z\"}}'::jsonb"
            " WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "red")
        self.assertEqual(verdict["failing"], ["docs"])

    def test_pr_verdict_names_the_unknown(self):
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 9999)
        self.assertEqual(verdict["state"], "unknown")

    def test_no_figure_table_stands(self):
        rows = self.db.execute(
            "SELECT table_name FROM information_schema.tables"
            " WHERE table_schema = 'public'"
        ).fetchall()
        names = {row[0] for row in rows}
        self.assertNotIn("figure_hits", names)
        self.assertNotIn("standing_figure_hits", names)
        matviews = {
            row[0]
            for row in self.db.execute(
                "SELECT matviewname FROM pg_matviews"
                " WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertIn("presentation_figures", matviews)
        self.assertIn("presentation_state", matviews)


if __name__ == "__main__":
    unittest.main()
