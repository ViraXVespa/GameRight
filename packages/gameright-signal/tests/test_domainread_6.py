from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadPostgres_part5:
    def test_finished_workers_dissolve_out_of_the_current_set(self):
        # GR #1843: the current set carries the
        # standing-open alone. The fixtures stand a
        # desk and an open seat; this specimen adds a
        # seat that finishes, a seat that dies under the
        # launcher, and a seat parked on the relay, and
        # claims the fixture issue under the finished
        # seat — the stale-claim form, whose holder's
        # desk the issue's own member states.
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

        # The workers panel reads the current set
        # live, whole: the finished stands nowhere in
        # it, the died and the parked stand with their
        # rows' own facts.
        panel = domainread.read_panel(db, "workers")
        self.assertEqual({w["name"] for w in panel}, current)
        by_name = {w["name"]: w for w in panel}
        self.assertEqual(by_name["gr-died-seat"]["exit_state"],
                         "exit code 3")
        self.assertTrue(by_name["gr-parked-seat"]["direction_requested"])
        # The page's workers member is the scene: the
        # current set's standing-open subset — the
        # died seat stands in the panel and nowhere
        # in the scene.
        drawn = domainread.read_page_state(db)
        scene = {w["name"] for w in drawn["state"]["workers"]}
        self.assertEqual(
            scene,
            {"GameRight", "gr-1767-read-seat", "gr-parked-seat"})
        self.assertLess(scene, current)

        # The claimed item states its finished holder's
        # desk on its own member, in the plain view and
        # in the page read alike.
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
        # the standing layer (its views dropped and
        # rebuilt by the apply where a build reshapes
        # them), and the reads still draw the current
        # set whole.
        domainread.apply_read_layer(db)
        drawn = domainread.read_page_state(db)
        self.assertEqual(
            {w["name"] for w in drawn["state"]["workers"]}, scene)
        panel = domainread.read_panel(db, "workers")
        self.assertEqual({w["name"] for w in panel}, current)

    def test_read_panel_reads_its_view_live(self):
        # A panel IS its standing view, read at the
        # asking (Step 6e): the fixtures stand in it
        # with no act between their writing and the
        # read, and a write stands in the next read.
        rows = domainread.read_panel(self.db, "figures")
        self.assertEqual(rows, [{"flag": "facepalm", "hits": 2}])
        self.db.execute(
            "INSERT INTO sanitized_texts (source_ref, body, flags)"
            " VALUES ('e4', 'four', '{facepalm}')")
        self.db.commit()
        rows = domainread.read_panel(self.db, "figures")
        self.assertEqual(rows, [{"flag": "facepalm", "hits": 3}])
        with self.assertRaises(ValueError):
            domainread.read_panel(self.db, "no-such-panel")
