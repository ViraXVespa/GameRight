from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN, _scratch_dsn
from test_domainconditions_2 import StandingConditionsPostgres_part2


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class StandingConditionsPostgresTests(unittest.TestCase, StandingConditionsPostgres_part2):
    """The conditions' specimens against one scratch
    database, dropped and re-stood per class in the
    domain suites' form."""

    _scratch = "gr_conditions_test"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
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
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-seat-a', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.system', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " milestone) VALUES (%s, 1945, 'Conditions',"
            " 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self):
        return self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition' ORDER BY id"
        ).fetchall()

    # -- GR #1945: the heavy job's age ----------------

    def test_heavy_job_past_its_bound_fires_once(self):
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state,"
            " worker_id, started_at) VALUES ('heavy-cpu',"
            " 'suite', 'started', %s,"
            " clock_timestamp() - interval '2 hours')"
            " RETURNING id",
            (self.seat,),
        ).fetchone()[0]
        self.db.commit()
        result = self._pass()
        key = f"heavy-cpu:suite:{entry}"
        self.assertEqual(result.fired, [key])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][0], key)
        self.assertEqual(
            wakes[0][1]["condition"], "heavy-job-overrun")
        again = self._pass()
        self.assertEqual(again.fired, [])
        self.assertEqual(len(self._wakes()), 1)

    def test_heavy_job_inside_its_bound_is_silence(self):
        self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state,"
            " worker_id, started_at) VALUES ('heavy-cpu',"
            " 'suite', 'started', %s,"
            " clock_timestamp() - interval '5 minutes')",
            (self.seat,),
        )
        self.db.commit()
        result = self._pass()
        self.assertEqual(result.fired, [])
        self.assertEqual(self._wakes(), [])

    # -- GR #1946: the census against the database ----

    def test_census_disagreement_fires_once_per_instance(self):
        self.db.execute(
            "UPDATE presentation_refreshes"
            " SET refreshed_at = clock_timestamp()"
            " - interval '1 hour'")
        self.db.commit()
        result = self._pass()
        self.assertIn("presentation", result.fired)
        self.assertIn("presentation-workers", result.fired)
        again = self._pass()
        self.assertNotIn("presentation", again.fired)
        self.assertNotIn("presentation-workers", again.fired)
        self.db.execute(
            "INSERT INTO presentation_refreshes (keys, form)"
            " VALUES (%s, 'specimen')", (["catch-up"],))
        self.db.commit()
        settled = self._pass()
        self.assertNotIn("presentation", settled.fired)

    # -- GR #1947: the quiet seat's residue -----------

    def test_quiet_seat_with_no_ground_fires_once(self):
        self.db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " sys_period) VALUES ('gr-seat-quiet', 'seat', %s,"
            " tstzrange(clock_timestamp() - interval '3 hours',"
            " NULL))",
            (self.desk,),
        )
        self.db.commit()
        # GR #2617: the quiet ground stands on the
        # prepared workers panel — the refresh stands
        # the generation the pass pictures, as the
        # serve's cycle stands it before the pass.
        domainread.refresh_presentation(self.db)
        result = self._pass()
        self.assertEqual(result.fired, ["gr-seat-quiet"])
        again = self._pass()
        self.assertEqual(again.fired, [])

    # -- GR #1951: the machinery close ----------------

    def test_observed_end_closes_the_row_by_machinery(self):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk) VALUES (%s, %s, 'GameRight') RETURNING id",
            (self.seat, self.issue),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (self.seat, self.issue),
        )
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, source_key, occurred_at) VALUES"
            " ('gr-seat-a', 'finished', 'Seat ended.',"
            " 'specimen:gr-seat-a:finished',"
            " clock_timestamp() - interval '30 minutes')")
        # The Monitor's sink stamps the seat's row in
        # the same act (GR #2239): the finish reads
        # not-alive at its own moment, and the
        # condition reads the stamp.
        self.db.execute(
            "UPDATE workers SET alive = false,"
            " last_seen = clock_timestamp()"
            " - interval '30 minutes' WHERE id = %s",
            (self.seat,))
        self.db.commit()
        result = self._pass()
        kinds = [c.kind for c in result.corrections]
        self.assertIn("unclosed-end", kinds)
        standing = self.db.execute(
            "SELECT standing FROM workers WHERE id = %s",
            (self.seat,),
        ).fetchone()[0]
        self.assertEqual(standing, "finished")
        closed = self.db.execute(
            "SELECT outcome, finished_at IS NOT NULL"
            " FROM work_records WHERE id = %s",
            (job,),
        ).fetchone()
        self.assertEqual(closed, ("finished", True))
        claim = self.db.execute(
            "SELECT claimed_by FROM issues WHERE id = %s",
            (self.issue,),
        ).fetchone()[0]
        self.assertIsNone(claim)
        again = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in again.corrections])

    def test_no_observed_end_no_close(self):
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        standing = self.db.execute(
            "SELECT standing FROM workers WHERE id = %s",
            (self.seat,),
        ).fetchone()[0]
        self.assertEqual(standing, "open")

    # -- GR #2298: the board-closed leg ---------------

    def _board_closed_seat(self, closed_ago="2 hours",
                           seat_ago="3 hours",
                           job_ago="3 hours"):
        """A seat standing open on an item the board
        shows closed: its row aged, the issue inserted
        already closed with its close aged, and its
        Job opened before the close."""
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " sys_period) VALUES ('gr-seat-board', 'seat',"
            " %s, tstzrange(clock_timestamp()"
            f" - interval '{seat_ago}', NULL))"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number,"
            " title, milestone, state, sys_period,"
            " closed_at) VALUES"
            " (%s, 2298, 'Board closed', 'Signaling',"
            " 'closed', tstzrange(clock_timestamp()"
            f" - interval '{closed_ago}', NULL),"
            " clock_timestamp()"
            f" - interval '{closed_ago}')"
            " RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, started_at) VALUES (%s, %s, 'GameRight',"
            f" clock_timestamp() - interval '{job_ago}')"
            " RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        return seat, issue, job

    def test_board_closed_item_closes_the_row_by_machinery(self):
        seat, issue, job = self._board_closed_seat()
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (seat, issue),
        )
        self.db.commit()
        closed_at = self.db.execute(
            "SELECT closed_at FROM issues"
            " WHERE id = %s", (issue,),
        ).fetchone()[0]
        result = self._pass()
        self.assertIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "finished")
        closed = self.db.execute(
            "SELECT outcome, finished_at FROM work_records"
            " WHERE id = %s", (job,),
        ).fetchone()
        self.assertEqual(closed, ("finished", closed_at))
        self.assertIsNone(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s",
                (issue,),
            ).fetchone()[0])
        again = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in again.corrections])

    def test_board_closed_row_rewritten_engagement_aged_closes(self):
        # GR #2469: the seat's row version stands
        # minutes old — a redelivered start's re-open
        # rewrote it, the GR #2464 drain's form —
        # while its engagement and its item's close
        # both stand hours aged. The hour reads the
        # engagement, so the machinery closes the row
        # the version's birth would have held open.
        seat, issue, job = self._board_closed_seat(
            seat_ago="5 minutes")
        result = self._pass()
        self.assertIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "finished")
        self.assertEqual(
            self.db.execute(
                "SELECT outcome FROM work_records"
                " WHERE id = %s", (job,),
            ).fetchone()[0],
            "finished")

    def test_board_closed_fresh_engagement_no_close(self):
        # GR #2469's other face: the row stands hours
        # old but the engagement itself stands inside
        # its first hour — the seat is in its landing
        # tail on the closed item, and the engagement's
        # hour, not the row's, is the guard's measure.
        seat, issue, job = self._board_closed_seat(
            job_ago="30 minutes")
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "open")

    def test_board_close_inside_its_grace_no_close(self):
        seat, issue, job = self._board_closed_seat(
            closed_ago="30 minutes")
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "open")

    def test_board_closed_item_with_an_open_stop_no_close(self):
        seat, issue, job = self._board_closed_seat()
        self.db.execute(
            "INSERT INTO flag_stops (worker_id, species)"
            " VALUES (%s, 'approval')",
            (seat,),
        )
        self.db.commit()
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "open")

    def test_board_closed_item_with_a_later_engagement_no_close(self):
        seat, issue, job = self._board_closed_seat()
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, started_at) VALUES (%s, %s, 'GameRight',"
            " clock_timestamp() - interval '30 minutes')",
            (seat, self.issue),
        )
        self.db.commit()
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "open")

    def test_board_closed_engagement_begun_after_close_closes(self):
        # GR #2469's second term: the seat's only
        # engagement began after its item closed — a
        # successor dispatched onto a card that closed
        # under its predecessor, the enrollment finished
        # past its card's close. The engagement is the
        # evidence the leg judges, not a bar to judging
        # it: begun 90 minutes ago against a close two
        # hours standing, it closes by machinery.
        seat, issue, job = self._board_closed_seat(
            job_ago="90 minutes")
        result = self._pass()
        self.assertIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "finished")

    def test_board_closed_with_another_open_engagement_no_close(self):
        # The scan's guard, kept whole: a second, older
        # engagement standing open on an unclosed item
        # holds the close — the seat has other work
        # standing, and only the judged engagement is
        # exempt from the scan.
        seat, issue, job = self._board_closed_seat()
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, started_at) VALUES (%s, %s, 'GameRight',"
            " clock_timestamp() - interval '4 hours')",
            (seat, self.issue),
        )
        self.db.commit()
        result = self._pass()
        self.assertNotIn(
            "unclosed-end",
            [c.kind for c in result.corrections])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (seat,),
            ).fetchone()[0],
            "open")

    # -- GR #1948: the retirement ----------------------

    def test_generated_class_condition_stands_retired(self):
        viewdef = self.db.execute(
            "SELECT pg_get_viewdef('standing_conditions')"
        ).fetchone()[0]
        self.assertNotIn("generated-red", viewdef)
        self.assertNotIn("pull_requests checks", viewdef)

    # -- the widened wake checks ------------------------
