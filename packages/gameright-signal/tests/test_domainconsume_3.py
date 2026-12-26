from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainconsumekit import REPO, _issue, _payload


class DomainConsumePostgres_part2:
    def test_issue_close_routes_the_prerequisite(self):
        router = self._consumer(domainconsume.BoardRouter)
        self._claim(1700, "/claim", "gr-seat-a")
        self._wake(router)  # the claim's own routing
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(1768, state="closed")))
        result = self._wake(router)
        rows = [r for r in self._deliveries() if r[1] == "board.prerequisite"]
        self.assertEqual(len(rows), 1)
        desk, kind, summary, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(refs["agent"], "gr-seat-a")
        self.assertEqual(refs["prerequisite"], "GameRight#1768")
        self.assertIn("its wait on GameRight#1768 ended", summary)

    def test_pr_standings_route(self):
        router = self._consumer(domainconsume.BoardRouter)
        pr = {"number": 1785, "title": "consumption's PR",
              "state": "open", "merged": False, "merged_at": None,
              "merge_commit_sha": None, "head": {"sha": "abc1234"},
              "draft": False,
              "html_url": f"https://github.com/{REPO}/pull/1785",
              "created_at": "2026-12-22T08:00:00Z",
              "updated_at": "2026-12-22T08:05:00Z"}
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=pr))
        self._wake(router)
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["join"], "owning-desk")
        # The PR's worker stands; the merge reaches its
        # desk, naming the agent.
        self.db.execute(
            "UPDATE pull_requests SET worker_id = %s WHERE number = 1785",
            (self.seat,))
        self.db.commit()
        merged = dict(pr, state="closed", merged=True,
                      merged_at="2026-12-22T10:00:00Z",
                      merge_commit_sha="def5678")
        self.writer.github_webhook(
            "pull_request", _payload("closed", pull_request=merged))
        self._wake(router)
        rows = self._deliveries()
        self.assertEqual(len(rows), 2)
        desk, kind, summary, refs = rows[1]
        self.assertEqual((desk, kind), ("GameRight", "board.pr"))
        self.assertEqual(refs["agent"], "gr-seat-a")
        self.assertEqual(refs["join"], "claims-derivation")

    def test_an_empty_recipient_refuses_by_name(self):
        router = self._consumer(domainconsume.BoardRouter)
        # No relation names the repo and none stands
        # unbound: the release's owning desk derives
        # empty, and the pass refuses by name.
        self.db.execute("DELETE FROM assignments")
        self.db.commit()
        self._claim(1768, "/claim", "gr-seat-a")
        result = self._wake(router)
        # The take still routes (the holder's desk reads
        # off the workers composition, not the relations).
        self.assertEqual(len(self._deliveries()), 1)
        self._claim(1768, "/release", "gr-seat-a")
        result = self._wake(router)
        self.assertEqual(len(result.refusals), 1)
        self.assertIn("empty desk", result.refusals[0])
        self.assertEqual(len(self._deliveries()), 1)

    def test_silence_wakes_nothing(self):
        router = self._consumer(domainconsume.BoardRouter)
        reconciler = self._consumer(domainconsume.DomainReconciler)
        wiring = self._consumer(domainconsume.WiringConsumer)
        # A state change no write side announced: the
        # domain channel carries nothing for it, and no
        # consumer polls the state it left standing.
        self.db.execute(
            "UPDATE issues SET title = 'changed in silence'"
            " WHERE id = %s", (self.issue,))
        self.db.commit()
        for consumer in (router, reconciler, wiring):
            consumer.poll(timeout=0.3)
            self.assertIsNone(consumer.run_pending())
        self.assertEqual(self._deliveries(), [])

    def test_a_dead_letter_is_named_not_skipped(self):
        router = self._consumer(domainconsume.BoardRouter)
        self.db.execute("SELECT pg_notify('gameright_domain', 'not-json')")
        self.db.commit()
        result = self._wake(router)
        self.assertEqual(len(result.dead_letters), 1)
        self.assertEqual(result.dead_letters[0].raw, "not-json")
        self.assertEqual(result.routed, [])

    def test_the_reconciler_corrects_the_four_divergences(self):
        reconciler = self._consumer(domainconsume.DomainReconciler)
        db = self.db
        # A claim held by a worker who stands finished,
        # its Job standing open under it.
        db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (self.seat, self.issue))
        job = db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk)"
            " VALUES (%s, %s, 'GameRight') RETURNING id",
            (self.seat, self.issue)).fetchone()[0]
        # A worktree entry standing taken by a finished
        # Job, and a resource entry standing started
        # under the finished worker.
        done_job = db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " finished_at, outcome) VALUES (%s, %s, 'GameRight',"
            " clock_timestamp(), 'finished') RETURNING id",
            (self.desk, self.dependent)).fetchone()[0]
        db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id,"
            " state, job_id, taken_at) VALUES ('pool-1', '/tmp/p1',"
            " %s, 'taken', %s, clock_timestamp())",
            (self.repo, done_job))
        db.execute(
            "INSERT INTO resource_queue (queue, kind, state, worker_id,"
            " issue_id, started_at) VALUES ('gpu', 'render', 'started',"
            " %s, %s, clock_timestamp())",
            (self.seat, self.issue))
        db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (self.seat,))
        db.commit()

        result = self._wake_reconciler(reconciler)
        kinds = {c.kind for c in result.corrections}
        self.assertEqual(kinds, {"stale-claim", "orphaned-job",
                                 "stranded-worktree", "stranded-resource"})
        # The corrections persist beside the noticing in
        # the same act (GR #1822): one row per correction,
        # each with its ground — a correction that stands
        # unrecorded cannot happen.
        persisted = self.db.execute(
            "SELECT kind, table_name, ground FROM reconciler_corrections"
        ).fetchall()
        self.assertEqual(len(persisted), 4)
        self.assertEqual({p[0] for p in persisted}, kinds)
        for _kind, _table, ground in persisted:
            self.assertTrue(ground)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (self.issue,)), (None,))
        self.assertEqual(
            self._one("SELECT outcome FROM work_records WHERE id = %s",
                      (job,)), ("reconciled",))
        self.assertEqual(
            self._one("SELECT state FROM worktree_queue WHERE name = 'pool-1'"),
            ("spent",))
        row = self._one(
            "SELECT state, error FROM resource_queue WHERE state = 'failed'")
        self.assertIn("finished", row[1])
        # A second pass over the corrected state finds
        # nothing and writes nothing — the persisted
        # corrections stand at four, no more.
        result = self._wake_reconciler(reconciler)
        self.assertEqual(result.corrections, [])
        self.assertEqual(
            self._one("SELECT count(*) FROM reconciler_corrections"),
            (4,))
