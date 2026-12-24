"""The chain reading (GR #1187, slice S2 under
GR #1925): the landed issue's successor declaration
drawn as a loose card through the shadow discipline,
and the loose-card pick graded in its own terms.

The specimens: a declaration naming an open card
draws that card loose — never its grouping whole —
and leaves no standing writes; a held successor
stands on the contended leg, a blocked one on
member-standing, an unprepared one on
head-unprepared, one the record does not hold on
no-work; no declaration, a terminal, an action, and
another occasion's trigger each fall back to the
grouping draw's computation unchanged; the draw
narrowed to a named card takes that card where its
own pick would take another; and a loose-card pick
grades agreement where the seating that followed
took the card, chose-differently where it took other
work, stale-face where the interval took the card
elsewhere, shadow-unfilled where the actual filled
nothing, and a chain leg grades actual-over-leg
against the seating that followed. The Postgres
classes stand only where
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
    domainassign,
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def _declares(number):
    return (
        "The landed work.\n\n"
        f"**Successor declaration (§4.2):** #{number} "
        "(owner: GameRight, trigger: on-finish)\n")


class DomainChainShapeTests(unittest.TestCase):
    """The experiment's naming, no server: the chain
    reading stands as the machinery's second named
    experiment, and the consumer's standing experiment
    remains the standing draw — the chain reading
    stands as no live experiment on this build."""

    def test_the_chain_experiment_is_named(self):
        self.assertEqual(
            domainshadow.EXPERIMENT_CHAIN_READING, "chain-reading")

    def test_the_consumer_stands_no_chain_experiment(self):
        self.assertEqual(
            domainconsume.RefillConsumer.SHADOW_EXPERIMENT,
            domainshadow.EXPERIMENT_STANDING_DRAW)


class DomainChainPostgresTests(unittest.TestCase):
    """The chain reading over a real Postgres server,
    proved on a scratch database the run creates, in
    the shadow specimens' fixture form."""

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

        cls._scratch = f"gr_chain_test_{uuid.uuid4().hex[:12]}"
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

    def _issue(self, number, state="open", body=""):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state, body)"
            " VALUES (%s, %s, 'the work', %s, %s) RETURNING id",
            (self.repo, number, state, body),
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

    def _landed(self, finisher, number, body=""):
        """A landed issue and the finished Job that
        names it the finisher's landing."""
        landed = self._issue(number, state="closed", body=body)
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door,"
            " finished_at, outcome) VALUES (%s, %s, 'GameRight', '',"
            " clock_timestamp(), 'finished')",
            (finisher, landed),
        )
        self.db.commit()
        return landed

    def _compute_chain(self, seat, freed):
        row_id = domainshadow.compute_and_record_chain(
            self.db, desk="GameRight", freed_worker_id=freed,
            seat_worker_id=seat)
        self.db.commit()
        return row_id

    def _row(self, row_id):
        return self.db.execute(
            "SELECT id, experiment, grouping_issue_id, member_issue_id,"
            " pick, leg, grade, grade_detail FROM assignment_shadow"
            " WHERE id = %s", (row_id,)).fetchone()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    # -- the computation --

    def test_the_declared_successor_draws_loose(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        landed = self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        _umbrella, _members = self._grouping(2002, [2004])
        tree = self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, experiment, grouping_id, member, pick, leg, grade, _d = \
            self._row(row_id)
        self.assertEqual(experiment, "chain-reading")
        self.assertIsNone(leg)
        self.assertIsNone(member)
        self.assertIsNone(grouping_id)
        self.assertIsNone(grade)
        self.assertEqual(pick["form"], "loose-card")
        self.assertEqual(pick["declared_from"], landed)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], [successor])
        self.assertEqual(pick["members"][0]["worktree_name"], "wt-1")
        # Nothing the computation took stands.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (successor,)), (None,))
        self.assertEqual(
            self._one("SELECT state, job_id FROM worktree_queue"
                      " WHERE id = %s", (tree,)), ("prepped", None))
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"
                      " WHERE finished_at IS NULL"), (0,))
        self.assertEqual(
            self._one("SELECT count(*) FROM deliveries"), (0,))

    def test_a_grouping_member_successor_draws_loose_not_whole(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2004))
        umbrella, members = self._grouping(2002, [2004, 2005])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(pick["form"], "loose-card")
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], [members[0]])

    def test_a_held_successor_stands_on_the_contended_leg(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        holder = self._seat("gr-holder")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, successor))
        self.db.commit()
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertEqual(leg, "contended")
        self.assertEqual(member, successor)

    def test_a_blocked_successor_stands_on_member_standing(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2003))
        blocker = self._issue(2009)
        successor = self._issue(2003)
        self.db.execute(
            "UPDATE issues SET blocked_by = %s WHERE id = %s",
            (blocker, successor))
        self.db.commit()
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertEqual(leg, "member-standing")
        self.assertEqual(member, successor)

    def test_an_unprepared_successor_stands_on_head_unprepared(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertEqual(leg, "head-unprepared")
        self.assertEqual(member, successor)
        # The claim the draw took on the way stands
        # rolled back with the rest of the act.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (successor,)), (None,))

    def test_a_successor_the_record_does_not_hold_stands_on_no_work(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2999))
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertIsNone(member)
        self.assertEqual(leg, "no-work")

    def test_no_declaration_falls_back_to_the_grouping_draw(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body="The landed work, no declaration.")
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertNotIn("form", pick)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_a_terminal_declaration_falls_back(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(
            finisher, 2001,
            body="The landed work.\n\n"
                 "**Successor declaration (§4.2):** none\n")
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_an_action_declaration_falls_back(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(
            finisher, 2001,
            body="The landed work.\n\n"
                 "**Successor declaration (§4.2):** file the audit"
                 " card (owner: GameRight, trigger: on-finish)\n")
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_another_occasions_declaration_falls_back(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(
            finisher, 2001,
            body="The landed work.\n\n"
                 "**Successor declaration (§4.2):** #2003 "
                 "(owner: GameRight, trigger: on-merge)\n")
        self._issue(2003)
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    # -- the narrowed draw --

    def test_the_narrowed_draw_takes_the_named_card(self):
        waiting = self._seat("gr-waiting")
        first = self._issue(2010)
        named = self._issue(2011)
        self._tree("wt-1")
        self._tree("wt-2")
        whole = domainassign.assign_next_in(self.db, waiting)
        self.assertEqual(whole.assignment.issue_id, first)
        self.db.rollback()
        narrowed = domainassign.assign_next_in(
            self.db, waiting, issue_id=named)
        self.assertIsNotNone(narrowed.assignment)
        self.assertEqual(narrowed.assignment.issue_id, named)
        self.db.rollback()
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (named,)), (None,))

    def test_the_narrowed_draw_refuses_a_finished_worker_by_name(self):
        finisher = self._seat("gr-finisher")
        named = self._issue(2011)
        self.db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (finisher,))
        self.db.commit()
        with self.assertRaises(domainassign.AssignmentRefusal):
            domainassign.assign_next_in(
                self.db, finisher, issue_id=named)
        self.db.rollback()

    # -- the grading --

    def _chain_pick_row(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        return row_id, successor

    def _grade(self, row_id, actual):
        graded = domainshadow.grade_row(self.db, row_id, actual)
        self.db.commit()
        self.assertTrue(graded)
        return self._row(row_id)

    def test_a_loose_pick_grades_agreement_when_the_seating_takes_it(self):
        row_id, successor = self._chain_pick_row()
        umbrella, members = self._grouping(2010, [2011])
        self.db.execute(
            "UPDATE issues SET parent_id = %s WHERE id = %s",
            (umbrella, successor))
        self.db.commit()
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=(members[0], successor),
            job_ids=(901,), seat_worker_id=None,
            words="a staged seating")
        _id, _e, _g, _m, _p, _l, grade, detail = self._grade(row_id, actual)
        self.assertEqual(grade, "agreement")
        self.assertIn(f"issue {successor}", detail)

    def test_a_loose_pick_grades_chose_differently(self):
        row_id, _successor = self._chain_pick_row()
        umbrella, members = self._grouping(2010, [2011])
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=tuple(members), job_ids=(901,),
            seat_worker_id=None, words="a staged seating")
        _id, _e, _g, _m, _p, _l, grade, _d = self._grade(row_id, actual)
        self.assertEqual(grade, "chose-differently")

    def test_a_loose_pick_grades_shadow_unfilled(self):
        row_id, _successor = self._chain_pick_row()
        actual = domainshadow.ActualOutcome(
            seated=False, grouping_issue_id=None,
            member_issue_ids=(), job_ids=(), seat_worker_id=None,
            words="the seat stood unfilled: no grouping stands")
        _id, _e, _g, _m, _p, _l, grade, _d = self._grade(row_id, actual)
        self.assertEqual(grade, "shadow-unfilled")

    def test_a_loose_pick_grades_stale_face(self):
        row_id, successor = self._chain_pick_row()
        other = self._seat("gr-other")
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', '')",
            (other, successor))
        self.db.commit()
        umbrella, members = self._grouping(2010, [2011])
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=tuple(members), job_ids=(901,),
            seat_worker_id=None, words="a staged seating")
        _id, _e, _g, _m, _p, _l, grade, _d = self._grade(row_id, actual)
        self.assertEqual(grade, "stale-face")

    def test_a_chain_leg_grades_actual_over_leg(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        holder = self._seat("gr-holder")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, successor))
        self.db.commit()
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        umbrella, members = self._grouping(2010, [2011])
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=tuple(members), job_ids=(901,),
            seat_worker_id=None, words="a staged seating")
        _id, _e, _g, _m, _p, leg, grade, _d = self._grade(row_id, actual)
        self.assertEqual(leg, "contended")
        self.assertEqual(grade, "actual-over-leg")


if __name__ == "__main__":
    unittest.main()
