from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part18:
    def _seed_flow(self):
        # One delivery through its whole lifecycle,
        # one still standing written, one movement
        # pair, one wake entry entered and disposed —
        # the record's own traffic, in its own tables.
        self.db.execute(
            "INSERT INTO deliveries (desk, sender, addressee,"
            " kind, summary, ask, created_at, delivered_at)"
            " VALUES ('GameRight', 'muse', 'grok-bot',"
            " 'desk.notice', 'Flow specimen crossing',"
            " 'Take up the specimen.',"
            " '2026-12-29T10:00:00Z', '2026-12-29T10:01:00Z')")
        self.db.execute(
            "INSERT INTO deliveries (desk, sender, addressee,"
            " kind, summary, created_at)"
            " VALUES ('GameRight', 'grok-cli', 'muse',"
            " 'desk.notice', 'Flow specimen standing',"
            " '2026-12-29T10:02:00Z')")
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, label, desk, issue_ref, occurred_at,"
            " source_key) VALUES"
            " ('gr-flow-seat', 'started', 'began the course',"
            " 'Flow seat', 'GameRight', 'GameRight#2798',"
            " '2026-12-29T10:03:00Z', 'flow-1'),"
            " ('gr-flow-seat', 'activity', 'reading the record',"
            " '', 'GameRight', 'GameRight#2798',"
            " '2026-12-29T10:04:00Z', 'flow-2')")
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject, issue_id,"
            " entered_at, disposition, disposition_reason,"
            " disposed_at) VALUES ('blocker-card',"
            " 'GameRight#2798', %s, '2026-12-29T10:05:00Z',"
            " 'acted', 'the desk seated it',"
            " '2026-12-29T10:06:00Z')",
            (self.issue,))
        self.db.commit()

    def test_the_flow_reads_the_records_stages_in_its_shape(self):
        # The flow binding (GR #2798): the page's state
        # carries the record's traffic as stages — a
        # delivery at its writing and its landing, a
        # movement as recorded, a wake at its entering
        # and its disposition — newest first, in the
        # view's own shape, its levels standing in its
        # columns (GR #2803): the gist the item's
        # standing line, the detail its fuller text.
        self._seed_flow()
        page = domainread.read_page_state(self.db)
        flow = page["state"]["flow"]
        for row in flow:
            self.assertEqual(set(row), {
                "stream", "kind", "stage", "at", "desk",
                "actor", "subject", "gist", "detail", "id",
            })
        stages = [(r["stream"], r["stage"]) for r in flow]
        self.assertEqual(stages, [
            ("wake", "acted"),
            ("wake", "entered"),
            ("movement", "activity"),
            ("movement", "started"),
            ("delivery", "written"),
            ("delivery", "delivered"),
            ("delivery", "written"),
        ])
        written = flow[-1]
        self.assertEqual(written["gist"],
                         "Flow specimen crossing")
        self.assertEqual(written["detail"],
                         "Take up the specimen.")
        self.assertEqual(written["actor"], "muse")
        self.assertEqual(written["subject"], "grok-bot")
        movement = flow[3]
        self.assertEqual(movement["gist"], "Flow seat")
        self.assertEqual(movement["detail"],
                         "began the course")
        self.assertEqual(movement["subject"],
                         "GameRight#2798")
        wake = flow[0]
        self.assertEqual(wake["detail"],
                         "the desk seated it")

    def test_the_flow_window_is_bounded_by_its_definition(self):
        # The bound is the definition's (GR #2776's
        # form): each branch contributes its newest
        # twenty-five stages and the window carries
        # the newest sixty overall, however deep the
        # record's history stands.
        self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary,"
            " created_at) SELECT 'GameRight', 'desk.notice',"
            " 'standing traffic ' || n,"
            " '2026-12-29T09:00:00Z'::timestamptz"
            " + (n || ' minutes')::interval"
            " FROM generate_series(1, 40) AS n")
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key)"
            " SELECT 'gr-flow-seat', 'activity',"
            " 'moving ' || n,"
            " '2026-12-29T09:00:00Z'::timestamptz"
            " + (n || ' minutes')::interval, 'bound-' || n"
            " FROM generate_series(1, 40) AS n")
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject,"
            " entered_at, disposition, disposition_reason,"
            " disposed_at) SELECT 'standing-condition',"
            " 'a standing wake ' || n,"
            " '2026-12-29T09:00:00Z'::timestamptz"
            " + (n || ' minutes')::interval, 'acted',"
            " 'answered',"
            " '2026-12-29T09:00:00Z'::timestamptz"
            " + (n || ' minutes')::interval"
            " FROM generate_series(1, 40) AS n")
        self.db.commit()
        page = domainread.read_page_state(self.db)
        flow = page["state"]["flow"]
        self.assertEqual(len(flow), 60)
        # No branch contributes past its own bound,
        # and the window carries the newest stages:
        # every row stands inside the seeded span's
        # last forty minutes' newest reaches.
        from collections import Counter
        branches = Counter(
            (r["stream"], r["stage"]) for r in flow)
        for branch, count in branches.items():
            self.assertLessEqual(count, 25, branch)
        moments = [r["at"] for r in flow]
        self.assertEqual(moments, sorted(moments,
                                         reverse=True))

    def test_the_flow_honours_the_private_sphere(self):
        # The movement branch carries GR #2793's rule
        # in its own terms: a worker whose mark stands
        # at or before its earliest observation
        # contributes no movement to the flow, while
        # an unmarked worker's movements stand.
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key) VALUES"
            " ('gr-marked-seat', 'started', 'a private start',"
            " '2026-12-29T10:00:00Z', 'mark-1'),"
            " ('gr-open-seat', 'started', 'an open start',"
            " '2026-12-29T10:01:00Z', 'mark-2')")
        self.db.execute(
            "INSERT INTO private_marks (name, marked_at, desk)"
            " VALUES ('gr-marked-seat',"
            " '2026-12-29T09:59:00Z', 'GameRight')")
        self.db.commit()
        page = domainread.read_page_state(self.db)
        actors = {r["actor"] for r in page["state"]["flow"]
                  if r["stream"] == "movement"}
        self.assertNotIn("gr-marked-seat", actors)
        self.assertIn("gr-open-seat", actors)
