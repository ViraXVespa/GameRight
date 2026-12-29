from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import (domainconsume, domainread,
                              domainschema, domainwake)
from domainconditionskit import DSN


def _scratch8_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test8"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class EscalationPostgresTests(unittest.TestCase):
    """GR #2254's specimens: the escalation tier over
    the stop family — a stop in the escalation set
    (seat-held, open-course-silence, systemic-red)
    standing past the standing hour unconsumed fires
    a second wake routed to main as a decision, read
    on the condition's standing rather than on the
    desk wake's paperwork. Systemic-red's own
    specimens stand in their suite as the general
    form's regression proof. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_conditions_test8"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch8_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.conditions', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " milestone) VALUES (%s, 2254, 'Escalation',"
            " 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

    def _seat(self, name):
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (name, self.desk),
        ).fetchone()[0]
        self.db.commit()
        return seat

    def _stop(self, seat, ago):
        stop = self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act,"
            " tree, stopped_at) VALUES (%s, 'approval',"
            " 'the push', 'seat/held-tree',"
            " clock_timestamp() - %s::interval)"
            " RETURNING id",
            (seat, ago),
        ).fetchone()[0]
        self.db.commit()
        return stop

    def _silent_seat(self, name, last_seen_ago):
        seat = self._seat(name)
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk) VALUES (%s, %s, 'GameRight')",
            (seat, self.issue),
        )
        self.db.execute(
            "UPDATE workers SET alive = true,"
            " last_seen = clock_timestamp() - %s::interval"
            " WHERE id = %s",
            (last_seen_ago, seat),
        )
        self.db.commit()
        return seat

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self, condition):
        return self.db.execute(
            "SELECT id, subject, worker_id, refs"
            " FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition' = %s"
            " ORDER BY id",
            (condition,),
        ).fetchall()

    def _consumer(self, wake_id):
        row = self.db.execute(
            "SELECT consumer FROM standing_wake_entries"
            " WHERE id = %s", (wake_id,)).fetchone()
        return row[0] if row else None

    # -- the held seat ---------------------------------

    def test_a_held_seat_past_the_hour_escalates_to_main(self):
        seat = self._seat("gr-held-aged")
        self._stop(seat, "2 hours")
        self._pass()
        wakes = self._wakes("seat-held")
        self.assertEqual(len(wakes), 2)
        desk_wake, main_wake = wakes
        self.assertNotIn("escalated", desk_wake[3])
        self.assertEqual(self._consumer(desk_wake[0]), "GameRight")
        self.assertEqual(main_wake[3].get("escalated"), "author")
        self.assertIn("escalates to the Author", main_wake[3]["ground"])
        self.assertEqual(main_wake[2], seat)
        self.assertEqual(self._consumer(main_wake[0]), "ViraXVespa")
        self._pass()
        self.assertEqual(len(self._wakes("seat-held")), 2)

    def test_a_held_seat_inside_the_hour_does_not_escalate(self):
        seat = self._seat("gr-held-young")
        self._stop(seat, "10 minutes")
        self._pass()
        wakes = self._wakes("seat-held")
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][3])

    def test_a_cleared_stop_escalates_never(self):
        seat = self._seat("gr-held-cleared")
        stop = self._stop(seat, "2 hours")
        self.db.execute(
            "UPDATE flag_stops SET cleared_at = now(),"
            " clearance = 'author-word' WHERE id = %s", (stop,))
        self.db.commit()
        self._pass()
        self.assertEqual(self._wakes("seat-held"), [])

    def test_a_disposed_summons_still_escalates_on_the_standing(self):
        seat = self._seat("gr-held-papered")
        self._stop(seat, "2 hours")
        # The summons the firing pass records for this
        # instance, seeded in the pass's own form and
        # disposed by its desk before the pass runs:
        # the escalation must read the stop's standing,
        # not the summons' paperwork — a disposed
        # summons consumes nothing while the stop
        # itself stands.
        since = self.db.execute(
            "SELECT since FROM standing_conditions"
            " WHERE condition = 'seat-held'"
        ).fetchone()[0]
        since_iso = since.isoformat()
        wake = domainwake.record_wake(
            self.db, domainwake.KIND_STANDING_CONDITION,
            "gr-held-papered", worker_id=seat,
            refs={"condition": "seat-held",
                  "table": "workers", "row_id": seat,
                  "instance": since_iso, "since": since_iso,
                  "ground": "the specimen summons"})
        self.db.execute(
            "UPDATE wake_entries SET disposition = 'acted',"
            " disposition_reason = 'the specimen desk read',"
            " disposed_at = now() WHERE id = %s", (wake,))
        self.db.commit()
        self._pass()
        wakes = self._wakes("seat-held")
        self.assertEqual(len(wakes), 2)
        self.assertEqual(wakes[0][0], wake)
        self.assertEqual(wakes[1][3].get("escalated"), "author")
        self.assertEqual(self._consumer(wakes[1][0]), "ViraXVespa")

    # -- the silent seat -------------------------------

    def test_a_silent_seat_past_its_bound_escalates_to_main(self):
        self._silent_seat("gr-silent-aged", "3 hours")
        # GR #2617: the silence stands on the
        # prepared workers panel — the refresh
        # stands the generation the pass pictures.
        domainread.refresh_presentation(self.db)
        self._pass()
        wakes = self._wakes("open-course-silence")
        self.assertEqual(len(wakes), 2)
        desk_wake, main_wake = wakes
        self.assertNotIn("escalated", desk_wake[3])
        self.assertEqual(main_wake[3].get("escalated"), "author")
        self.assertIn("escalates to the Author", main_wake[3]["ground"])
        self.assertEqual(self._consumer(main_wake[0]), "ViraXVespa")

    def test_a_silent_seat_inside_its_escalation_hour_waits(self):
        # The condition's own hour stands inside its
        # since: at ninety minutes of silence the stall
        # pictures and fires to its desk, and the
        # escalation hour runs from the last act — the
        # desk's effective hour runs from its summons.
        self._silent_seat("gr-silent-young", "90 minutes")
        domainread.refresh_presentation(self.db)
        self._pass()
        wakes = self._wakes("open-course-silence")
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][3])
