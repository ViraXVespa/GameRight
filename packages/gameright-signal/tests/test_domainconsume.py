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
nothing records nothing. The refill loop's specimens
stand in their own class: a finish at capacity refills
the freed seat from the record alone; the reserve seat
moves only for priority work; an unprepared head
blocks the fill and fills nothing past itself; a
parked worker's finish triggers no refill and a
parked seat is never the candidate; the freed seat's
gate rides the refill; a re-woken finish dedupes
against its standing outcome; and a finish no
relation names writes no row. The refill's draw is
the grouping (the Author's settlement, GR #1826):
a finish refills the seat with the next prepared
grouping whole, its order triage's, its readiness
read off the grouping's own record; a grouping
standing unready names itself and fills nothing past
it; no grouping standing names itself too, and loose
cards are never the draw's. No consumer holds a
GitHub reader or a journal — the shape tests pin the
imports.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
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
                    domainconsume.WiringConsumer,
                    domainconsume.RefillConsumer):
            self.assertEqual(cls.CHANNELS, (domainconsume.DOMAIN,))

    def test_imports_carry_no_reader_and_no_journal(self):
        source = "".join(piece.read_text(encoding="utf-8") for piece in sorted(Path(domainconsume.__file__).parent.glob("*.py")))
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "router", "reconciler", "typedstore"):
            self.assertNotIn(absent, whole)

    def test_no_cursor_no_delta_vocabulary(self):
        source = "".join(piece.read_text(encoding="utf-8") for piece in sorted(Path(domainconsume.__file__).parent.glob("*.py")))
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


