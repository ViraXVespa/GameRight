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

The work_records panel (GR #1786) carries the finished
Jobs: one row per Job the write side closed, the item
it worked in the repository's own naming, newest
finish first — and a Job still open stands nowhere in
it, because the panel is the Board's completed work,
not the work in hand.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402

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
                "workers", "issues", "groupings", "orders",
                "pull_requests",
                "triggers", "flag_stops", "work_records",
                "resource_entries", "worktree_entries", "figures",
                "relations", "state", "conditions", "corrections",
                "relay_entries", "wake_entries", "surface_observations",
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
                "deliveries", "reconciler_corrections",
                "relay_entries", "wake_entries",
                "surface_observations",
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
        # A grouping as the board authors it: an
        # umbrella and its member standing under it by
        # parentage — the derived grouping view carries
        # it, ready, its member counted.
        self.umbrella = db.execute(
            "INSERT INTO issues (repository_id, number, title, milestone)"
            " VALUES (%s, 1950, 'A prepared grouping', 'Signaling')"
            " RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO issues (repository_id, number, title, parent_id)"
            " VALUES (%s, 1951, 'Its member', %s)",
            (self.repo, self.umbrella),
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
        # The Jobs: one finished on the pull request, one
        # still open on the issue — the panel carries the
        # finished one alone.
        db.execute(
            "INSERT INTO work_records (worker_id, pull_request_id,"
            " desk, door, started_at, finished_at, outcome, proof)"
            " VALUES (%s, %s, 'GameRight', 'signal.page',"
            " '2026-12-22T08:00:00Z', '2026-12-22T09:00:00Z',"
            " 'finished', 'PR #1770')",
            (self.seat, self.pr),
        )
        db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " door, started_at) VALUES (%s, %s, 'GameRight',"
            " 'signal.page', '2026-12-22T10:30:00Z')",
            (self.seat, self.issue),
        )
        db.commit()

    # -- the composition ---------------------------------

    def test_read_series_answers_the_samples_window(self):
        # The sibling series read (GR #1818, the truth
        # pass): the samples table's standing window,
        # answered in the journal series' shape — the
        # rows inside the window in their order, the
        # frame standing when the window stands empty.
        import time

        now = time.time()
        ins = ("INSERT INTO samples (at, viewers, desks, workers, users)"
               " VALUES (to_timestamp(%s), %s, %s, %s, %s)")
        self.db.execute(ins, (now - 900, 1, 5, 6, 1))
        self.db.execute(ins, (now - 300, 1, 1, 2, 1))
        self.db.execute(ins, (now - 60, 2, 2, 3, 2))
        self.db.commit()
        series = domainread.read_series(self.db, now)
        self.assertEqual([p["workers"] for p in series["pts"]], [2, 3])
        self.assertEqual([p["desks"] for p in series["pts"]], [1, 2])
        self.assertEqual(series["t0"], series["pts"][0]["t"])
        self.assertEqual(series["t1"], series["pts"][-1]["t"])
        empty = domainread.read_series(self.db, now - 100000)
        self.assertEqual(empty["pts"], [])
        self.assertLess(empty["t0"], empty["t1"])

    def test_standing_state_reads_whole_in_one_request(self):
        rows = self.db.execute("SELECT panel, state FROM standing_state").fetchall()
        self.assertEqual(len(rows), 1)
        state = rows[0][1]
        self.assertEqual(
            set(state),
            {"workers", "issues", "groupings", "pull_requests", "triggers",
             "flag_stops", "work_records", "resources", "figures",
             "relations", "conditions", "corrections",
             "relay_entries", "wake_entries", "surface_observations"},
        )
        grouping = state["groupings"][0]
        self.assertEqual(grouping["number"], 1950)
        self.assertTrue(grouping["ready"])
        self.assertEqual(grouping["members"], 1)
        self.assertEqual(grouping["open_members"], 1)
        self.assertEqual(grouping["claimed_members"], 0)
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
        # The finished Job stands in the document with the
        # item in the repository's own naming; the open
        # Job on the issue stands nowhere in the panel.
        records = state["work_records"]
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["worker_name"], "gr-1767-read-seat")
        self.assertEqual(record["repo_owner"], "ViraXVespa")
        self.assertEqual(record["repo_name"], "GameRight")
        self.assertEqual(record["number"], 1771)
        self.assertEqual(record["title"], "The read layer")
        self.assertEqual(record["desk"], "GameRight")
        self.assertEqual(record["door"], "signal.page")
        self.assertEqual(record["outcome"], "finished")
        self.assertEqual(record["proof"], "PR #1770")

    def test_per_panel_views_read_alone(self):
        for view in (
            "standing_workers", "standing_issues", "standing_pull_requests",
            "standing_triggers", "standing_flag_stops",
            "standing_work_records",
            "standing_resource_entries", "standing_worktree_entries",
            "standing_figures", "standing_relations",
        ):
            rows = self.db.execute(f"SELECT * FROM {view}").fetchall()
            self.assertTrue(rows, f"{view} read empty over the fixtures")

    # -- the noticing (GR #1822) --------------------------

    def test_the_conditions_stand_named_in_the_document(self):
        db = self.db
        aged = "tstzrange(now() - interval '3 hours', NULL, '[)')"
        # A seat gone in the world, its finish never in
        # the tables (the corrected audit's live form):
        # aged on every trace it leaves, holding a claim
        # and an open Job.
        lifeless = db.execute(
            "INSERT INTO workers (name, kind, parent_id, sys_period)"
            " VALUES ('gr-lifeless', 'seat', %s, " + aged + ")"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        claimed = db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " claimed_by, claimed_at) VALUES (%s, 1901, 'Held', %s,"
            " now() - interval '3 hours') RETURNING id",
            (self.repo, lifeless),
        ).fetchone()[0]
        self.assertIsNotNone(claimed)
        db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " started_at) VALUES (%s, %s, 'GameRight',"
            " now() - interval '3 hours')",
            (lifeless, self.issue),
        )
        # A holder standing finished in the tables, its
        # claim standing (the branch's pictured form),
        # and a started resource entry under it.
        holder = db.execute(
            "INSERT INTO workers (name, kind, parent_id, standing)"
            " VALUES ('gr-finished-holder', 'seat', %s, 'finished')"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " claimed_by, claimed_at) VALUES (%s, 1902, 'Held', %s,"
            " now() - interval '1 hour')",
            (self.repo, holder),
        )
        db.execute(
            "INSERT INTO resource_queue (queue, kind, state, worker_id,"
            " issue_id, started_at) VALUES ('gpu', 'render', 'started',"
            " %s, %s, now() - interval '1 hour')",
            (holder, self.issue),
        )
        # The launcher's death, standing as its own row.
        db.execute(
            "INSERT INTO workers (name, kind, parent_id, standing,"
            " exit_state) VALUES ('gr-died', 'seat', %s, 'died',"
            " 'exit code 3')",
            (self.desk,),
        )
        # A taken worktree entry whose Job stands
        # finished.
        done_job = db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " started_at, finished_at, outcome) VALUES (%s, %s,"
            " 'GameRight', now() - interval '1 hour',"
            " now() - interval '30 minutes', 'finished') RETURNING id",
            (self.seat, self.issue),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id,"
            " state, job_id, taken_at) VALUES ('pool-taken',"
            " '/tmp/pool-taken', %s, 'taken', %s,"
            " now() - interval '30 minutes')",
            (self.repo, done_job),
        )
        # The two silences that are not deaths: a worker
        # stopped on a flag (its stop explains it), and a
        # root the assignments table names.
        stopped = db.execute(
            "INSERT INTO workers (name, kind, parent_id, sys_period)"
            " VALUES ('gr-stopped', 'seat', %s, " + aged + ")"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO flag_stops (worker_id, species, stopped_at)"
            " VALUES (%s, 'approval', now() - interval '3 hours')",
            (stopped,),
        )
        old_root = db.execute(
            "INSERT INTO workers (name, kind, sys_period)"
            " VALUES ('OldDesk', 'desk', " + aged + ") RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name)"
            " VALUES (%s, 'OldDesk')",
            (old_root,),
        )
        # The reconciler's corrections, persisted.
        db.execute(
            "INSERT INTO reconciler_corrections"
            " (kind, table_name, row_id, ground, corrected_at)"
            " VALUES ('orphaned-job', 'work_records', 41,"
            " 'the worker stands finished; its open Job is"
            " closed as reconciled', now() - interval '1 minute'),"
            " ('stale-claim', 'issues', 42,"
            " 'the holder stands finished; the claim is"
            " released', now())"
        )
        db.commit()

        conditions = db.execute(
            "SELECT condition, \"table\", key, ground"
            " FROM standing_conditions"
        ).fetchall()
        by_pair = {(c[0], c[2]): c for c in conditions}
        self.assertEqual(
            set(by_pair),
            {
                ("stale-claim", "ViraXVespa/GameRight#1901"),
                ("stale-claim", "ViraXVespa/GameRight#1902"),
                ("orphaned-job", "gr-lifeless"),
                ("stranded-worktree", "pool-taken"),
                ("stranded-resource", "gpu"),
                ("died-unexpectedly", "gr-died"),
                ("died-unexpectedly", "gr-lifeless"),
                ("quiet-seat-residue", "gr-lifeless"),
            },
        )
        # Each ground states the form the instance
        # presents: the audit's unseen form named as
        # such, the branch's pictured form in its words,
        # the death with its exit state.
        self.assertIn("no sign of life",
                      by_pair[("stale-claim",
                               "ViraXVespa/GameRight#1901")][3])
        self.assertIn("stands finished",
                      by_pair[("stale-claim",
                               "ViraXVespa/GameRight#1902")][3])
        self.assertIn("exit code 3",
                      by_pair[("died-unexpectedly", "gr-died")][3])
        self.assertIn("bounded",
                      by_pair[("died-unexpectedly", "gr-lifeless")][3])

        # The aged standing stands on the worker rows:
        # the lifeless seat aged with its last movement,
        # the stopped and the root unaged, the died row
        # carrying its exit state.
        workers = {
            w[0]: w for w in db.execute(
                "SELECT name, stale, stale_since, exit_state"
                " FROM standing_workers").fetchall()
        }
        self.assertTrue(workers["gr-lifeless"][1])
        self.assertIsNotNone(workers["gr-lifeless"][2])
        self.assertFalse(workers["gr-stopped"][1])
        self.assertFalse(workers["OldDesk"][1])
        self.assertEqual(workers["gr-died"][3], "exit code 3")

        # The prepared document carries both members,
        # the corrections newest first with their
        # grounds, and the census counts the conditions
        # by class.
        refresher = self._refresher()
        domainread.refresh_presentation(refresher.db, ["workers"])
        drawn = domainread.read_state(self.db)
        self.assertEqual(
            {(c["condition"], c["key"])
             for c in drawn["state"]["conditions"]},
            set(by_pair),
        )
        corrections = drawn["state"]["corrections"]
        self.assertEqual([c["kind"] for c in corrections],
                         ["stale-claim", "orphaned-job"])
        self.assertIn("released", corrections[0]["ground"])
        panel = domainread.read_panel(self.db, "conditions")
        self.assertEqual(len(panel), len(conditions))
        census = domainread.read_census(self.db)
        self.assertEqual(census["reconciler"]["corrections"], 2)
        self.assertEqual(
            census["reconciler"]["conditions"],
            {"stale-claim": 2, "orphaned-job": 1,
             "stranded-worktree": 1, "stranded-resource": 1,
             "died-unexpectedly": 2, "quiet-seat-residue": 1},
        )
        self.assertEqual(census["workers"]["died"], 1)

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

    def test_worker_rows_carry_the_last_movement_stamp(self):
        # GR #1891: the seat's last movement stands on
        # its row beside the stale flag, on every row —
        # the flag's basis, stated, so a consumer prices
        # the quiet as a duration from the stamp and
        # never as a verdict standing alone. The aged
        # seat's stamp is its Job's start (its newest
        # trace); its stale_since is that same stamp,
        # named as the flag's moment; a live seat's
        # stamp stands recent beside its unaged flag.
        db = self.db
        refresher = self._refresher()
        aged = "tstzrange(now() - interval '3 hours', NULL, '[)')"
        quiet = db.execute(
            "INSERT INTO workers (name, kind, parent_id, sys_period)"
            " VALUES ('gr-quiet-seat', 'seat', %s, " + aged + ")"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        job_start = db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " started_at) VALUES (%s, %s, 'GameRight',"
            " now() - interval '3 hours') RETURNING started_at",
            (quiet, self.issue),
        ).fetchone()[0]
        db.commit()
        rows = {
            w[0]: w for w in db.execute(
                "SELECT name, stale, stale_since, last_movement"
                " FROM standing_workers").fetchall()
        }
        self.assertTrue(rows["gr-quiet-seat"][1])
        self.assertEqual(rows["gr-quiet-seat"][3], job_start)
        self.assertEqual(rows["gr-quiet-seat"][2],
                         rows["gr-quiet-seat"][3])
        self.assertFalse(rows["gr-1767-read-seat"][1])
        self.assertIsNotNone(rows["gr-1767-read-seat"][3])
        # The prepared state carries the stamp through:
        # the panel's row and the composed document's
        # member state it under the same name.
        self._await_refresh(refresher)
        panel = {w["name"]: w for w in
                 domainread.read_panel(self.db, "workers")}
        self.assertEqual(panel["gr-quiet-seat"]["last_movement"],
                         job_start)
        drawn = domainread.read_state(self.db)
        member = {w["name"]: w for w in drawn["state"]["workers"]}
        self.assertIn("last_movement", member["gr-quiet-seat"])
        self.assertIsNotNone(member["gr-quiet-seat"]["last_movement"])

    def test_a_deferred_refresh_keeps_its_keys_and_retries_whole(self):
        # GR #1891: a refresh cycle in flight across the
        # read layer's own re-application meets a panel
        # that does not stand at that moment. The cycle
        # defers — its record names the deferral and the
        # panel — the keys stand pending, and the retry
        # after the panel stands again recomposes whole.
        # The frozen census stood on this class ending
        # the serve's refresher thread instead.
        refresher = self._refresher()
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-deferred-seat', 'seat', %s)",
            (self.desk,),
        )
        self.db.commit()
        self.db.execute("DROP MATERIALIZED VIEW presentation_workers")
        self.db.commit()
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                break
        self.assertIsNotNone(record)
        self.assertEqual(record["form"], "deferred")
        self.assertIn("presentation_workers", record["deferred"])
        self.assertIn("workers", refresher.pending)
        # The panel stands again (the re-application's
        # own act), and the standing keys' retry
        # recomposes the state whole.
        domainread.apply_read_layer(self.db)
        record = refresher.refresh_pending()
        self.assertIsNotNone(record)
        self.assertEqual(record["deferred"], [])
        self.assertEqual(refresher.pending, [])
        names = [w["name"] for w in
                 domainread.read_state(self.db)["state"]["workers"]]
        self.assertIn("gr-deferred-seat", names)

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

    def test_finished_workers_dissolve_out_of_the_current_set(self):
        # GR #1843: the composed current state carries
        # the current set alone. The fixtures stand a
        # desk and an open seat; this specimen adds a
        # seat that finishes, a seat that dies under the
        # launcher, and a seat parked on the relay, and
        # claims the fixture issue under the finished
        # seat — the stale-claim form, whose holder's
        # desk the issue's own member states.
        refresher = self._refresher()
        db = self.db
        done = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-done-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (done,))
        db.execute(
            "INSERT INTO workers (name, kind, parent_id, standing,"
            " exit_state) VALUES ('gr-died-seat', 'seat', %s, 'died',"
            " 'exit code 3')",
            (self.desk,))
        parked = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-parked-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        entry = db.execute(
            "INSERT INTO relay_entries (from_worker_id,"
            " target_worker_id, message) VALUES (%s, %s, 'which way?')"
            " RETURNING id",
            (parked, self.desk),
        ).fetchone()[0]
        db.execute(
            "UPDATE workers SET direction_relay_id = %s WHERE id = %s",
            (entry, parked))
        db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (done, self.issue))
        db.commit()

        # The by-id composition stands whole: every
        # worker stands in standing_workers, the
        # finished holder among them.
        whole = {r[0] for r in db.execute(
            "SELECT name FROM standing_workers").fetchall()}
        self.assertEqual(
            whole,
            {"GameRight", "gr-1767-read-seat", "gr-done-seat",
             "gr-died-seat", "gr-parked-seat"})
        # The current set dissolves exactly the
        # finished: the open, the died and the parked
        # stand; the finished stands nowhere in it.
        current = {r[0] for r in db.execute(
            "SELECT name FROM standing_current_workers").fetchall()}
        self.assertEqual(
            current,
            {"GameRight", "gr-1767-read-seat", "gr-died-seat",
             "gr-parked-seat"})

        record = self._await_refresh(refresher)
        self.assertIn("workers", record["keys"])
        drawn = domainread.read_state(db)
        self.assertEqual(
            {w["name"] for w in drawn["state"]["workers"]}, current)
        by_name = {w["name"]: w for w in drawn["state"]["workers"]}
        self.assertEqual(by_name["gr-died-seat"]["exit_state"],
                         "exit code 3")
        self.assertTrue(by_name["gr-parked-seat"]["direction_requested"])
        panel = domainread.read_panel(db, "workers")
        self.assertEqual({w["name"] for w in panel}, current)

        # The claimed item states its finished holder's
        # desk on its own member, in the plain view and
        # in the document alike.
        issue = db.execute(
            "SELECT claimed_by_name, claimed_by_desk_name"
            " FROM standing_issues WHERE id = %s",
            (self.issue,)).fetchone()
        self.assertEqual(issue, ("gr-done-seat", "GameRight"))
        drawn_issue = drawn["state"]["issues"][0]
        self.assertEqual(drawn_issue["claimed_by_desk_name"], "GameRight")

        # The dissolve is a composition act, not a
        # deletion: the finished record stands whole in
        # the workers table, and its open version
        # stands in the history twin.
        row = db.execute(
            "SELECT name, standing FROM workers WHERE id = %s",
            (done,)).fetchone()
        self.assertEqual(row, ("gr-done-seat", "finished"))
        versions = db.execute(
            "SELECT standing FROM workers_history WHERE id = %s",
            (done,)).fetchall()
        self.assertEqual(versions, [("open",)])

        # The census still counts the tables whole —
        # it is a count over tables, not the current set.
        census = domainread.read_census(db)
        self.assertEqual(census["workers"]["total"], 5)
        self.assertEqual(census["workers"]["finished"], 1)
        self.assertEqual(census["workers"]["died"], 1)

        # Adoption's form: the read layer re-stood over
        # the standing prepared state (its restated
        # panels dropped and rebuilt by the apply), and
        # the document still draws the current set.
        domainread.apply_read_layer(db)
        refresher2 = self._refresher()
        domainread.refresh_presentation(refresher2.db, ["workers"])
        drawn = domainread.read_state(db)
        self.assertEqual(
            {w["name"] for w in drawn["state"]["workers"]}, current)
        panel = domainread.read_panel(db, "workers")
        self.assertEqual({w["name"] for w in panel}, current)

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

    # -- the work records panel ---------------------------

    def _worker_event(self, kind, at, **kw):
        return make_event(
            kind, occurred_at=at, observed_at=at, provenance="observed",
            source_key=f"test:{kind}:{at}", source_record={},
            ingress="surfacemonitor", **kw)

    def test_a_finished_job_stands_in_the_prepared_panel(self):
        refresher = self._refresher()
        writer = domainwrite.DomainWriter(self.db)
        started = self._worker_event(
            "worker.started", 1797926400.0, worker="gr-1786-seat",
            sub_contact="GameRight", door="signal.page",
            refs={"issue_ref": "ViraXVespa/GameRight#1767",
                  "parent": "GameRight"},
            label="the work records panel")
        self.assertEqual(
            writer.worker_event(started),
            ["worker.opened", "work_record.opened"])
        finished = self._worker_event(
            "worker.finished", 1797937200.0, worker="gr-1786-seat",
            sub_contact="GameRight", door="signal.page",
            refs={"issue_ref": "ViraXVespa/GameRight#1767",
                  "proof_ref": "PR #1780", "parent": "GameRight"})
        self.assertEqual(
            writer.worker_event(finished),
            ["worker.finished", "work_record.closed"])
        # The plain view carries the closed Job at once,
        # newest finish first, the fixture's behind it;
        # the still-open Job stands nowhere in it.
        view = self.db.execute(
            "SELECT worker_name, number, outcome, proof"
            " FROM standing_work_records").fetchall()
        self.assertEqual(
            view,
            [("gr-1786-seat", 1767, "finished", "PR #1780"),
             ("gr-1767-read-seat", 1771, "finished", "PR #1770")])
        # A draw before the refresh binds the prepared
        # state as it stood: no work records yet.
        drawn = domainread.read_state(self.db)
        self.assertEqual(drawn["state"]["work_records"], [])
        self.assertEqual(domainread.read_panel(self.db, "work_records"), [])
        # The writes' notifications drive the refresh, and
        # the refresh's record names the table among them.
        record = self._await_refresh(refresher)
        self.assertIn("work_records", record["keys"])
        records = domainread.read_state(self.db)["state"]["work_records"]
        self.assertEqual(
            [(r["worker_name"], r["number"], r["proof"]) for r in records],
            [("gr-1786-seat", 1767, "PR #1780"),
             ("gr-1767-read-seat", 1771, "PR #1770")])
        self.assertEqual(records[0]["repo_owner"], "ViraXVespa")
        self.assertEqual(records[0]["title"], "The read layer")
        self.assertEqual(records[0]["outcome"], "finished")
        panel = domainread.read_panel(self.db, "work_records")
        self.assertEqual(
            [r["proof"] for r in panel], ["PR #1780", "PR #1770"])

    # -- the census and the verdict ------------------------

    def test_the_census_is_a_query(self):
        census = domainread.read_census(self.db)
        self.assertEqual(census["workers"],
                         {"total": 2, "open": 2, "finished": 0, "died": 0})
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

    def test_pr_verdict_carries_the_standing_output_form(self):
        # GR #1899: the serve form renders the answer
        # by its status, its table, and its fields —
        # the composition carries all three, in the
        # canonical read's own shapes.
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["status"], "PASS")
        self.assertEqual(
            verdict["table"],
            ["PR verify: judged checks: name, status, conclusion",
             "prove\tcompleted\tsuccess"])
        self.assertEqual(verdict["fields"]["state"], "green")
        self.assertEqual(verdict["fields"]["checks"], 1)

    def test_pr_verdict_judges_only_the_standing_heads_runs(self):
        # A fact attributed to another head stands in
        # the record, outside the judged set: the
        # foreign head's unsettled run does not hold
        # this head's verdict open.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"tag\": {\"state\": \"queued\", \"conclusion\": null,"
            " \"updated_at\": \"2026-12-22T10:06:00Z\","
            " \"head_sha\": \"merge999\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["status"], "PASS")
        self.assertEqual([c["name"] for c in verdict["checks"]], ["prove"])
        # A fact attributed to the standing head joins
        # the judged set, and its wait is the verdict.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"queued\", \"conclusion\": null,"
            " \"updated_at\": \"2026-12-22T10:07:00Z\","
            " \"head_sha\": \"abc123\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["docs"])
        self.assertEqual(verdict["status"], "FAIL")

    def test_pr_verdict_over_a_blank_head_is_unknown(self):
        # A row naming no head: no verdict is derived
        # over checks that cannot be attributed, and
        # the answer states the ground — never a green
        # composed over a head it cannot name.
        self.db.execute(
            "UPDATE pull_requests SET head = '' WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unknown")
        self.assertEqual(verdict["status"], "FAIL")
        self.assertIn("names no head", verdict["lines"][0])

    # -- the stamp's carriage and the quiet's ground (GR #1931) --

    def _seat_worker(self, name, current_item=""):
        worker = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id, current_item)"
            " VALUES (%s, 'seat', %s, %s) RETURNING id",
            (name, self.desk, current_item),
        ).fetchone()[0]
        self.db.commit()
        return worker

    def _version(self, worker):
        return self.db.execute(
            "SELECT lower(sys_period) FROM workers WHERE id = %s",
            (worker,)).fetchone()[0]

    def _last_movement(self, worker):
        return self.db.execute(
            "SELECT last_movement FROM standing_worker_movements"
            " WHERE worker_id = %s", (worker,)).fetchone()[0]

    def _quiet(self, worker):
        return self.db.execute(
            "SELECT quiet_kind, quiet_object FROM standing_workers"
            " WHERE id = %s", (worker,)).fetchone()

    def _pull_request(self, number, worker=None, checks="{}",
                      state="open"):
        pr = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number, title,"
            " state, worker_id, checks) VALUES (%s, %s, 'the work',"
            " %s, %s, %s::jsonb) RETURNING id",
            (self.repo, number, state, worker, checks),
        ).fetchone()[0]
        self.db.commit()
        return pr

    def test_movement_carries_the_pull_requests_trace(self):
        # The morning's specimen in its cured form: a
        # seat mid-CI-wait, its pull request's record
        # moving as its checks land — the stamp reads
        # the movement the house already reads.
        worker = self._seat_worker("gr-ci-seat")
        pr = self._pull_request(2901, worker=worker)
        self.db.execute(
            "UPDATE pull_requests SET updated_at = %s::timestamptz"
            " + interval '3 hours' WHERE id = %s",
            (self._version(worker), pr),
        )
        self.db.commit()
        moved = self.db.execute(
            "SELECT updated_at FROM pull_requests WHERE id = %s",
            (pr,)).fetchone()[0]
        self.assertEqual(self._last_movement(worker), moved)
        # The same trace through the seat's Job, where
        # the request's own row names no holder.
        other = self._seat_worker("gr-job-seat")
        pr2 = self._pull_request(2902)
        self.db.execute(
            "INSERT INTO work_records (worker_id, pull_request_id,"
            " desk) VALUES (%s, %s, 'GameRight')",
            (other, pr2),
        )
        self.db.execute(
            "UPDATE pull_requests SET updated_at = %s::timestamptz"
            " + interval '4 hours' WHERE id = %s",
            (self._version(other), pr2),
        )
        self.db.commit()
        moved = self.db.execute(
            "SELECT updated_at FROM pull_requests WHERE id = %s",
            (pr2,)).fetchone()[0]
        self.assertEqual(self._last_movement(other), moved)

    def test_movement_carries_the_host_queue_trace(self):
        # A job standing in the host queue is the
        # worker's work moving off this record's
        # surface; its moments are the stamp's traces.
        worker = self._seat_worker("gr-queue-seat")
        self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state, worker_id,"
            " queued_at, started_at, finished_at) VALUES ('gpu',"
            " 'render', 'finished', %s, %s::timestamptz,"
            " %s::timestamptz + interval '1 hour',"
            " %s::timestamptz + interval '3 hours')",
            (worker, self._version(worker), self._version(worker),
             self._version(worker)),
        )
        self.db.commit()
        self.assertEqual(
            self._last_movement(worker),
            self.db.execute(
                "SELECT finished_at FROM resource_queue"
                " WHERE worker_id = %s", (worker,)).fetchone()[0])

    def test_movement_carries_the_claimed_issues_trace(self):
        worker = self._seat_worker("gr-claim-seat")
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = %s,"
            " updated_at = %s::timestamptz + interval '3 hours'"
            " WHERE id = %s",
            (worker, self._version(worker), self._version(worker),
             self.issue),
        )
        self.db.commit()
        self.assertEqual(
            self._last_movement(worker),
            self.db.execute(
                "SELECT updated_at FROM issues WHERE id = %s",
                (self.issue,)).fetchone()[0])

    def test_quiet_ground_names_the_waits(self):
        # The direction wait, first in the order the
        # waits bind — it stands over a host-queue row
        # the same worker also carries.
        directed = self._seat_worker("gr-directed-seat")
        entry = self.db.execute(
            "INSERT INTO relay_entries (from_worker_id,"
            " target_worker_id, message) VALUES (%s, %s, 'which door?')"
            " RETURNING id",
            (directed, self.desk),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE workers SET direction_relay_id = %s WHERE id = %s",
            (entry, directed),
        )
        self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state, worker_id,"
            " started_at) VALUES ('gpu', 'render', 'started', %s,"
            " clock_timestamp())",
            (directed,),
        )
        self.db.commit()
        self.assertEqual(self._quiet(directed),
                         ("direction", f"relay entry {entry}"))
        # The host queue's wait, and its object.
        queued = self._seat_worker("gr-queued-seat")
        self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state, worker_id,"
            " started_at) VALUES ('gpu', 'render', 'started', %s,"
            " clock_timestamp())",
            (queued,),
        )
        self.db.commit()
        self.assertEqual(self._quiet(queued),
                         ("host-queue", "gpu queue, render, started"))
        # The CI wait: an open request whose checks
        # stand unsettled; then the merge wait, once
        # they settle.
        waiting = self._seat_worker("gr-waiting-seat")
        self._pull_request(
            2903, worker=waiting,
            checks='{"prove": {"state": "queued", "conclusion": null,'
                   ' "updated_at": "", "head_sha": "abc"}}')
        self.assertEqual(
            self._quiet(waiting),
            ("ci", "ViraXVespa/GameRight#2903"))
        self.db.execute(
            "UPDATE pull_requests SET checks ="
            " '{\"prove\": {\"state\": \"completed\","
            " \"conclusion\": \"success\", \"updated_at\": \"\","
            " \"head_sha\": \"abc\"}}'::jsonb"
            " WHERE number = 2903")
        self.db.commit()
        self.assertEqual(
            self._quiet(waiting),
            ("merge", "ViraXVespa/GameRight#2903"))
        # What remains: the seat's own local course,
        # and the item it stands on as its object.
        local = self._seat_worker("gr-local-seat",
                                  current_item="the prove run")
        self.assertEqual(self._quiet(local),
                         ("local-course", "the prove run"))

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
        self.assertIn("presentation_work_records", matviews)
        self.assertIn("presentation_state", matviews)


if __name__ == "__main__":
    unittest.main()
