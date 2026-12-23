"""The shadow discipline (GR #1187, slice S1 under
GR #1925): a named draw behaviour's would-be seating,
computed through the draw's own acts under a
savepoint that always rolls back, recorded in the
assignment record, and graded against the next
seating that stands.

The specimens: a computation of the standing draw's
next seating leaves zero standing writes — no claim,
no taken tree, no Job, no delivery — and its record
standing with the pick named; a refill cycle grades
its own computation agreement where the loop took
the pick whole; the reserve's unfilled outcome grades
a standing pick shadow-unfilled (the refill failure's
class); a computation that stood on the
head-unprepared leg grades actual-over-leg against
the seating that followed once preparation landed; a
pick overtaken in the interval — its member taken by
another seating while the first seating that stood
went elsewhere — grades stale-face, and a pick the
interval narrowed (a member closed as done) grades
chose-differently; the grading's update closes the
row's first version into its history twin; and the
record read returns the outcomes and the shadow
together. The Postgres classes stand only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
server, in the standing form.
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
    domainshadow,
    domainwrite,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"


class DomainShadowShapeTests(unittest.TestCase):
    """The machinery's form, no server: the standing
    experiment is the standing draw, the grading
    classes are the design record's five, and the
    module's imports carry no journal and no GitHub
    reader — the computation reads the domain tables
    alone."""

    def test_standing_experiment_is_the_standing_draw(self):
        self.assertEqual(
            domainshadow.EXPERIMENT_STANDING_DRAW, "standing-draw")
        self.assertEqual(
            domainconsume.RefillConsumer.SHADOW_EXPERIMENT,
            domainshadow.EXPERIMENT_STANDING_DRAW)

    def test_grade_classes_are_the_designs_five(self):
        self.assertEqual(
            set(domainshadow.GRADES),
            {"agreement", "chose-differently", "shadow-unfilled",
             "actual-over-leg", "stale-face"})

    def test_imports_carry_no_journal_and_no_reader(self):
        source = Path(domainshadow.__file__).read_text(encoding="utf-8")
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "domainwrite", "domainread"):
            self.assertNotIn(absent, whole)

    def test_shadow_table_stands_twinned_with_its_pairs(self):
        spec = next(
            spec for spec in domainschema.TABLES
            if spec["name"] == "assignment_shadow")
        self.assertTrue(spec["twin"])
        constraints = " ".join(spec["constraints"])
        self.assertIn("num_nonnulls(pick, leg) = 1", constraints)
        self.assertIn("(grade IS NULL) = (graded_at IS NULL)",
                      constraints)


class DomainShadowPostgresTests(unittest.TestCase):
    """The shadow discipline over a real Postgres
    server, proved on a scratch database the run
    creates, in the refill specimens' fixture form."""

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

        cls._scratch = f"gr_shadow_test_{uuid.uuid4().hex[:12]}"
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
        self._consumers = []
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, NULL, NULL)",
            (self.desk, self.repo),
        )
        self.db.commit()

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()
        self.db.close()

    # -- the world --

    def _seat(self, name):
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (name, self.desk),
        ).fetchone()[0]
        self.db.commit()
        return seat

    def _issue(self, number, state="open"):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " VALUES (%s, %s, 'the work', %s) RETURNING id",
            (self.repo, number, state),
        ).fetchone()[0]
        self.db.commit()
        return issue

    def _tree(self, name="wt-1"):
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id, preparation)"
            " VALUES (%s, %s, %s, 'clean tree at the base') RETURNING id",
            (name, f"/tmp/{name}", self.repo),
        ).fetchone()[0]
        self.db.commit()
        return tree

    def _grouping(self, umbrella_number, member_numbers):
        umbrella = self._issue(umbrella_number)
        members = []
        for number in member_numbers:
            member = self._issue(number)
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (umbrella, member),
            )
            members.append(member)
        self.db.commit()
        return umbrella, members

    def _claimless_job(self, seat, issue):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', '') RETURNING id",
            (seat, issue),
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

    def _shadow_rows(self):
        return self.db.execute(
            "SELECT id, experiment, grouping_issue_id, member_issue_id,"
            " pick, leg, grade, grade_detail FROM assignment_shadow"
            " ORDER BY id").fetchall()

    def _compute(self, seat):
        row_id = domainshadow.compute_and_record(
            self.db, experiment=domainshadow.EXPERIMENT_STANDING_DRAW,
            desk="GameRight", freed_worker_id=seat, seat_worker_id=seat)
        self.db.commit()
        return row_id

    # -- the proofs --

    def test_a_computation_leaves_no_standing_writes(self):
        waiting = self._seat("gr-waiting")
        umbrella, members = self._grouping(1900, [1926])
        tree = self._tree("wt-1")
        row_id = self._compute(waiting)
        # The record stands, with the pick named whole.
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 1)
        _id, experiment, grouping_id, _member, pick, leg, grade, _d = rows[0]
        self.assertEqual(_id, row_id)
        self.assertEqual(experiment, "standing-draw")
        self.assertEqual(grouping_id, umbrella)
        self.assertIsNone(leg)
        self.assertIsNone(grade)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)
        self.assertEqual(pick["members"][0]["worktree_name"], "wt-1")
        # And nothing the computation took stands: no
        # claim, the tree unprepped-and-untaken, no Job,
        # no delivery.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (None,))
        self.assertEqual(
            self._one("SELECT state, job_id FROM worktree_queue"
                      " WHERE id = %s", (tree,)), ("prepped", None))
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"), (0,))
        self.assertEqual(
            self._one("SELECT count(*) FROM deliveries"), (0,))

    def test_a_refill_cycle_grades_its_computation_agreement(self):
        finisher = self._seat("gr-finisher")
        done = self._issue(1901, state="closed")
        self._claimless_job(finisher, done)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1902, [1927])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 1)
        _id, _e, _g, _m, pick, leg, grade, detail = rows[0]
        self.assertIsNone(leg)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)
        self.assertEqual(grade, "agreement")
        self.assertIn("took the shadow's pick whole", detail)
        # The seating itself stands, untouched by the
        # computation that shadowed it.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (waiting,))

    def test_the_reserve_grades_a_standing_pick_shadow_unfilled(self):
        # The desk's holds stand at cap − 1 against a
        # one-member grouping: the refill holds the
        # reserve, the shadow's pick stands computed.
        self.db.execute(
            "UPDATE assignments SET seat_cap = 2"
            " WHERE root_worker_id = %s", (self.desk,))
        holder = self._seat("gr-holder")
        held = self._issue(1910)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, held))
        self._claimless_job(holder, held)
        finisher = self._seat("gr-finisher")
        done = self._issue(1911, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        _umbrella, _members = self._grouping(1912, [1913])
        self._tree("wt-1")
        self.db.commit()
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled[0].reason, "reserve")
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 1)
        _id, _e, _g, _m, pick, leg, grade, detail = rows[0]
        self.assertIsNotNone(pick)
        self.assertIsNone(leg)
        self.assertEqual(grade, "shadow-unfilled")
        self.assertIn("the actual filled nothing", detail)

    def test_a_leg_grades_actual_over_leg_against_the_next_seating(self):
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1920, [1921])
        # No tree stands: the computation legs on the
        # head's preparation, and stands ungraded — its
        # cycle is the test's own hand, so no outcome of
        # its own grades it.
        row_id = self._compute(waiting)
        rows = self._shadow_rows()
        self.assertEqual(rows[0][5], "head-unprepared")
        self.assertEqual(rows[0][3], members[0])
        self.assertIsNone(rows[0][6])
        # Preparation lands; a finish's cycle seats the
        # grouping, and that seating grades the standing
        # row — while the cycle's own computation, made
        # with the tree standing, grades agreement.
        self._tree("wt-1")
        finisher = self._seat("gr-finisher")
        done = self._issue(1922, state="closed")
        self._claimless_job(finisher, done)
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][0], row_id)
        self.assertEqual(rows[0][6], "actual-over-leg")
        self.assertIn("head-unprepared", rows[0][7])
        self.assertEqual(rows[1][6], "agreement")

    def test_a_narrowed_pick_grades_chose_differently(self):
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1930, [1931, 1932])
        self._tree("wt-1")
        self._tree("wt-2")
        self._compute(waiting)
        # One member's work lands in the interval: the
        # grouping seats its open remainder, a pick the
        # shadow did not make.
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (members[1],))
        self.db.commit()
        finisher = self._seat("gr-finisher")
        done = self._issue(1933, state="closed")
        self._claimless_job(finisher, done)
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        rows = self._shadow_rows()
        self.assertEqual(rows[0][6], "chose-differently")
        self.assertIn("the actual seated grouping", rows[0][7])
        # The grading's update closed the computation's
        # first version into the twin, ungraded as it
        # was written.
        history = self.db.execute(
            "SELECT grade FROM assignment_shadow_history"
            " WHERE id = %s ORDER BY lower(sys_period)",
            (rows[0][0],)).fetchall()
        self.assertEqual(len(history), 1)
        self.assertIsNone(history[0][0])

    def _hand_seating(self, seat, issue):
        """A seating standing by a surface's own hand,
        in the write side's form: the claim pair on the
        issue's row and the seat's open Job over it,
        committed as its own act."""
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (seat, issue))
        self._claimless_job(seat, issue)
        self.db.commit()

    def test_a_pick_taken_in_the_interval_grades_stale_face(self):
        waiting = self._seat("gr-waiting")
        _ua, members_a = self._grouping(1940, [1941])
        _ub, members_b = self._grouping(1942, [1943])
        self._tree("wt-1")
        self._compute(waiting)
        # In the interval, two seatings stand by other
        # hands, in this order: the first seats the
        # other grouping's member — the first seating
        # the grading reads against — and the second
        # takes the shadow's own member. The pick went
        # stale under the shadow between its computation
        # and its grading.
        other = self._seat("gr-other")
        self._hand_seating(other, members_b[0])
        third = self._seat("gr-third")
        self._hand_seating(third, members_a[0])
        graded = domainshadow.grade_standing_against_record(
            self.db, desk="GameRight")
        self.db.commit()
        self.assertEqual(graded, 1)
        rows = self._shadow_rows()
        self.assertEqual(rows[0][6], "stale-face")
        self.assertIn("went stale in the interval", rows[0][7])

    def test_the_record_read_returns_both_halves(self):
        finisher = self._seat("gr-finisher")
        done = self._issue(1950, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        self._grouping(1951, [1952])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        self._wake(consumer)
        record = domainshadow.read_record(self.db)
        self.assertEqual(len(record["outcomes"]), 1)
        self.assertEqual(record["outcomes"][0]["kind"], "seat.refilled")
        self.assertEqual(len(record["shadow"]), 1)
        self.assertEqual(record["shadow"][0]["grade"], "agreement")
        self.assertEqual(
            record["shadow"][0]["experiment"], "standing-draw")
        narrowed = domainshadow.read_record(self.db, desk="GameRight")
        self.assertEqual(len(narrowed["shadow"]), 1)
        empty = domainshadow.read_record(self.db, desk="NoSuchDesk")
        self.assertEqual(empty, {"outcomes": [], "shadow": []})

    def test_the_command_reads_the_record_whole(self):
        # The read surface itself: signal assignment-record,
        # invoked through its handler against the standing
        # record, returns both halves in its rendered lines.
        from types import SimpleNamespace

        from gameright.core.registry import load_registry
        from gameright.signal import commands

        registered = load_registry().get("signal", "assignment-record")
        self.assertEqual(registered.id, "signal assignment-record")

        finisher = self._seat("gr-finisher")
        done = self._issue(1960, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        self._grouping(1961, [1962])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        self._wake(consumer)
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                desk=None, limit=50, dsn=self.dsn, deployment=None),
            out=[],
        )
        status, fields = commands.assignment_record_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["ok"])
        self.assertEqual(fields["shadow_rows"], 1)
        self.assertEqual(fields["outcomes"], 1)
        text = "\n".join(ctx.out)
        self.assertIn("standing-draw", text)
        self.assertIn("graded agreement", text)
        self.assertIn("seat.refilled", text)


if __name__ == "__main__":
    unittest.main()