class DomainRefillPostgresTests(unittest.TestCase):
    """The seat-refill loop (GR #1826) over a real
    Postgres server: a worker's finish — written through
    the write side, so the notice is the layer's own —
    wakes the loop, and the freed seat's refill stands
    in the record: the seating the act opened and the
    outbox row naming it, or the row naming why the seat
    stands unfilled. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server, in the standing form.

    The workers table's relay flag (GR #1821) is stood
    in the fixture in the schema's ensure idiom — the
    column the relay's build carries onto the table,
    referenced here in its standing form; the ensure is
    a no-op once the schema carries it."""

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

        cls._scratch = f"gr_refill_test_{uuid.uuid4().hex[:12]}"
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
        self.db.execute(
            "ALTER TABLE workers ADD COLUMN IF NOT EXISTS"
            " direction_relay_id BIGINT")
        self.db.commit()
        self.writer = domainwrite.DomainWriter(self.db)
        self._consumers = []
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        self.db.commit()

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()
        self.db.close()

    # -- the world --

    def _entry(self, cap=None, repo=None, door=None):
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, %s, %s)",
            (self.desk, self.repo if repo is None else repo, door, cap),
        )
        self.db.commit()

    def _seat(self, name):
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (name, self.desk),
        ).fetchone()[0]
        self.db.commit()
        return seat

    def _issue(self, number, repo=None, labels=(), state="open"):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " VALUES (%s, %s, 'the work', %s) RETURNING id",
            (self.repo if repo is None else repo, number, state),
        ).fetchone()[0]
        for label in labels:
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label) VALUES (%s, %s)",
                (issue, label),
            )
        self.db.commit()
        return issue

    def _tree(self, name="wt-1", repo=None):
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id, preparation)"
            " VALUES (%s, %s, %s, 'clean tree at the base') RETURNING id",
            (name, f"/tmp/{name}", self.repo if repo is None else repo),
        ).fetchone()[0]
        self.db.commit()
        return tree

    def _grouping(self, umbrella_number, member_numbers, repo=None,
                  unready=False, member_labels=None):
        """A prepared grouping assignment as triage
        authors it on the board: an umbrella issue and
        its members standing under it by parentage, the
        umbrella carrying the unready naming where
        triage's preparation stands unfinished."""
        labels = ((domainassign.GROUPING_UNREADY_LABEL,)
                  if unready else ())
        umbrella = self._issue(umbrella_number, repo=repo, labels=labels)
        members = []
        for index, number in enumerate(member_numbers):
            member = self._issue(
                number, repo=repo,
                labels=(member_labels or {}).get(index, ()))
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (umbrella, member),
            )
            members.append(member)
        self.db.commit()
        return umbrella, members

    def _working(self, seat, issue, door="", gate=None):
        """A seat at work: its claim on the issue (where
        ``claim`` stands) and its open Job, carrying the
        gate's started entry where one is named."""
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = clock_timestamp()"
            " WHERE id = %s",
            (seat, issue),
        )
        gate_id = None
        if gate is not None:
            gate_id = self.db.execute(
                "INSERT INTO resource_queue (queue, kind, state, worker_id,"
                " issue_id, started_at) VALUES (%s, 'seat', 'started', %s,"
                " %s, clock_timestamp()) RETURNING id",
                (gate, seat, issue),
            ).fetchone()[0]
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door,"
            " resource_queue_id) VALUES (%s, %s, 'GameRight', %s, %s)"
            " RETURNING id",
            (seat, issue, door, gate_id),
        ).fetchone()[0]
        self.db.commit()
        return job

    def _claimless_job(self, seat, issue, door=""):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', %s) RETURNING id",
            (seat, issue, door),
        ).fetchone()[0]
        self.db.commit()
        return job

    def _finish(self, name, at=5000.0):
        return self.writer.worker_event({
            "type": "worker.finished", "worker": name,
            "occurred_at": at, "sub_contact": "GameRight", "door": "",
            "refs": {"proof_ref": "the landing"},
        })

    def _consumer(self):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = domainconsume.RefillConsumer(listener_db, acting_db)
        consumer.listen()
        self._consumers.append(consumer)
        self.addCleanup(listener_db.close)
        self.addCleanup(acting_db.close)
        return consumer

    def _wake(self, consumer):
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _outcomes(self, kind=None):
        if kind is None:
            return self.db.execute(
                "SELECT desk, kind, summary, refs FROM deliveries"
                " ORDER BY id").fetchall()
        return self.db.execute(
            "SELECT desk, kind, summary, refs FROM deliveries"
            " WHERE kind = %s ORDER BY id", (kind,)).fetchall()

    # -- the proofs --

    def test_a_finish_at_capacity_refills_the_seat(self):
        # The Author's behaviour: the desk's working
        # seats stand full (holds at cap − 1, the reserve
        # seat standing empty), a seat waits, and a
        # finish refills the freed seat with no prod.
        self._entry(cap=3)
        seat_a = self._seat("gr-seat-a")
        seat_b = self._seat("gr-seat-b")
        seat_c = self._seat("gr-seat-c")
        first = self._issue(1826)
        second = self._issue(1827)
        _umbrella, members = self._grouping(1900, [1828])
        third = members[0]
        self._tree("wt-3")
        self._working(seat_a, first)
        self._working(seat_b, second)
        # The finisher's own work stands done: its issue
        # closed before its finish, the landing's form.
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s", (first,))
        self.db.commit()
        consumer = self._consumer()
        self._finish("gr-seat-a")
        result = self._wake(consumer)
        self.assertEqual(result.unfilled, [])
        self.assertEqual(len(result.refilled), 1)
        refill = result.refilled[0]
        self.assertEqual(refill.freed_worker, "gr-seat-a")
        self.assertEqual(refill.seated_worker, "gr-seat-c")
        self.assertEqual(refill.grouping_ref, "GameRight#1900")
        self.assertEqual(refill.member_refs, ("GameRight#1828",))
        # The seating stands in the record: the claim,
        # the open Job, the tree taken and named back.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (third,)), (seat_c,))
        job = self._one(
            "SELECT issue_id, worktree_queue_id FROM work_records"
            " WHERE worker_id = %s AND finished_at IS NULL", (seat_c,))
        self.assertEqual(job[0], third)
        self.assertEqual(
            self._one("SELECT state, job_id FROM worktree_queue"
                      " WHERE id = %s", (job[1],)),
            ("taken", refill.job_ids[0]))
        # The finisher's claim cleared at its finish
        # (GR #1823) and the refill did not re-take the
        # closed work.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (first,)), (None,))
        # And the outcome stands in the outbox, addressed
        # to the desk.
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        desk, _kind, summary, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertIn("gr-seat-c", summary)
        self.assertEqual(refs["freed_worker"], "gr-seat-a")
        self.assertEqual(refs["seated_worker"], "gr-seat-c")
        self.assertEqual(refs["grouping_ref"], "GameRight#1900")
        self.assertEqual(refs["member_refs"], ["GameRight#1828"])
        self.assertEqual(refs["job_ids"], list(refill.job_ids))

    def test_the_reserve_seat_refills_only_on_priority_work(self):
        self._entry(cap=2)
        holder = self._seat("gr-holder")
        held = self._issue(1830)
        self._working(holder, held)
        finisher = self._seat("gr-finisher")
        done = self._issue(1831, state="closed")
        self._claimless_job(finisher, done)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1901, [1832])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        # The desk's holds stand at cap − 1 (the
        # finisher's claimless finish moves no hold):
        # the refill would take the reserve seat, and
        # the grouping does not stand priority.
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "reserve")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))
        rows = self._outcomes("seat.unfilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["reason"], "reserve")
        # The same world with the grouping standing
        # priority (the vocabulary on its member): the
        # reserve seat is its to take.
        self.db.execute(
            "INSERT INTO issue_labels (issue_id, label)"
            " VALUES (%s, 'priority:high')", (head,))
        self.db.commit()
        worker2 = self._seat("gr-finisher-2")
        self._claimless_job(worker2, done)
        self._finish("gr-finisher-2", at=6000.0)
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.refilled[0].seated_worker, "gr-waiting")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (waiting,))

    def test_no_waiting_seat_stands_named(self):
        self._entry()
        worker = self._seat("gr-only")
        issue = self._issue(1833, state="closed")
        self._claimless_job(worker, issue)
        consumer = self._consumer()
        self._finish("gr-only")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "no-seat")
        rows = self._outcomes("seat.unfilled")
        self.assertEqual(len(rows), 1)
        self.assertIn("no seat stands waiting", rows[0][2])

    def test_no_grouping_stands_named(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1834, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        # Claimable work stands on the board, loose: the
        # draw takes groupings whole, and a card outside
        # every grouping is not its to take.
        loose = self._issue(1855)
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "no-grouping")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (loose,)), (None,))

    def test_the_head_unprepared_stands_named_and_nothing_fills_past_it(self):
        other = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self._entry()
        self._entry(repo=other)
        worker = self._seat("gr-worker")
        done = self._issue(1835, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        # The head grouping's member: no tree prepped
        # for its repository.
        _u1, members = self._grouping(1902, [1836])
        head = members[0]
        _u2, ready_members = self._grouping(1903, [1837], repo=other)
        ready = ready_members[0]
        ready_tree = self._tree("wt-other", repo=other)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "head-unprepared")
        self.assertIn("GameRight#1836", unfilled.detail)
        self.assertIn("preparation is incomplete", unfilled.detail)
        # Nothing filled past the grouping: the ready
        # grouping in the other repository stands
        # untouched.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (ready,)), (None,))
        self.assertEqual(
            self._one("SELECT state FROM worktree_queue WHERE id = %s",
                      (ready_tree,)), ("prepped",))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))

    def test_at_cap_stands_named(self):
        self._entry(cap=1)
        holder = self._seat("gr-holder")
        held = self._issue(1838)
        self._working(holder, held)
        finisher = self._seat("gr-finisher")
        done = self._issue(1839, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        _umbrella, members = self._grouping(1904, [1840])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "at-cap")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))

    def test_a_parked_workers_finish_triggers_no_refill(self):
        self._entry()
        parked = self._seat("gr-parked")
        worked = self._issue(1841, state="closed")
        self._claimless_job(parked, worked)
        domainrelay.RelayWriter(self.db).ask(
            "gr-parked", "GameRight", "which door is mine?")
        self._seat("gr-waiting")
        _umbrella, members = self._grouping(1905, [1842])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-parked")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "parked")
        self.assertIn("direction_requested", result.unfilled[0].detail)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))

    def test_a_parked_seat_is_never_the_candidate(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1843, state="closed")
        self._claimless_job(worker, done)
        parked = self._seat("gr-parked-waiting")
        domainrelay.RelayWriter(self.db).ask(
            "gr-parked-waiting", "GameRight", "which door is mine?")
        younger = self._seat("gr-younger")
        _umbrella, members = self._grouping(1906, [1844])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.refilled[0].seated_worker, "gr-younger")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (younger,))

    def test_the_freed_seats_gate_rides_the_refill(self):
        self._entry()
        gated = self._seat("gr-gated")
        done = self._issue(1845, state="closed")
        self._claimless_job(gated, done)
        self.db.execute(
            "UPDATE work_records SET resource_queue_id = %s"
            " WHERE worker_id = %s",
            (self.db.execute(
                "INSERT INTO resource_queue (queue, kind, state, worker_id,"
                " issue_id, started_at) VALUES ('heavy-cpu', 'seat',"
                " 'started', %s, %s, clock_timestamp()) RETURNING id",
                (gated, done)).fetchone()[0], gated),
        )
        self.db.commit()
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1907, [1846])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        # No entry stands queued in the freed seat's
        # pool: the gate leg names it.
        self._finish("gr-gated")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "gate-empty")
        # An entry queued: the refill takes it, and the
        # new Job carries the gate.
        queued = self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state)"
            " VALUES ('heavy-cpu', 'seat', 'queued') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        second = self._seat("gr-gated-2")
        self._claimless_job(second, done)
        self.db.execute(
            "UPDATE work_records SET resource_queue_id = %s"
            " WHERE worker_id = %s",
            (self._one("SELECT resource_queue_id FROM work_records"
                       " WHERE worker_id = %s", (gated,))[0], second),
        )
        self.db.commit()
        self._finish("gr-gated-2", at=6000.0)
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            self._one("SELECT resource_queue_id FROM work_records"
                      " WHERE worker_id = %s AND finished_at IS NULL",
                      (waiting,)), (queued,))
        self.assertEqual(
            self._one("SELECT state, worker_id FROM resource_queue"
                      " WHERE id = %s", (queued,)),
            ("started", waiting))

    def test_a_start_notice_moves_nothing(self):
        self._entry()
        consumer = self._consumer()
        self.writer.worker_event({
            "type": "worker.started", "worker": "gr-fresh",
            "occurred_at": 5000.0, "sub_contact": "GameRight", "door": "",
            "refs": {"parent": "GameRight"},
        })
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled, [])
        self.assertEqual(self._outcomes(), [])
        self.assertGreaterEqual(result.no_row, 1)

    def test_the_same_finish_rewoken_dedupes(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1847, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        self._grouping(1908, [1848])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        # The same finish's notice delivered again: the
        # standing outcome answers for it, and no second
        # seating or row stands.
        payload = domainwrite.domain_payload(
            "workers", worker, "gr-worker")
        self.db.execute("SELECT pg_notify('gameright_domain', %s)",
                        (payload,))
        self.db.commit()
        result = self._wake(consumer)
        self.assertEqual(result.deduped, 1)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(self._outcomes()), 1)
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"
                      " WHERE finished_at IS NULL"), (1,))

    def test_a_grouping_seats_whole(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1849, state="closed")
        self._claimless_job(worker, done)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1910, [1850, 1851, 1852])
        for index in range(3):
            self._tree(f"wt-{index + 1}")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.unfilled, [])
        self.assertEqual(len(result.refilled), 1)
        refill = result.refilled[0]
        self.assertEqual(refill.grouping_ref, "GameRight#1910")
        self.assertEqual(
            refill.member_refs,
            ("GameRight#1850", "GameRight#1851", "GameRight#1852"))
        self.assertEqual(len(refill.job_ids), 3)
        # Every member stands claimed by the seat, each
        # with its own open Job and its own tree taken.
        for member in members:
            self.assertEqual(
                self._one("SELECT claimed_by FROM issues WHERE id = %s",
                          (member,)), (waiting,))
        jobs = self.db.execute(
            "SELECT issue_id FROM work_records"
            " WHERE worker_id = %s AND finished_at IS NULL"
            " ORDER BY id", (waiting,)).fetchall()
        self.assertEqual([j[0] for j in jobs], members)
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["grouping_ref"], "GameRight#1910")
        self.assertEqual(
            rows[0][3]["member_refs"],
            ["GameRight#1850", "GameRight#1851", "GameRight#1852"])
        self.assertEqual(len(rows[0][3]["job_ids"]), 3)

    def test_an_unready_grouping_stands_named_and_fills_nothing_past_it(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1853, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        _u1, unready_members = self._grouping(
            1911, [1854], unready=True)
        _u2, ready_members = self._grouping(1912, [1855])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "grouping-unready")
        self.assertIn("GameRight#1911", unfilled.detail)
        self.assertIn("triage's unfinished work", unfilled.detail)
        # Nothing filled past it: the ready grouping
        # behind it stands untouched, and the unready
        # grouping's own member stands unclaimed.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (ready_members[0],)), (None,))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (unready_members[0],)), (None,))

    def test_triages_order_governs_the_draw(self):
        self._entry()
        done = self._issue(1856, state="closed")
        first_finisher = self._seat("gr-finisher-1")
        self._claimless_job(first_finisher, done)
        second_finisher = self._seat("gr-finisher-2")
        self._claimless_job(second_finisher, done)
        self._seat("gr-waiting-1")
        self._seat("gr-waiting-2")
        self._grouping(1913, [1857])
        self._grouping(1914, [1858])
        self._tree("wt-1")
        self._tree("wt-2")
        consumer = self._consumer()
        self._finish("gr-finisher-1")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1913")
        self._finish("gr-finisher-2", at=6000.0)
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1914")

    def test_a_grouping_with_a_claimed_member_is_not_the_draw(self):
        self._entry()
        holder = self._seat("gr-holder")
        _u1, taken = self._grouping(1915, [1859])
        self._working(holder, taken[0])
        worker = self._seat("gr-worker")
        done = self._issue(1860, state="closed")
        self._claimless_job(worker, done)
        waiting = self._seat("gr-waiting")
        _u2, standing = self._grouping(1916, [1861])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        # The first grouping stands taken by its
        # holder's live claim; the draw takes the next
        # grouping standing for the desk.
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1916")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (standing[0],)), (waiting,))

    def test_a_blocked_member_stands_named(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1862, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        _umbrella, members = self._grouping(1917, [1863])
        blocker = self._issue(1864)
        self.db.execute(
            "UPDATE issues SET blocked_by = %s WHERE id = %s",
            (blocker, members[0]))
        self.db.commit()
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "member-standing")
        self.assertIn("GameRight#1863", unfilled.detail)
        self.assertIn("blocked by GameRight#1864", unfilled.detail)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (None,))

    def test_the_grouping_lands_from_the_boards_own_events(self):
        # The ruling's proof: the grouping is authored
        # on the board and nowhere else — delivered as
        # the board's own events (the umbrella's issue
        # events, the sub_issues relations), it stands
        # in the derived grouping view, and the draw
        # takes it from the projection.
        self._entry()
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1920)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1921)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1922)))
        for member in (1921, 1922):
            self.writer.github_webhook(
                "sub_issues",
                _payload("parent_issue_added",
                         sub_issue=_issue(member),
                         parent_issue=_issue(1920),
                         parent_issue_repo={"full_name": REPO}))
        row = self._one(
            "SELECT ready, members, open_members, claimed_members"
            " FROM standing_groupings WHERE number = 1920")
        self.assertEqual(row, (True, 2, 2, 0))
        # Triage's unready naming lands the same way —
        # an issue event carrying the label — and the
        # view's readiness follows the record.
        named = _issue(1920)
        named["labels"] = [{"name": "grouping:unready"}]
        self.writer.github_webhook(
            "issues", _payload("labeled", issue=named))
        row = self._one(
            "SELECT ready FROM standing_groupings WHERE number = 1920")
        self.assertEqual(row, (False,))
        named["labels"] = []
        self.writer.github_webhook(
            "issues", _payload("unlabeled", issue=named))
        row = self._one(
            "SELECT ready FROM standing_groupings WHERE number = 1920")
        self.assertEqual(row, (True,))
        # And the draw takes the grouping the events
        # authored, whole.
        worker = self._seat("gr-board-worker")
        done = self._issue(1865, state="closed")
        self._claimless_job(worker, done)
        waiting = self._seat("gr-board-waiting")
        self._tree("wt-1")
        self._tree("wt-2")
        consumer = self._consumer()
        self._finish("gr-board-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        refill = result.refilled[0]
        self.assertEqual(refill.grouping_ref, "GameRight#1920")
        self.assertEqual(
            refill.member_refs, ("GameRight#1921", "GameRight#1922"))
        for number in (1921, 1922):
            self.assertEqual(
                self._one(
                    "SELECT claimed_by FROM issues WHERE number = %s",
                    (number,)), (waiting,))

    def test_a_finish_no_relation_names_writes_no_row(self):
        stray = self.db.execute(
            "INSERT INTO workers (name, kind, standing)"
            " VALUES ('stray-seat', 'seat', 'finished') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        consumer = self._consumer()
        payload = domainwrite.domain_payload(
            "workers", stray, "stray-seat")
        self.db.execute("SELECT pg_notify('gameright_domain', %s)",
                        (payload,))
        self.db.commit()
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled, [])
        self.assertEqual(self._outcomes(), [])
        self.assertEqual(len(result.refusals), 1)
        self.assertIn("no desk's relation names", result.refusals[0])

    # -- the discharge wakes' consumption (GR #1890) --

    def _discharge_wake(self, umbrella, umbrella_number, repo=None):
        """A grouping-discharged wake standing
        undisposed, in the write side's own form: the
        umbrella as its subject, the discharged
        relation in its refs."""
        repo_id = self.repo if repo is None else repo
        full = self._one(
            "SELECT owner || '/' || name FROM repositories"
            " WHERE id = %s", (repo_id,))[0]
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_GROUPING_DISCHARGED,
            f"{full}#{umbrella_number} stands discharged",
            issue_id=umbrella,
            refs={"repo": full, "number": umbrella_number,
                  "umbrella_issue_id": umbrella,
                  "member_issue_ids": [], "member_refs": [],
                  "blocker_issue_id": 0, "blocker_ref": "elsewhere#1",
                  "discharged_by": "blocker-closed",
                  "surface": "test"})
        self.db.commit()
        return wake_id

    def _wake_row(self, wake_id):
        return self._one(
            "SELECT disposition, disposition_reason FROM wake_entries"
            " WHERE id = %s", (wake_id,))

    def test_a_discharge_wake_disposes_acted_when_seated(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1870, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        umbrella, _members = self._grouping(1920, [1871])
        self._tree("wt-1")
        wake_id = self._discharge_wake(umbrella, 1920)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(len(result.discharges), 1)
        disposed = result.discharges[0]
        self.assertEqual(disposed.wake_id, wake_id)
        self.assertEqual(disposed.disposition, "acted")
        self.assertIn("seated", disposed.reason)
        self.assertEqual(self._wake_row(wake_id)[0], "acted")

    def test_a_discharge_wake_disposes_no_act_with_its_standing(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1872, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        # The grouping ahead in the record's order
        # seats; the discharged grouping behind it
        # stands ready and unseated.
        self._grouping(1921, [1873])
        umbrella, _members = self._grouping(1922, [1874])
        self._tree("wt-1")
        self._tree("wt-2")
        wake_id = self._discharge_wake(umbrella, 1922)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1921")
        self.assertEqual(len(result.discharges), 1)
        disposed = result.discharges[0]
        self.assertEqual(disposed.disposition, "no-act")
        self.assertIn("GameRight#1922", disposed.reason)
        self.assertIn("stands ready", disposed.reason)
        self.assertIn("GameRight#1921", disposed.reason)
        row = self._wake_row(wake_id)
        self.assertEqual(row[0], "no-act")
        self.assertEqual(row[1], disposed.reason)

    def test_a_discharge_wake_stands_without_its_desks_occasion(self):
        # The discharged grouping stands in a
        # repository no relation of this desk names:
        # the cycle answers this desk's finish, and the
        # wake is not disposed against a read that did
        # not happen at its own desk.
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1875, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        self._grouping(1923, [1876])
        self._tree("wt-1")
        other_repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'Elsewhere') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        umbrella, _members = self._grouping(
            1924, [1877], repo=other_repo)
        wake_id = self._discharge_wake(umbrella, 1924, repo=other_repo)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.discharges, [])
        self.assertEqual(self._wake_row(wake_id), (None, ""))


if __name__ == "__main__":
    unittest.main()
