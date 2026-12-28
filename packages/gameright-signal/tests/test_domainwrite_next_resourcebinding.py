from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403


class DomainWritePostgres_part8:
    # -- the resource rows binding (GR #2470) --

    def test_resource_transitions_bind_by_the_submit_stamp(self):
        # GR #2470: two jobs of one kind from one submitter
        # stand queued together; each following act binds
        # the row its own submit's stamp queued, never the
        # latest standing row under the shared key.
        self._seed_issue()
        first = self._record(
            **{"class": "gpu"},
            submitted_at="2026-12-22T08:00:00-06:00")
        second = self._record(
            **{"class": "gpu"},
            submitted_at="2026-12-22T08:05:00-06:00")
        self.writer.resource_transition("gpu", first, "queued")
        self.writer.resource_transition("gpu", second, "queued")
        writes = self.writer.resource_transition(
            "gpu", dict(first, status="running",
                        started_at="2026-12-22T08:01:00-06:00"),
            "started")
        self.assertEqual(writes, ["resource.started"])
        rows = self._all(
            "SELECT state FROM resource_queue ORDER BY queued_at")
        self.assertEqual(rows, [("started",), ("queued",)])
        writes = self.writer.resource_transition(
            "gpu", dict(first, status="finished", exit_code=0,
                        finished_at="2026-12-22T08:09:00-06:00",
                        finished_at_epoch=1766400000.0),
            "finished")
        self.assertEqual(writes, ["resource.finished"])
        rows = self._all(
            "SELECT state FROM resource_queue ORDER BY queued_at")
        self.assertEqual(rows, [("finished",), ("queued",)])

    def test_resource_finish_without_a_start_writes_nothing(self):
        # GR #2470's refusal, in the writer: a finish whose
        # own row never started writes nothing and says so —
        # no finished row stands without its started_at,
        # and no other job's row is taken for the act.
        self._seed_issue()
        record = self._record(**{"class": "gpu"})
        self.writer.resource_transition("gpu", record, "queued")
        writes = self.writer.resource_transition(
            "gpu", dict(record, status="finished", exit_code=0,
                        finished_at="2026-12-22T08:09:00-06:00",
                        finished_at_epoch=1766400000.0),
            "finished")
        self.assertEqual(writes, ["resource.no_standing_row"])
        row = self._one("SELECT state, started_at FROM resource_queue")
        self.assertEqual(row, ("queued", None))

    def test_resource_redelivered_acts_answer_with_no_writes(self):
        self._seed_issue()
        record = self._record(**{"class": "gpu"})
        self.writer.resource_transition("gpu", record, "queued")
        started = dict(record, status="running",
                       started_at="2026-12-22T08:01:00-06:00")
        self.writer.resource_transition("gpu", started, "started")
        self.assertEqual(
            self.writer.resource_transition("gpu", started, "started"),
            [])
        finished = dict(record, status="finished", exit_code=0,
                        finished_at="2026-12-22T08:09:00-06:00",
                        finished_at_epoch=1766400000.0)
        self.writer.resource_transition("gpu", finished, "finished")
        self.assertEqual(
            self.writer.resource_transition("gpu", finished, "finished"),
            [])
        self.assertEqual(self._count("resource_queue"), 1)
        row = self._one("SELECT state FROM resource_queue")
        self.assertEqual(row, ("finished",))

    def test_resource_stampless_acts_bind_in_queue_order(self):
        # The crossing population's form (GR #2470): no
        # submit stamp stands, so the queue's own order
        # binds — the earliest standing row first.
        self._seed_issue()
        record = self._record(**{"class": "gpu"}, submitted_at="")
        self.writer.resource_transition("gpu", record, "queued")
        self.writer.resource_transition("gpu", record, "queued")
        started = dict(record, status="running",
                       started_at="2026-12-22T08:01:00-06:00")
        self.writer.resource_transition("gpu", started, "started")
        rows = self._all("SELECT state FROM resource_queue ORDER BY id")
        self.assertEqual(rows, [("started",), ("queued",)])
        finished = dict(record, status="finished", exit_code=0,
                        finished_at="2026-12-22T08:09:00-06:00",
                        finished_at_epoch=1766400000.0)
        self.writer.resource_transition("gpu", finished, "finished")
        rows = self._all("SELECT state FROM resource_queue ORDER BY id")
        self.assertEqual(rows, [("finished",), ("queued",)])

