from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
import unittest


class DomainSchemaPostgres_part3:
    def test_can_claim_derives_through_assignments(self):
        repo = self._repo()
        issue = self._issue(repo)
        claim = (
            "SELECT is_claimed, can_claim FROM issue_claim WHERE issue_id = %s"
        )
        # No assignment relation names the issue's
        # repository: nothing may take it.
        self.assertEqual(
            self.db.execute(claim, (issue,)).fetchone(), (False, False)
        )
        root = self._worker("GameRight desk")
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id)"
            " VALUES (%s, 'GameRight', %s)",
            (root, repo),
        )
        self.assertEqual(
            self.db.execute(claim, (issue,)).fetchone(), (False, True)
        )
        # Claimed, it derives claimed and unclaimable.
        seat = self._worker("seat-a", parent=root)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = now()"
            " WHERE id = %s",
            (seat, issue),
        )
        self.assertEqual(
            self.db.execute(claim, (issue,)).fetchone(), (True, False)
        )
        # Blocked, it is unclaimable even standing open
        # and unclaimed.
        other = self._issue(repo, number=1765)
        self.db.execute(
            "UPDATE issues SET blocked_by = %s WHERE id = %s",
            (issue, other),
        )
        self.assertEqual(
            self.db.execute(claim, (other,)).fetchone(), (False, False)
        )
        # Posture-labelled, it stands outside the draw
        # (issues #1603/#1607): commissioned-form work
        # the assignment act never seats, however the
        # relation names its repository.
        for number, label in ((1603, "audit"), (1607, "blind")):
            posture = self._issue(repo, number=number)
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label) VALUES (%s, %s)",
                (posture, label),
            )
            self.assertEqual(
                self.db.execute(claim, (posture,)).fetchone(), (False, False)
            )

    def test_queue_checks_carry_the_rules(self):
        import psycopg

        insert = "INSERT INTO resource_queue (queue, state) VALUES ('gpu', %s)"
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(insert, ("finished",))
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(insert, ("failed",))
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind) VALUES ('gpu', 'job')"
            " RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "UPDATE resource_queue SET state = 'started', started_at = now()"
            " WHERE id = %s",
            (entry,),
        )
        self.db.execute(
            "UPDATE resource_queue SET state = 'finished', finished_at = now()"
            " WHERE id = %s",
            (entry,),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM resource_queue WHERE id = %s", (entry,)
            ).fetchone()[0],
            "finished",
        )

    def test_work_record_names_exactly_one_item_and_closes_whole(self):
        import psycopg

        seat = self._worker()
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "INSERT INTO work_records (worker_id) VALUES (%s)",
                    (seat,),
                )
        repo = self._repo()
        issue = self._issue(repo)
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', 'signal.system') RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        # A close stamps its moment and its outcome
        # together, or neither.
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "UPDATE work_records SET finished_at = now()"
                    " WHERE id = %s",
                    (job,),
                )
        self.db.execute(
            "UPDATE work_records SET finished_at = now(), outcome = 'landed',"
            " proof = 'PR #1801' WHERE id = %s",
            (job,),
        )

    def test_worktree_and_job_name_each_other(self):
        repo = self._repo()
        issue = self._issue(repo)
        seat = self._worker()
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, worker_id, issue_id)"
            " VALUES ('gpu', %s, %s) RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id, preparation)"
            " VALUES ('wt-1', '/tmp/wt-1', %s, 'clean tree at the base')"
            " RETURNING id",
            (repo,),
        ).fetchone()[0]
        job = self.db.execute(
            "INSERT INTO work_records"
            " (worker_id, issue_id, resource_queue_id, worktree_queue_id)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (seat, issue, entry, tree),
        ).fetchone()[0]
        self.db.execute(
            "UPDATE worktree_queue SET state = 'taken', taken_at = now(),"
            " job_id = %s WHERE id = %s",
            (job, tree),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT job_id FROM worktree_queue WHERE id = %s", (tree,)
            ).fetchone()[0],
            job,
        )

    def test_figure_flags_stand_in_the_closed_set(self):
        import psycopg

        self.db.execute(
            "INSERT INTO sanitized_texts (source_ref, body, flags)"
            " VALUES ('entry-1', 'the condensed line', ARRAY['facepalm'])"
        )
        with self.assertRaises(psycopg.errors.CheckViolation):
            with self.db.transaction():
                self.db.execute(
                    "INSERT INTO sanitized_texts (source_ref, body, flags)"
                    " VALUES ('entry-2', 'x', ARRAY['unlisted'])"
                )
        count = self.db.execute(
            "SELECT count(*) FROM sanitized_texts"
            " WHERE 'facepalm' = ANY(flags)"
        ).fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
