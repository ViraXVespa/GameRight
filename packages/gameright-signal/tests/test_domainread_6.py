from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadPostgres_part5:
    def test_finished_workers_dissolve_out_of_the_current_set(self):
        # GR #1843: the composed current state carries
        # the current set alone. The fixtures stand a
        # desk and an open seat; this specimen adds a
        # seat that finishes, a seat that dies under the
        # launcher, and a seat parked on the relay, and
        # claims the fixture issue under the finished
        # seat — the stale-claim form, whose holder's
        # desk the issue's own member states.
        refresher = self._refresher()
        db = self.db
        done = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-done-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (done,))
        db.execute(
            "INSERT INTO workers (name, kind, parent_id, standing,"
            " exit_state) VALUES ('gr-died-seat', 'seat', %s, 'died',"
            " 'exit code 3')",
            (self.desk,))
        parked = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-parked-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        entry = db.execute(
            "INSERT INTO relay_entries (from_worker_id,"
            " target_worker_id, message) VALUES (%s, %s, 'which way?')"
            " RETURNING id",
            (parked, self.desk),
        ).fetchone()[0]
        db.execute(
            "UPDATE workers SET direction_relay_id = %s WHERE id = %s",
            (entry, parked))
        db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (done, self.issue))
        db.commit()

        # The by-id composition stands whole: every
        # worker stands in standing_workers, the
        # finished holder among them.
        whole = {r[0] for r in db.execute(
            "SELECT name FROM standing_workers").fetchall()}
        self.assertEqual(
            whole,
            {"GameRight", "gr-1767-read-seat", "gr-done-seat",
             "gr-died-seat", "gr-parked-seat"})
        # The current set dissolves exactly the
        # finished: the open, the died and the parked
        # stand; the finished stands nowhere in it.
        current = {r[0] for r in db.execute(
            "SELECT name FROM standing_current_workers").fetchall()}
        self.assertEqual(
            current,
            {"GameRight", "gr-1767-read-seat", "gr-died-seat",
             "gr-parked-seat"})

        record = self._await_refresh(refresher)
        self.assertIn("workers", record["keys"])
        drawn = domainread.read_state(db)
        self.assertEqual(
            {w["name"] for w in drawn["state"]["workers"]}, current)
        by_name = {w["name"]: w for w in drawn["state"]["workers"]}
        self.assertEqual(by_name["gr-died-seat"]["exit_state"],
                         "exit code 3")
        self.assertTrue(by_name["gr-parked-seat"]["direction_requested"])
        panel = domainread.read_panel(db, "workers")
        self.assertEqual({w["name"] for w in panel}, current)

        # The claimed item states its finished holder's
        # desk on its own member, in the plain view and
        # in the document alike.
        issue = db.execute(
            "SELECT claimed_by_name, claimed_by_desk_name"
            " FROM standing_issues WHERE id = %s",
            (self.issue,)).fetchone()
        self.assertEqual(issue, ("gr-done-seat", "GameRight"))
        drawn_issue = drawn["state"]["issues"][0]
        self.assertEqual(drawn_issue["claimed_by_desk_name"], "GameRight")

        # The dissolve is a composition act, not a
        # deletion: the finished record stands whole in
        # the workers table, and its open version
        # stands in the history twin.
        row = db.execute(
            "SELECT name, standing FROM workers WHERE id = %s",
            (done,)).fetchone()
        self.assertEqual(row, ("gr-done-seat", "finished"))
        versions = db.execute(
            "SELECT standing FROM workers_history WHERE id = %s",
            (done,)).fetchall()
        self.assertEqual(versions, [("open",)])

        # The census still counts the tables whole —
        # it is a count over tables, not the current set.
        census = domainread.read_census(db)
        self.assertEqual(census["workers"]["total"], 5)
        self.assertEqual(census["workers"]["finished"], 1)
        self.assertEqual(census["workers"]["died"], 1)

        # Adoption's form: the read layer re-stood over
        # the standing prepared state (its restated
        # panels dropped and rebuilt by the apply), and
        # the document still draws the current set.
        domainread.apply_read_layer(db)
        refresher2 = self._refresher()
        domainread.refresh_presentation(refresher2.db, ["workers"])
        drawn = domainread.read_state(db)
        self.assertEqual(
            {w["name"] for w in drawn["state"]["workers"]}, current)
        panel = domainread.read_panel(db, "workers")
        self.assertEqual({w["name"] for w in panel}, current)

    def test_read_panel_reads_the_prepared_state(self):
        # The panel binds the prepared state as it stands:
        # built over the empty schema at apply, it reads
        # empty until a refresh prepares the fixtures.
        self.assertEqual(domainread.read_panel(self.db, "figures"), [])
        refresher = self._refresher()
        record = domainread.refresh_presentation(
            refresher.db, ["sanitized_texts"]
        )
        self.assertEqual(record["keys"], ["sanitized_texts"])
        rows = domainread.read_panel(self.db, "figures")
        self.assertEqual(rows, [{"flag": "facepalm", "hits": 2}])
        with self.assertRaises(ValueError):
            domainread.read_panel(self.db, "no-such-panel")
