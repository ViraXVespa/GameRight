"""Consumption (GR #1768): the standing consumers
re-homed onto the settled SQL design's native shape —
wake-and-reread.

The specimens: each consumer LISTENs on the design's
channels, and a notice wakes it — it re-reads current
state through the read layer's views and acts, and
silence wakes nothing (a state changed with no notice
fired moves no consumer, proved by the consumers
standing idle over it); the router's holder join and
its default read off the domain tables, its deliveries
stand as outbox rows, a re-route of one movement
dedupes against the standing row, and an empty
recipient refuses by name with no row written; the
reconciler's four named divergences stand corrected in
one pass and the pass is idempotent, its corrections
persisting beside the noticing as they occur (GR
#1822); a wiring
condition fires once per standing, its failure stands
as a trigger_fires row, and a pass that matched
nothing records nothing. No consumer holds a GitHub
reader or a journal — the shape tests pin the imports.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainschema,
    domainwrite,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"


def _issue(number=1768, title="consumption", state="open"):
    return {
        "number": number, "title": title, "state": state,
        "milestone": {"title": "Signaling"},
        "labels": [],
        "html_url": f"https://github.com/{REPO}/issues/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:00:00Z",
        "closed_at": "2026-12-22T09:00:00Z" if state == "closed" else None,
    }


def _payload(action, **kw):
    return {"action": action, "repository": {"full_name": REPO}, **kw}


class DomainConsumeShapeTests(unittest.TestCase):
    """The layer's form, no server: the channels are
    the design's two, the imports carry no GitHub
    reader and no journal, and no consumer's form
    carries the journal layer's cursor or its poll."""

    def test_channels_are_the_designs_two(self):
        self.assertEqual(
            domainconsume.BoardRouter.CHANNELS,
            (domainconsume.DOMAIN, domainconsume.CLAIMS),
        )
        self.assertEqual(domainconsume.DOMAIN, "gameright_domain")
        self.assertEqual(domainconsume.CLAIMS, "gameright_claims")
        for cls in (domainconsume.DomainReconciler,
                    domainconsume.WiringConsumer):
            self.assertEqual(cls.CHANNELS, (domainconsume.DOMAIN,))

    def test_imports_carry_no_reader_and_no_journal(self):
        source = Path(domainconsume.__file__).read_text(encoding="utf-8")
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "router", "reconciler", "typedstore"):
            self.assertNotIn(absent, whole)

    def test_no_cursor_no_delta_vocabulary(self):
        source = Path(domainconsume.__file__).read_text(encoding="utf-8")
        for absent in ("from_seq", "def follow(", "subscribe("):
            self.assertNotIn(absent, source)


