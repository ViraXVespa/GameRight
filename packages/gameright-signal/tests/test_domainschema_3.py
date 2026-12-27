from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
from gameright.signal import domainschema  # noqa: E402


class DomainSchemaPostgres_part2:
    def test_a_standing_schema_gains_the_discharge_wake_kind(self):
        # The carried-forward standing (GR #1890): a
        # wake table stood by the earlier build's form
        # (the four-kind check) gains the discharge kind
        # from the schema act alone, and a second act
        # changes nothing that stands.
        issue = self._issue(self._repo())
        self.db.commit()
        name = self.db.execute(
            "SELECT conname FROM pg_constraint"
            " WHERE conrelid = 'wake_entries'::regclass"
            " AND contype = 'c'"
            " AND pg_get_constraintdef(oid) LIKE '%blocker-card%'"
        ).fetchone()[0]
        self.db.execute(
            f"ALTER TABLE wake_entries DROP CONSTRAINT {name}")
        self.db.execute(
            "ALTER TABLE wake_entries ADD CONSTRAINT"
            " wake_entries_kind_check CHECK (kind IN"
            " ('blocker-card', 'outside-pr', 'worker-stopped',"
            " 'seat-unrefilled'))")
        # The staged state whole (GR #2210): a database
        # stood by the earlier build carries that
        # build's standing record beside its earlier
        # check — the record is struck to the older
        # form with the constraint, the state the
        # migration's ground actually presents. (The
        # diff apply's fast path reads the record: a
        # record naming this build's form is an
        # adoption that already stands, and no
        # production act leaves the two disagreeing.)
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-earlier-build'"
            " WHERE id = 1")
        self.db.commit()
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO wake_entries (kind, subject, issue_id)"
                " VALUES ('grouping-discharged', 'x', %s)", (issue,))
            self.db.commit()
        self.db.rollback()
        domainschema.apply_schema(self.db)
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject, issue_id)"
            " VALUES ('grouping-discharged', 'x', %s)", (issue,))
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM wake_entries"
                " WHERE kind = 'grouping-discharged'"
            ).fetchone()[0],
            1,
        )
        domainschema.apply_schema(self.db)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM wake_entries"
                " WHERE kind = 'grouping-discharged'"
            ).fetchone()[0],
            1,
        )

    def test_parentage_levels_derive_from_the_parent(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        sub = self._worker("sub-1", parent=seat)
        levels = dict(
            self.db.execute("SELECT id, level FROM workers").fetchall()
        )
        self.assertEqual(levels[root], 0)
        self.assertEqual(levels[seat], 1)
        self.assertEqual(levels[sub], 2)
        # Re-parenting re-derives.
        self.db.execute(
            "UPDATE workers SET parent_id = %s WHERE id = %s", (root, sub)
        )
        self.assertEqual(
            self.db.execute(
                "SELECT level FROM workers WHERE id = %s", (sub,)
            ).fetchone()[0],
            1,
        )

    def test_history_twin_closes_on_update_and_delete(self):
        repo = self._repo()
        pr = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number, checks)"
            " VALUES (%s, 1800, '{\"prove\": {\"state\": \"completed\"}}')"
            " RETURNING id",
            (repo,),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE pull_requests SET checks ="
            " '{\"prove\": {\"state\": \"completed\", \"conclusion\": \"success\"}}'"
            " WHERE id = %s",
            (pr,),
        )
        self.db.execute("DELETE FROM pull_requests WHERE id = %s", (pr,))
        history = self.db.execute(
            "SELECT checks, upper(sys_period) IS NOT NULL"
            " FROM pull_requests_history WHERE id = %s"
            " ORDER BY lower(sys_period)",
            (pr,),
        ).fetchall()
        self.assertEqual(len(history), 2)
        # The first closed version is the row as inserted;
        # the second is the row as updated — the past in
        # the change's own order, no replay anywhere.
        self.assertEqual(history[0][0], {"prove": {"state": "completed"}})
        self.assertEqual(
            history[1][0],
            {"prove": {"state": "completed", "conclusion": "success"}},
        )
        self.assertTrue(all(row[1] for row in history))

    def test_state_as_of_is_a_period_query(self):
        worker = self._worker()
        # A moment the first version stood at, taken on
        # the wall clock the periods run on.
        stood_at = self.db.execute("SELECT clock_timestamp()").fetchone()[0]
        self.db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (worker,),
        )
        live = self.db.execute(
            "SELECT standing FROM workers"
            " WHERE id = %s AND sys_period @> clock_timestamp()",
            (worker,),
        ).fetchone()
        self.assertEqual(live[0], "finished")
        # The closed version answers for the moment it
        # stood at, and for no moment before the row
        # existed (the transaction's own start predates
        # the insert, and now() names it).
        covered = self.db.execute(
            "SELECT standing FROM workers_history"
            " WHERE id = %s AND sys_period @> %s",
            (worker, stood_at),
        ).fetchall()
        self.assertEqual([row[0] for row in covered], ["open"])
        before = self.db.execute(
            "SELECT standing FROM workers_history"
            " WHERE id = %s AND sys_period @> now()",
            (worker,),
        ).fetchall()
        self.assertEqual(before, [])

    def test_claim_is_a_slot_and_a_take_never_displaces(self):
        repo = self._repo()
        issue = self._issue(repo)
        seat = self._worker("seat-a")
        other = self._worker("seat-b")
        take = (
            "UPDATE issues SET claimed_by = %s, claimed_at = now()"
            " WHERE id = %s AND claimed_by IS NULL"
        )
        self.assertEqual(self.db.execute(take, (seat, issue)).rowcount, 1)
        # A take against the live hold changes zero rows.
        self.assertEqual(self.db.execute(take, (other, issue)).rowcount, 0)
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            seat,
        )
        # The claim pair stands or falls together.
        import psycopg

        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "UPDATE issues SET claimed_at = NULL WHERE id = %s",
                    (issue,),
                )
        # Release closes the holding version into the
        # twin: the past holder is the twin's record.
        self.db.execute(
            "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
            " WHERE id = %s",
            (issue,),
        )
        holders = self.db.execute(
            "SELECT claimed_by FROM issues_history"
            " WHERE id = %s AND claimed_by IS NOT NULL",
            (issue,),
        ).fetchall()
        self.assertEqual([row[0] for row in holders], [seat])
