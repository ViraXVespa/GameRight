from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest


class DomainReadPostgres_part7:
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
        # Step 6e (GR #2993): no prepared panel stands
        # — the presentation names stand nowhere among
        # the materialized views, and the derivations
        # they prepared stand as plain views, read live.
        for name in ("presentation_figures",
                     "presentation_work_records",
                     "presentation_state"):
            self.assertNotIn(name, matviews)
        views = {
            row[0]
            for row in self.db.execute(
                "SELECT viewname FROM pg_views"
                " WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertIn("standing_figures", views)
        self.assertIn("standing_work_records", views)


if __name__ == "__main__":
    unittest.main()
