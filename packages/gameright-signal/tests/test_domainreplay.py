"""GR #3216's specimens: the replay reads over a
planted world on the course's own scratch database.

The world stands in acts, each its own commit, so
the twins close versions in act order; the specimen
moments are the twins' own bounds, read back from
the twins themselves — the frames are compared
against the twin versions effective at those
moments, read at both faces. The headline specimen
is statement 118's amendment: a direction text
inside a recorded livestream period replays at the
period's moments, one outside every period is
excluded at every moment, and the frame states the
supply's standing. Per-branch timings stand on both
answers, asserted present for every branch."""
from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ReplayPostgresTests(unittest.TestCase):

    _scratch = "gr_3216_test_replay"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.addCleanup(self.db.close)
        self._plant()

    # --------------------------------------------------
    # The planted world. Act order is version order:
    # the desk and its worker stand; the worker's
    # item turns; the issue is claimed; the worker
    # finishes. The bounds are read back from the
    # twins and every later plant keys on them or on
    # fixed moments of its own.
    def _plant(self):
        db = self.db
        db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight')")
        self.repo = db.execute(
            "SELECT id FROM repositories").fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind, standing)"
            " VALUES ('GameRight', 'desk', 'open')"
            " RETURNING id").fetchone()[0]
        self.worker = db.execute(
            "INSERT INTO workers"
            " (name, kind, standing, parent_id, current_item)"
            " VALUES ('gr-3216-alpha', 'seat', 'open', %s,"
            " 'first item') RETURNING id",
            (self.desk,)).fetchone()[0]
        db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key) VALUES ('GameRight', 'muse',"
            " 'stated', 'specimen', 'specimen:parents')")
        db.execute(
            "INSERT INTO desk_opt_ins"
            " (desk_name, standing, source, source_key)"
            " VALUES ('GameRight', 'opted-in', 'specimen',"
            " 'specimen:optin')")
        db.execute(
            "INSERT INTO surface_enrolments"
            " (surface, standing, at, source, source_key)"
            " VALUES ('muse', 'enrolled', clock_timestamp(),"
            " 'registry', 'specimen:enrolled')")
        self.issue = db.execute(
            "INSERT INTO issues"
            " (repository_id, number, title, state)"
            " VALUES (%s, 3216, 'Replay specimen', 'open')"
            " RETURNING id",
            (self.repo,)).fetchone()[0]
        db.commit()
        # Act 2: the item turns.
        db.execute(
            "UPDATE workers SET current_item = 'second item'"
            " WHERE id = %s", (self.worker,))
        db.commit()
        # Act 3: the claim.
        db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (self.worker, self.issue))
        db.commit()
        # Act 4: the worker finishes.
        db.execute(
            "UPDATE workers SET standing = 'finished'"
            " WHERE id = %s", (self.worker,))
        db.commit()
        # The twins' own bounds, read back. The
        # specimen moments key on each act's last
        # stamp: the first frame at the issue's first
        # bound (act 1's last act — by then the
        # enrolment records stand), the second at the
        # issue's second bound (the claim, act 3 —
        # by then the item's turn stands), the third
        # at the worker's third bound (the finish).
        self.versions = db.execute(
            "SELECT current_item, standing,"
            " lower(sys_period) AS lo FROM ("
            " SELECT current_item, standing, sys_period"
            " FROM workers WHERE id = %s"
            " UNION ALL"
            " SELECT current_item, standing, sys_period"
            " FROM workers_history WHERE id = %s"
            ") v ORDER BY lo",
            (self.worker, self.worker)).fetchall()
        assert len(self.versions) == 3, self.versions
        self.w2 = self.versions[1][2]
        self.m3 = self.versions[2][2]
        issue_versions = db.execute(
            "SELECT lower(sys_period) AS lo FROM ("
            " SELECT sys_period FROM issues WHERE id = %s"
            " UNION ALL"
            " SELECT sys_period FROM issues_history"
            " WHERE id = %s"
            ") v ORDER BY lo",
            (self.issue, self.issue)).fetchall()
        assert len(issue_versions) == 2, issue_versions
        self.m1 = issue_versions[0][0]
        self.m2 = issue_versions[1][0]
        self.desk_lo = db.execute(
            "SELECT min(lo) FROM ("
            " SELECT lower(sys_period) AS lo FROM workers"
            " WHERE id = %s"
            " UNION ALL"
            " SELECT lower(sys_period) FROM workers_history"
            " WHERE id = %s"
            ") v",
            (self.desk, self.desk)).fetchone()[0]
        # The flag stop: open from the item's turn,
        # cleared by a later act of the specimen
        # that judges it (test_the_stop_stands_*).
        db.execute(
            "INSERT INTO flag_stops"
            " (worker_id, species, act, tree, stopped_at)"
            " VALUES (%s, 'specimen', 'the specimen stop',"
            " 'gr-3216', %s)",
            (self.worker, self.w2))
        # An open Job and the flow record around the
        # item's turn. The Job's finish and the
        # delivery's delivery stand as later real
        # acts where a specimen judges them — a
        # future stamp planted on a row is a fiction
        # the standing derivations read whole, and
        # the parity specimen below stands on the
        # plant carrying none.
        db.execute(
            "INSERT INTO work_records"
            " (worker_id, issue_id, desk, door, started_at)"
            " VALUES (%s, %s, 'GameRight', 'signal', %s)",
            (self.worker, self.issue,
             self.w2 - timedelta(minutes=5)))
        db.execute(
            "INSERT INTO deliveries"
            " (desk, sender, kind, summary, created_at)"
            " VALUES ('GameRight',"
            " 'muse', 'note', 'a delivery', %s)",
            (self.w2,))
        db.execute(
            "INSERT INTO wake_entries"
            " (kind, subject, worker_id, entered_at)"
            " VALUES ('worker-stopped', 'the specimen stop',"
            " %s, %s)",
            (self.worker, self.w2))
        db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, desk, occurred_at,"
            " source_key) VALUES ('gr-3216-alpha',"
            " 'activity', 'working the specimen',"
            " 'GameRight', %s, 'specimen:obs')",
            (self.w2,))
        db.commit()
        # The livestream record and the direction
        # texts, on fixed moments: one period, one
        # text inside it, two outside.
        self.p_start = datetime(2026, 12, 30, 10, 0,
                                tzinfo=timezone.utc)
        self.p_end = datetime(2026, 12, 30, 11, 0,
                              tzinfo=timezone.utc)
        db.execute(
            "INSERT INTO livestream_periods"
            " (started_at, ended_at, route) VALUES (%s, %s,"
            " 'specimen route')",
            (self.p_start, self.p_end))
        for ref, at in (
            ("specimen:before", self.p_start - timedelta(minutes=30)),
            ("specimen:inside", self.p_start + timedelta(minutes=30)),
            ("specimen:after", self.p_end + timedelta(minutes=30)),
        ):
            db.execute(
                "INSERT INTO sanitized_texts"
                " (source_ref, body, flags, created_at)"
                " VALUES (%s, 'a direction', '{}', %s)",
                (ref, at))
        db.commit()

    # --------------------------------------------------
    def test_frames_equal_the_twins_versions(self):
        # The acceptance's hand-comparison: at each
        # version's own bound, the frame's worker row
        # carries that version's standing and item —
        # the twin's record at that moment, read at
        # both faces.
        from gameright.signal import domainread

        frame1 = domainread.read_replay_state(self.db, self.m1)
        rows = {w["name"]: w for w in frame1["state"]["workers"]}
        self.assertEqual(
            rows["gr-3216-alpha"]["current_item"], "first item")
        self.assertEqual(rows["gr-3216-alpha"]["standing"], "open")
        self.assertEqual(
            rows["gr-3216-alpha"]["desk_name"], "GameRight")
        issues1 = frame1["state"]["issues"]
        self.assertEqual(len(issues1), 1)
        self.assertFalse(issues1[0]["is_claimed"])

        frame2 = domainread.read_replay_state(self.db, self.m2)
        rows = {w["name"]: w for w in frame2["state"]["workers"]}
        self.assertEqual(
            rows["gr-3216-alpha"]["current_item"], "second item")
        issues2 = frame2["state"]["issues"]
        self.assertTrue(issues2[0]["is_claimed"])
        self.assertEqual(
            issues2[0]["claimed_by_name"], "gr-3216-alpha")
        self.assertEqual(
            issues2[0]["claimed_by_desk_name"], "GameRight")

        frame3 = domainread.read_replay_state(self.db, self.m3)
        names = {w["name"] for w in frame3["state"]["workers"]}
        self.assertNotIn("gr-3216-alpha", names)
        self.assertIn("GameRight", names)

    def test_a_quiet_stretch_replays_the_state_that_stood(self):
        # A moment inside the quiet stretch between
        # the first act and the item's turn replays
        # exactly the first frame's workers: nothing
        # moved, and the playback shows the night
        # that happened, not a blank.
        from gameright.signal import domainread

        quiet = self.m1 + (self.w2 - self.m1) / 2
        frame = domainread.read_replay_state(self.db, quiet)
        first = domainread.read_replay_state(self.db, self.m1)
        self.assertEqual(
            frame["state"]["workers"], first["state"]["workers"])

    def test_the_stop_stands_open_then_cleared(self):
        from gameright.signal import domainread

        frame = domainread.read_replay_state(self.db, self.m2)
        stops = frame["state"]["flag_stops"]
        self.assertEqual(len(stops), 1)
        self.assertTrue(stops[0]["open"])
        self.assertEqual(stops[0]["worker_name"], "gr-3216-alpha")
        self.assertEqual(frame["state"]["extents"]["stopped"], 1)
        flow_kinds = {(f["stream"], f["kind"])
                      for f in frame["state"]["flow"]}
        self.assertIn(("wake", "worker-stopped"), flow_kinds)
        self.assertIn(("delivery", "note"), flow_kinds)

        # The Job's finish, as its own act in real
        # time: the frame at the finish's moment
        # carries the completed set; the earlier
        # frame does not.
        self.db.execute(
            "UPDATE work_records SET finished_at = clock_timestamp(),"
            " outcome = 'landed' WHERE worker_id = %s",
            (self.worker,))
        self.db.commit()
        finished_at = self.db.execute(
            "SELECT finished_at FROM work_records"
            " WHERE worker_id = %s",
            (self.worker,)).fetchone()[0]
        done_frame = domainread.read_replay_state(
            self.db, finished_at)
        done = done_frame["state"]["work_records"]
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0]["outcome"], "landed")
        early = domainread.read_replay_state(self.db, self.m2)
        self.assertEqual(early["state"]["work_records"], [])

        # The clear, as its own act in real time: the
        # frame at the clear's moment loses the stop,
        # and the earlier frame keeps it — the as-of
        # read judges the clear at its own moment.
        self.db.execute(
            "UPDATE flag_stops SET cleared_at = clock_timestamp()"
            " WHERE worker_id = %s", (self.worker,))
        self.db.commit()
        cleared_at = self.db.execute(
            "SELECT cleared_at FROM flag_stops"
            " WHERE worker_id = %s",
            (self.worker,)).fetchone()[0]
        later = domainread.read_replay_state(self.db, cleared_at)
        self.assertEqual(later["state"]["flag_stops"], [])
        self.assertEqual(later["state"]["extents"]["stopped"], 0)
        still = domainread.read_replay_state(self.db, self.m2)
        self.assertEqual(len(still["state"]["flag_stops"]), 1)

    def test_direction_inside_a_period_replays_outside_never(self):
        # Statement 118's specimen, the headline: the
        # text inside the recorded period replays at
        # the period's moments; the texts outside it
        # are excluded at every moment — before the
        # period, inside it, and after it.
        from gameright.signal import domainingress

        inside = self.p_start + timedelta(minutes=45)
        rows = domainingress.replay_texts(self.db, at=inside)
        self.assertEqual(
            [r["source_ref"] for r in rows], ["specimen:inside"])
        after = domainingress.replay_texts(
            self.db, at=self.p_end + timedelta(hours=2))
        self.assertEqual(
            [r["source_ref"] for r in after], ["specimen:inside"])
        before = domainingress.replay_texts(
            self.db, at=self.p_start - timedelta(minutes=15))
        self.assertEqual(before, [])

        from gameright.signal import domainread

        frame = domainread.read_replay_state(self.db, inside)
        self.assertIsNotNone(frame["replay"]["period"])
        self.assertTrue(frame["replay"]["direction"]["in_period"])
        frame_after = domainread.read_replay_state(
            self.db, self.p_end + timedelta(hours=2))
        self.assertIsNone(frame_after["replay"]["period"])
        self.assertFalse(
            frame_after["replay"]["direction"]["in_period"])

    def test_the_index_carries_the_track_and_the_frame(self):
        from gameright.signal import domainread

        start = datetime(2026, 12, 30, tzinfo=timezone.utc)
        end = datetime.now(timezone.utc) + timedelta(hours=1)
        index = domainread.read_replay_index(self.db, start, end)
        moments = index["moments"]
        self.assertIn(self.m1.isoformat(), moments)
        self.assertIn(self.m2.isoformat(), moments)
        self.assertIn(self.p_start.isoformat(), moments)
        self.assertIn(self.p_end.isoformat(), moments)
        self.assertEqual(moments, sorted(moments))
        frame = index["frame"]
        self.assertEqual(frame["record_from"], self.desk_lo.isoformat())
        # The window reaches back to the fixed
        # December moments — before the twins'
        # record begins — and the frame states it.
        self.assertTrue(frame["window_before_record"])
        within = domainread.read_replay_index(
            self.db, self.m2, end)
        self.assertFalse(within["frame"]["window_before_record"])
        self.assertEqual(frame["direction"]["periods_in_window"], 1)
        self.assertEqual(
            frame["direction"]["streamed_texts_in_window"], 1)
        self.assertEqual(len(frame["periods"]), 1)
        self.assertFalse(frame["track_bounded"])
        for branch in ("twins", "flow", "records", "reach",
                       "periods", "direction"):
            self.assertIn(branch, index["timings"])

        quiet = domainread.read_replay_index(
            self.db,
            datetime(2020, 1, 1, tzinfo=timezone.utc),
            datetime(2020, 1, 2, tzinfo=timezone.utc))
        self.assertEqual(quiet["moments"], [])
        self.assertTrue(quiet["frame"]["window_before_record"])
        self.assertEqual(
            quiet["frame"]["record_from"], self.desk_lo.isoformat())

    def test_the_absent_members_ride_empty_and_named(self):
        from gameright.signal import domainread

        frame = domainread.read_replay_state(self.db, self.m2)
        for member in ("triggers", "conditions",
                       "condition_kinds", "surface_activity"):
            self.assertEqual(frame["state"][member], [])
        absent = {entry["member"]
                  for entry in frame["replay"]["absent"]}
        self.assertEqual(
            absent, {"triggers", "conditions",
                     "condition_kinds", "surface_activity"})
        for entry in frame["replay"]["absent"]:
            self.assertTrue(entry["why"])
        self.assertEqual(
            frame["presentation"]["generation"],
            self.m2.isoformat())
        for branch in ("workers", "issues", "pull_requests",
                       "flag_stops", "queue", "work_records",
                       "flow", "notices", "enrolments",
                       "presence", "figures", "corrections"):
            self.assertIn(branch, frame["replay"]["timings"])

    def test_replay_at_the_standing_moment_equals_the_live_read(self):
        # The retro read asked at the standing moment
        # answers the live read's members: the as-of
        # composition and the standing bindings are
        # one derivation read at two moments.
        from gameright.signal import domainread

        now = datetime.now(timezone.utc)
        frame = domainread.read_replay_state(self.db, now)
        live = domainread.read_page_state(self.db)["state"]
        for member in ("workers", "issues", "pull_requests",
                       "flag_stops", "queue", "work_records",
                       "flow", "enrolments", "presence",
                       "notices", "corrections",
                       "correction_kinds", "figures"):
            self.assertEqual(
                frame["state"][member], live[member],
                f"member {member} differs at the standing moment")


if __name__ == "__main__":
    unittest.main()