class DomainConsumePostgresTests(unittest.TestCase):
    """Consumption over a real Postgres server: the
    consumers wake on the write side's notices and act
    on the standing state, proved on a scratch database
    the run creates. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server; elsewhere it skips with the reason named,
    in the standing form."""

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

        cls._scratch = f"gr_consume_test_{uuid.uuid4().hex[:12]}"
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
        self.writer = domainwrite.DomainWriter(self.db)
        self._fixtures()
        self._consumers = []

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()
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
            " VALUES ('gr-seat-a', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, 'signal.system', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title, milestone)"
            " VALUES (%s, 1768, 'Consumption', 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        self.dependent = db.execute(
            "INSERT INTO issues (repository_id, number, title, blocked_by)"
            " VALUES (%s, 1700, 'A dependent', %s) RETURNING id",
            (self.repo, self.issue),
        ).fetchone()[0]
        db.commit()

    # -- consumer plumbing --------------------------------

    def _consumer(self, cls):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = cls(listener_db, acting_db)
        consumer.listen()
        self._consumers.append(consumer)
        self.addCleanup(listener_db.close)
        self.addCleanup(acting_db.close)
        return consumer

    def _wake(self, consumer):
        """Poll until the wake stands, then run the
        cycle it gathered."""
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _deliveries(self):
        return self.db.execute(
            "SELECT desk, kind, summary, refs FROM deliveries ORDER BY id"
        ).fetchall()

    def _claim(self, number, body, author):
        return self.writer.github_webhook(
            "issue_comment",
            _payload("created", issue=_issue(number),
                     comment={"id": 4242, "body": body,
                              "user": {"login": author},
                              "created_at": "2026-12-22T08:30:00Z",
                              "html_url": f"https://github.com/{REPO}/issues/{number}#issuecomment-4242"}))

    # -- the router ----------------------------------------

    def test_claim_take_routes_to_the_holders_desk(self):
        router = self._consumer(domainconsume.BoardRouter)
        self._claim(1768, "/claim", "gr-seat-a")
        result = self._wake(router)
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, refs = rows[0]
        self.assertEqual((desk, kind), ("GameRight", "board.claim"))
        self.assertEqual(refs["agent"], "gr-seat-a")
        self.assertEqual(refs["join"], "claims-derivation")
        self.assertEqual(result.routed, [1])
        # The release routes to the owning desk, read as
        # defaulted in its own refs.
        self._claim(1768, "/release", "gr-seat-a")
        self._wake(router)
        rows = self._deliveries()
        self.assertEqual(len(rows), 2)
        desk, kind, summary, refs = rows[1]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(refs["routed"], "no-holder")
        self.assertEqual(refs["join"], "no-holder-fallback")

    def test_a_rerouted_movement_dedupes(self):
        router = self._consumer(domainconsume.BoardRouter)
        self._claim(1768, "/claim", "gr-seat-a")
        self._wake(router)
        self.assertEqual(len(self._deliveries()), 1)
        # The same movement's notice delivered again (a
        # redelivery at the channel): the standing row
        # is the same delivery fact, no second row.
        source = self._deliveries()[0][3]["source_key"]
        at = float(source.rsplit(":", 1)[-1])
        payload = domainwrite.claim_payload(
            REPO, 1768, "gr-seat-a", "taken", at)
        self.db.execute("SELECT pg_notify('gameright_claims', %s)",
                        (payload,))
        self.db.commit()
        result = self._wake(router)
        self.assertEqual(result.deduped, 1)
        self.assertEqual(len(self._deliveries()), 1)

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

    # -- silence -------------------------------------------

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

    # -- the reconciler -------------------------------------

    def _wake_reconciler(self, reconciler):
        self.writer.worker_event({
            "type": "worker.started", "worker": "gr-waker",
            "occurred_at": 1766000000.0, "repo": "", "refs": {}})
        return self._wake(reconciler)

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

    # -- the wiring consumer ---------------------------------

    def _wiring_trigger(self, desk="GameRight"):
        self.db.execute(
            "INSERT INTO triggers (name, config) VALUES ('issue-closed', %s)",
            ('{"watch": {"panel": "issues", "repo": "' + REPO + '",'
             ' "number": 1768, "field": "state", "equals": "closed"},'
             ' "deliver": {"desk": "' + desk + '",'
             ' "kind": "wiring.fired",'
             ' "summary": "GameRight#1768 closed"}}',))
        self.db.commit()

    def _wake_wiring(self, wiring):
        self.writer.worker_event({
            "type": "worker.started", "worker": "gr-waker",
            "occurred_at": 1766000000.0, "repo": "", "refs": {}})
        return self._wake(wiring)

    def test_a_wiring_condition_fires_once_per_standing(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._wiring_trigger()
        # The condition unmet: a wake evaluates it and
        # records nothing.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(
            self._one("SELECT last_success_at FROM triggers"
                      " WHERE name = 'issue-closed'"), (None,))
        # The condition lands: the firing stands as an
        # outbox row and the trigger's success stamp.
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(1768, state="closed")))
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, ["issue-closed"])
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["trigger"], "issue-closed")
        self.assertIsNotNone(
            self._one("SELECT last_success_at FROM triggers"
                      " WHERE name = 'issue-closed'")[0])
        # The same standing under another wake fires
        # nothing again.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(len(self._deliveries()), 1)

    def test_a_failed_firing_stands_as_a_row(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._wiring_trigger(desk="")
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(1768, state="closed")))
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(len(result.failures), 1)
        self.assertEqual(result.failures[0][0], "issue-closed")
        row = self._one("SELECT error FROM trigger_fires")
        self.assertIn("empty desk", row[0])
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(
            self._one("SELECT last_success_at FROM triggers"
                      " WHERE name = 'issue-closed'"), (None,))


if __name__ == "__main__":
    unittest.main()
