from __future__ import annotations
from domainassignkit import *  # noqa: F401,F403
import threading
from gameright.signal import domainassign, domainschema  # noqa: E402


class DomainAssignPostgres_part2:
    def test_the_gate_named_and_missing_gates_the_claim(self):
        _root, seat, _repo, issue, _tree = self._desk()
        # A named queue with no entry standing queued:
        # no seating.
        self.assertIsNone(
            domainassign.assign_next(self.db, seat, queue="heavy-cpu")
        )
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind)"
            " VALUES ('heavy-cpu', 'seat') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        got = domainassign.assign_next(self.db, seat, queue="heavy-cpu")
        self.assertIsNotNone(got)
        self.assertEqual(got.resource_queue_id, entry)
        self.assertEqual(
            self.db.execute(
                "SELECT state, worker_id, issue_id"
                " FROM resource_queue WHERE id = %s",
                (entry,),
            ).fetchone(),
            ("started", seat, issue),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT resource_queue_id FROM work_records WHERE id = %s",
                (got.job_id,),
            ).fetchone()[0],
            entry,
        )

    def test_two_concurrent_seatings_yield_one_claim_and_one_job(self):
        import psycopg

        root = self._worker("GameRight desk")
        seat_a = self._worker("seat-a", parent=root)
        seat_b = self._worker("seat-b", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        issue = self._issue(repo, 1766)
        self._tree(repo, "wt-1")
        self._tree(repo, "wt-2")
        self.db.commit()

        barrier = threading.Barrier(2)
        results: dict = {}
        errors: dict = {}

        def seat(name, worker):
            db = psycopg.connect(self.dsn)
            try:
                barrier.wait(timeout=30)
                results[name] = domainassign.assign_next(db, worker)
            except Exception as exc:  # the failure is the record
                errors[name] = exc
            finally:
                db.close()

        threads = [
            threading.Thread(target=seat, args=("a", seat_a)),
            threading.Thread(target=seat, args=("b", seat_b)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        self.assertEqual(errors, {})
        landed = [r for r in results.values() if r is not None]
        self.assertEqual(len(landed), 1)
        self.assertEqual(landed[0].issue_id, issue)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM work_records WHERE issue_id = %s",
                (issue,),
            ).fetchone()[0],
            1,
        )
        holder = self.db.execute(
            "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
        ).fetchone()[0]
        self.assertEqual(holder, landed[0].worker_id)

    def test_a_take_against_a_live_hold_changes_zero_rows(self):
        _root, seat, _repo, issue, _tree = self._desk()
        got = domainassign.assign_next(self.db, seat)
        self.assertIsNotNone(got)
        # The never-displace rule in its raw form: the
        # settled take against the standing hold.
        changed = self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = clock_timestamp()"
            " WHERE id = %s AND claimed_by IS NULL",
            (seat, issue),
        ).rowcount
        self.assertEqual(changed, 0)
        self.db.rollback()

    def test_seat_cap_is_the_assignments_tables_limit(self):
        root = self._worker("GameRight desk")
        seat_a = self._worker("seat-a", parent=root)
        seat_b = self._worker("seat-b", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo, cap=1)
        first = self._issue(repo, 1766)
        second = self._issue(repo, 1767)
        self._tree(repo, "wt-1")
        self._tree(repo, "wt-2")
        self.db.commit()
        got = domainassign.assign_next(self.db, seat_a)
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, first)
        # The desk's one seat stands filled: the second
        # seating takes nothing, though an issue and a
        # tree both stand ready.
        self.assertIsNone(domainassign.assign_next(self.db, seat_b))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (second,)
            ).fetchone()[0],
            None,
        )
        # A cap on another desk's entry does not bind
        # this desk, and this desk's cap does not bind
        # the other.
        other_root = self._worker("DepthDriver desk")
        other_seat = self._worker("seat-c", parent=other_root)
        self._assign_entry(other_root, name="DepthDriver", repo=repo)
        self.db.commit()
        got = domainassign.assign_next(self.db, other_seat)
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, second)

    def test_bound_repos_and_doors_scope_the_relation(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        other = self._repo("DepthDriver")
        # The entry binds another repository and another
        # door: it admits neither this repo nor this door.
        self._assign_entry(root, repo=other, door="signal.ingress")
        issue = self._issue(repo, 1766)
        self._tree(repo)
        self.db.commit()
        self.assertIsNone(
            domainassign.assign_next(self.db, seat, door="signal.claims")
        )
        # The door matches now, the repository still
        # does not.
        self.assertIsNone(
            domainassign.assign_next(self.db, seat, door="signal.ingress")
        )
        # An entry binding this repository at the asked
        # door admits it.
        self._assign_entry(root, repo=repo, door="signal.claims")
        self.db.commit()
        got = domainassign.assign_next(self.db, seat, door="signal.claims")
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, issue)

    def test_past_holders_are_the_history_twins_record(self):
        _root, seat, _repo, issue, _tree = self._desk()
        got = domainassign.assign_next(self.db, seat)
        self.assertIsNotNone(got)
        # Release is a claim-column movement like any
        # other: it closes the holding version into the
        # twin in its own transaction.
        self.db.execute(
            "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
            " WHERE id = %s",
            (issue,),
        )
        self.db.commit()
        holders = self.db.execute(
            "SELECT claimed_by FROM issues_history"
            " WHERE id = %s AND claimed_by IS NOT NULL",
            (issue,),
        ).fetchall()
        self.assertEqual([row[0] for row in holders], [seat])
        # And no claims table stands to consult instead.
        tables = {
            row[0]
            for row in self.db.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertNotIn("claims", tables)
        self.assertNotIn("typed_claims", tables)

    def test_refusals_name_themselves(self):
        with self.assertRaises(domainassign.AssignmentRefusal):
            domainassign.assign_next(self.db, 999_999)
        self.db.rollback()
        done = self._worker("gone")
        self.db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (done,),
        )
        self.db.commit()
        with self.assertRaises(domainassign.AssignmentRefusal):
            domainassign.assign_next(self.db, done)
        self.db.rollback()
