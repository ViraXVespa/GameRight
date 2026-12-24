"""The house order on the domain layer (GR #1558,
under GR #1935): the board-authored record, the
refill consumer's read of it at draw time, and the
nonconformance derivation — proved in the refill
specimens' fixture form.

The design of record is GR #1187's design record
(on its face, 2026-12-23), §5: the order authored
once on the board and derived one-way; a seating
the order excludes standing unfilled with the order
as its named leg; nonconformance a standing
condition in the reconciler's form.
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from gameright.signal import (domainconsume, domainorder,
                              domainread, domainschema,
                              domainshadow, domainwrite)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class DomainOrderShapeTests(unittest.TestCase):
    """The machinery's form, no server: the term
    vocabulary is the board's colon form, the
    mechanics reading honours the record's field
    line and defaults to the specimen's mechanic,
    and the module's imports carry no journal, no
    GitHub reader, and no writer — the order reads
    the domain tables alone and authors nothing."""

    def test_the_term_vocabulary_is_the_boards_colon_form(self):
        self.assertEqual(domainorder.ORDER_LABEL, "house-order")
        self.assertEqual(domainorder.POOL_PREFIX, "pool:")
        self.assertEqual(domainorder.SCOPE_PREFIX, "scope:")
        self.assertEqual(domainorder.EXCEPT_PREFIX, "except:")
        self.assertEqual(domainorder.LIFT_PREFIX, "lift:")

    def test_mechanics_reads_the_records_field_line(self):
        self.assertEqual(
            domainorder.mechanics_of(
                "The order.\n\nMechanics: immediate\n"),
            "immediate")
        self.assertEqual(
            domainorder.mechanics_of("Mechanics: finish-current"),
            "finish-current")

    def test_mechanics_defaults_to_the_specimens_mechanic(self):
        self.assertEqual(
            domainorder.mechanics_of("no field line stands"),
            "finish-current")
        self.assertEqual(
            domainorder.mechanics_of("Mechanics: sideways"),
            "finish-current")
        self.assertEqual(domainorder.mechanics_of(""), "finish-current")

    def test_imports_carry_no_journal_and_no_writer(self):
        source = Path(domainorder.__file__).read_text(encoding="utf-8")
        imports = [
            line for line in source.splitlines()
            if line.startswith(("import ", "from "))
        ]
        whole = "\n".join(imports)
        for absent in ("ghaccess", "github_live", "githubadapter",
                       "journal", "domainwrite", "domainread"):
            self.assertNotIn(absent, whole)


class DomainOrderPostgresTests(unittest.TestCase):
    """The order over a real Postgres server, proved
    on a scratch database the run creates, in the
    refill specimens' fixture form."""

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

        cls._scratch = f"gr_order_test_{uuid.uuid4().hex[:12]}"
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

    def _issue(self, number, state="open", labels=(), body=""):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state, body)"
            " VALUES (%s, %s, 'the work', %s, %s) RETURNING id",
            (self.repo, number, state, body),
        ).fetchone()[0]
        for label in labels:
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label)"
                " VALUES (%s, %s)",
                (issue, label),
            )
        self.db.commit()
        return issue

    def _order(self, number, labels=(), body=""):
        return self._issue(
            number, labels=("house-order", *labels), body=body)

    def _tree(self, name="wt-1"):
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id, preparation)"
            " VALUES (%s, %s, %s, 'clean tree at the base') RETURNING id",
            (name, f"/tmp/{name}", self.repo),
        ).fetchone()[0]
        self.db.commit()
        return tree

    def _grouping(self, umbrella_number, member_numbers,
                  umbrella_labels=(), member_labels=()):
        umbrella = self._issue(umbrella_number, labels=umbrella_labels)
        members = []
        for number in member_numbers:
            member = self._issue(number, labels=member_labels)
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

    def _refill_world(self, umbrella_number, member_numbers, **grouping_kw):
        """A finisher whose finish frees the seat, a
        waiting seat, a grouping, and a tree: the
        refill specimen's standing world."""
        finisher = self._seat("gr-finisher")
        done = self._issue(1901, state="closed")
        self._claimless_job(finisher, done)
        waiting = self._seat("gr-waiting")
        umbrella, members = self._grouping(
            umbrella_number, member_numbers, **grouping_kw)
        self._tree("wt-1")
        self.db.commit()
        return waiting, umbrella, members

    def _run_refill(self):
        consumer = self._consumer()
        self._finish("gr-finisher")
        return self._wake(consumer)

    # -- the consumer's read --

    def test_an_in_pool_pick_seats_under_a_standing_order(self):
        self._order(1950, labels=("pool:task:signal",))
        waiting, _umbrella, members = self._refill_world(
            1951, [1952], member_labels=("task:signal",))
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (waiting,))

    def test_an_out_of_pool_pick_stands_unfilled_on_the_order(self):
        order = self._order(1960, labels=("pool:task:signal",))
        waiting, _umbrella, members = self._refill_world(1961, [1962])
        result = self._run_refill()
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "order")
        self.assertIn("GameRight#1960", unfilled.detail)
        self.assertIn("task:signal", unfilled.detail)
        # The outbox row carries the order in its refs.
        kind, refs = self._one(
            "SELECT kind, refs FROM deliveries"
            " WHERE kind = 'seat.unfilled'")
        self.assertEqual(refs["reason"], "order")
        self.assertEqual(refs["order_issue_id"], order)
        self.assertEqual(refs["order_ref"], "GameRight#1960")
        # Nothing was taken past the order: no claim,
        # no Job for the waiting seat.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (None,))
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"
                      " WHERE worker_id = %s", (waiting,)), (0,))
        # The shadow's computation of the same cycle
        # grades against the outcome's own words, which
        # name the order (GR #1187's design, §3).
        grade, detail = self._one(
            "SELECT grade, grade_detail FROM assignment_shadow")
        self.assertEqual(grade, "shadow-unfilled")
        self.assertIn("standing order", detail)

    def test_an_excepted_grouping_seats_despite_the_order(self):
        self._order(1970, labels=(
            "pool:task:signal", "except:lane:held-out"))
        waiting, _umbrella, members = self._refill_world(
            1971, [1972], umbrella_labels=("lane:held-out",))
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (waiting,))

    def test_a_desk_the_order_excepts_stands_unscoped(self):
        self._order(1980, labels=(
            "pool:task:signal", "except:GameRight"))
        self._refill_world(1981, [1982])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_an_order_scoped_elsewhere_binds_nothing_here(self):
        self._order(1990, labels=(
            "pool:task:signal", "scope:DepthDriver"))
        self._refill_world(1991, [1992])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_a_pool_less_order_binds_nothing(self):
        self._order(2000)
        self._refill_world(2001, [2002])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_a_lifted_order_binds_nothing(self):
        # The lift label's open population stands
        # empty: no open issue carries task:signal.
        self._order(2010, labels=(
            "pool:task:signal", "lift:task:signal"))
        self._refill_world(2011, [2012])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_an_unlifted_order_stands(self):
        self._order(2020, labels=(
            "pool:task:docs", "lift:task:signal"))
        # The lift population stands: an open issue
        # carries the named label.
        self._issue(2023, labels=("task:signal",))
        self._refill_world(2021, [2022])
        result = self._run_refill()
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled[0].reason, "order")

    def test_the_orders_closing_lifts_it(self):
        order = self._order(2030, labels=("pool:task:signal",))
        self._refill_world(2031, [2032])
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (order,))
        self.db.commit()
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    # -- the read surface --

    def test_the_standing_orders_view_states_the_terms(self):
        order = self._order(
            2040,
            labels=("pool:task:signal", "scope:GameRight",
                    "except:lane:held-out", "lift:task:signal"),
            body="The order.\n\nMechanics: immediate\n")
        # The lift population stands, so the order stands.
        self._issue(2041, labels=("task:signal",))
        row = self._one(
            "SELECT pool, scope, exceptions, lift, mechanics, standing"
            " FROM standing_orders WHERE id = %s", (order,))
        self.assertEqual(
            row, (["task:signal"], ["GameRight"], ["lane:held-out"],
                  ["task:signal"], "immediate", True))
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (order,))
        self.db.commit()
        self.assertEqual(
            self._one("SELECT standing FROM standing_orders"
                      " WHERE id = %s", (order,)), (False,))

    # -- nonconformance --

    def test_nonconformance_stands_in_the_conditions(self):
        self._order(2050, labels=("pool:task:signal",))
        outside = self._seat("gr-outside")
        outside_issue = self._issue(2051)
        outside_job = self._claimless_job(outside, outside_issue)
        inside = self._seat("gr-inside")
        inside_issue = self._issue(2052, labels=("task:signal",))
        self._claimless_job(inside, inside_issue)
        rows = self.db.execute(
            "SELECT row_id, \"key\", ground FROM standing_conditions"
            " WHERE condition = 'order-nonconformance'").fetchall()
        self.assertEqual(len(rows), 1)
        row_id, key, ground = rows[0]
        self.assertEqual(row_id, outside_job)
        self.assertEqual(key, "gr-outside")
        self.assertIn("GameRight#2050", ground)
        # The Job's finish dissolves the condition:
        # a finished seat no longer stands outside.
        self.db.execute(
            "UPDATE work_records SET finished_at = clock_timestamp(),"
            " outcome = 'landed' WHERE id = %s", (outside_job,))
        self.db.commit()
        self.assertEqual(
            self._one("SELECT count(*) FROM standing_conditions"
                      " WHERE condition = 'order-nonconformance'"),
            (0,))


if __name__ == "__main__":
    unittest.main()
