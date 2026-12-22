"""Claiming and assignment (GR #1766): the assignment
act of the settled SQL design — one atomic call against
the domain schema (GR #1764), proved over a real
Postgres server.

The specimens: two concurrent seatings for one issue
yield exactly one claim and one Job; a seating with no
prepped worktree takes no issue — the acts stand or
fall together, as the transaction they are; a take
against a live hold changes zero rows; can_claim's
per-desk half proves against the assignments table's
limits (seat caps, bound repos as assignment facts);
the claim's movement writes the issue's history twin,
so past holders are the twin's record, and there is no
claims table anywhere to consult instead.
"""

from __future__ import annotations

import os
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainassign, domainschema  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class DomainAssignPostgresTests(unittest.TestCase):
    """The assignment act over a real Postgres server.
    The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    journal tests' standing form."""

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

        cls._scratch = f"gr_assign_test_{uuid.uuid4().hex[:12]}"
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

    def tearDown(self):
        self.db.close()

    # -- small standing fixtures -------------------------

    def _worker(self, name, parent=None):
        return self.db.execute(
            "INSERT INTO workers (name, parent_id) VALUES (%s, %s) RETURNING id",
            (name, parent),
        ).fetchone()[0]

    def _repo(self, name="GameRight"):
        return self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', %s) RETURNING id",
            (name,),
        ).fetchone()[0]

    def _issue(self, repo, number):
        return self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, %s, 'the work') RETURNING id",
            (repo, number),
        ).fetchone()[0]

    def _assign_entry(self, root, name="GameRight", repo=None,
                      door=None, cap=None):
        return self.db.execute(
            "INSERT INTO assignments"
            " (root_worker_id, name, repository_id, door, seat_cap)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (root, name, repo, door, cap),
        ).fetchone()[0]

    def _tree(self, repo, name="wt-1"):
        return self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, preparation)"
            " VALUES (%s, %s, %s, 'clean tree at the base') RETURNING id",
            (name, f"/tmp/{name}", repo),
        ).fetchone()[0]

    def _desk(self, cap=None, door=None, repo_bound=True):
        """A desk root, its seat, one repo, one issue, one
        prepped tree, and the assignments entry naming
        them — the smallest standing world the act seats
        into."""
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(
            root, repo=repo if repo_bound else None, door=door, cap=cap
        )
        issue = self._issue(repo, 1766)
        tree = self._tree(repo)
        self.db.commit()
        return root, seat, repo, issue, tree

    # -- the proofs ---------------------------------------

    def test_the_act_seats_claims_takes_and_opens_the_job(self):
        _root, seat, repo, issue, tree = self._desk()
        got = domainassign.assign_next(self.db, seat, door="signal.claims")
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, issue)
        self.assertEqual(got.worktree_queue_id, tree)
        self.assertIsNone(got.resource_queue_id)
        self.assertEqual(got.desk, "GameRight")
        self.assertEqual(got.door, "signal.claims")
        row = self.db.execute(
            "SELECT claimed_by, claimed_at IS NOT NULL"
            " FROM issues WHERE id = %s",
            (issue,),
        ).fetchone()
        self.assertEqual(row, (seat, True))
        self.assertEqual(
            self.db.execute(
                "SELECT state, job_id FROM worktree_queue WHERE id = %s",
                (tree,),
            ).fetchone(),
            ("taken", got.job_id),
        )
        job = self.db.execute(
            "SELECT worker_id, issue_id, desk, door,"
            " resource_queue_id, worktree_queue_id, finished_at"
            " FROM work_records WHERE id = %s",
            (got.job_id,),
        ).fetchone()
        self.assertEqual(
            job, (seat, issue, "GameRight", "signal.claims", None, tree, None)
        )
        # The claim derives claimed, and nothing else is
        # claimable by this seating act again here.
        self.assertEqual(
            self.db.execute(
                "SELECT is_claimed, can_claim FROM issue_claim"
                " WHERE issue_id = %s",
                (issue,),
            ).fetchone(),
            (True, False),
        )
        self.assertIsNone(domainassign.assign_next(self.db, seat))

    def test_no_prepped_worktree_takes_no_issue(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        issue = self._issue(repo, 1766)
        self.db.commit()
        # The queue stands empty: the seating takes
        # nothing, and the issue stands unclaimed — the
        # acts stand or fall together.
        self.assertIsNone(domainassign.assign_next(self.db, seat))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records").fetchone()[0],
            0,
        )
        # A tree prepped for another repository does not
        # seat this issue either.
        other = self._repo("DepthDriver")
        self._tree(other)
        self.db.commit()
        self.assertIsNone(domainassign.assign_next(self.db, seat))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )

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

    def test_assign_next_in_commits_nothing_itself(self):
        _root, seat, _repo, issue, _tree = self._desk()
        seating = domainassign.assign_next_in(self.db, seat)
        self.assertIsNotNone(seating.assignment)
        self.assertIsNone(seating.leg)
        # The seating stands in this transaction only:
        # the caller's rollback undoes the whole act —
        # claim, tree take, and Job together.
        self.db.rollback()
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records").fetchone()[0],
            0,
        )
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM worktree_queue WHERE repository_id = %s",
                (_repo,),
            ).fetchone()[0],
            "prepped",
        )
        # And the caller's commit stands it, whole.
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.commit()
        self.assertEqual(seating.assignment.issue_id, issue)
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            seat,
        )

    def test_assign_next_in_names_its_legs(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        self.db.commit()
        # No claimable work stands: the no-work leg.
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.rollback()
        self.assertIsNone(seating.assignment)
        self.assertEqual(seating.leg, domainassign.LEG_NO_WORK)
        # Work stands, its preparation does not: the
        # head-unprepared leg, naming the head.
        issue = self._issue(repo, 1766)
        self.db.commit()
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.rollback()
        self.assertEqual(seating.leg, domainassign.LEG_HEAD_UNPREPARED)
        self.assertEqual(seating.head_issue_id, issue)
        self.assertEqual(seating.head_issue_number, 1766)
        self.assertEqual(seating.head_repository_id, repo)
        # The claim the act took on the way stood in the
        # caller's transaction and fell with its rollback.
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s", (issue,)
            ).fetchone()[0],
            None,
        )
        # A tree stands, the named gate does not: the
        # gate-empty leg.
        self._tree(repo)
        self.db.commit()
        seating = domainassign.assign_next_in(
            self.db, seat, queue="heavy-cpu")
        self.db.rollback()
        self.assertEqual(seating.leg, domainassign.LEG_GATE_EMPTY)
        self.assertEqual(seating.head_issue_id, issue)

    def test_assign_next_in_names_the_cap_leg(self):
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
        # The desk's one seat stands filled and a second
        # issue stands claimable with a tree ready: the
        # claim takes nothing, and the leg is the cap —
        # told from no-work by the standing head.
        seating = domainassign.assign_next_in(self.db, seat_b)
        self.db.rollback()
        self.assertIsNone(seating.assignment)
        self.assertEqual(seating.leg, domainassign.LEG_AT_CAP)
        self.assertEqual(seating.head_issue_id, second)

    def test_assign_next_in_names_a_contended_head(self):
        import psycopg

        _root, seat, _repo, issue, _tree = self._desk()
        other = psycopg.connect(self.dsn)
        try:
            other.execute(
                "SELECT id FROM issues WHERE id = %s FOR UPDATE",
                (issue,))
            # The head's row stands locked by another
            # transaction: the claim skips it rather than
            # wait, and the leg names the contention —
            # the work stands and the cap stands open.
            seating = domainassign.assign_next_in(self.db, seat)
            self.db.rollback()
            self.assertIsNone(seating.assignment)
            self.assertEqual(seating.leg, domainassign.LEG_CONTENDED)
            self.assertEqual(seating.head_issue_id, issue)
        finally:
            other.rollback()
            other.close()
        # The lock gone, the same calling seats.
        seating = domainassign.assign_next_in(self.db, seat)
        self.db.rollback()
        self.assertIsNotNone(seating.assignment)

    def _grouping(self, repo, umbrella_number, member_numbers,
                  unready=False):
        """A grouping as the board authors it: an
        umbrella issue and its members standing under
        it by the derived parentage, the umbrella
        carrying triage's unready naming where named."""
        umbrella = self._issue(repo, umbrella_number)
        if unready:
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label)"
                " VALUES (%s, %s)",
                (umbrella, domainassign.GROUPING_UNREADY_LABEL),
            )
        members = []
        for number in member_numbers:
            member = self._issue(repo, number)
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (umbrella, member),
            )
            members.append(member)
        self.db.commit()
        return umbrella, members

    def test_staged_grouping_reads_the_draw_without_taking(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo, cap=5)
        loose = self._issue(repo, 1766)
        self.db.commit()
        # A loose card is not a grouping: the draw
        # reads none standing.
        self.assertIsNone(domainassign.staged_grouping(self.db, seat))
        umbrella, members = self._grouping(repo, 1900, [1901, 1902])
        head = domainassign.staged_grouping(self.db, seat)
        self.assertEqual(head.umbrella_id, umbrella)
        self.assertEqual(head.umbrella_number, 1900)
        self.assertTrue(head.ready)
        self.assertEqual(
            [m.issue_id for m in head.members], members)
        self.assertEqual(
            [m.issue_id for m in head.open_members], members)
        self.assertEqual(head.desk, "GameRight")
        self.assertEqual(head.seat_cap, 5)
        self.assertEqual(head.holds, 0)
        # The read took nothing.
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s",
                (members[0],)
            ).fetchone()[0],
            None,
        )
        # A member standing claimed is a grouping
        # already taken: it leaves the draw, and no
        # grouping stands in its place here.
        holder = self._worker("seat-b", parent=root)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, members[0]),
        )
        self.db.commit()
        self.assertIsNone(domainassign.staged_grouping(self.db, seat))
        self.assertEqual(
            self.db.execute(
                "SELECT claimed_by FROM issues WHERE id = %s",
                (loose,)
            ).fetchone()[0],
            None,
        )

    def test_staged_grouping_reads_readiness_off_the_record(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        umbrella, _members = self._grouping(
            repo, 1910, [1911], unready=True)
        head = domainassign.staged_grouping(self.db, seat)
        self.assertEqual(head.umbrella_id, umbrella)
        self.assertFalse(head.ready)
        # The naming lifted on the board, the grouping
        # stands prepared — the read follows the record.
        self.db.execute(
            "DELETE FROM issue_labels WHERE issue_id = %s",
            (umbrella,))
        self.db.commit()
        head = domainassign.staged_grouping(self.db, seat)
        self.assertTrue(head.ready)

    def test_assign_grouping_in_takes_the_grouping_whole(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        _umbrella, members = self._grouping(repo, 1920, [1921, 1922])
        trees = [self._tree(repo, "wt-1"), self._tree(repo, "wt-2")]
        self.db.commit()
        grouping = domainassign.staged_grouping(self.db, seat)
        seating = domainassign.assign_grouping_in(self.db, seat, grouping)
        self.assertIsNone(seating.leg)
        self.assertEqual(
            [a.issue_id for a in seating.assignments], members)
        # The take stands in this transaction only: the
        # caller's rollback undoes the whole grouping —
        # every claim, tree, and Job together.
        self.db.rollback()
        for member in members:
            self.assertEqual(
                self.db.execute(
                    "SELECT claimed_by FROM issues WHERE id = %s",
                    (member,)
                ).fetchone()[0],
                None,
            )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records")
            .fetchone()[0],
            0,
        )
        # The caller's commit stands it, whole: both
        # claims, both Jobs, both trees named back.
        grouping = domainassign.staged_grouping(self.db, seat)
        seating = domainassign.assign_grouping_in(self.db, seat, grouping)
        self.db.commit()
        self.assertEqual(len(seating.assignments), 2)
        for assignment, member, tree in zip(
                seating.assignments, members, trees):
            self.assertEqual(assignment.issue_id, member)
            self.assertEqual(
                self.db.execute(
                    "SELECT claimed_by FROM issues WHERE id = %s",
                    (member,)
                ).fetchone()[0],
                seat,
            )
            self.assertEqual(
                self.db.execute(
                    "SELECT state, job_id FROM worktree_queue"
                    " WHERE id = %s", (tree,)
                ).fetchone(),
                ("taken", assignment.job_id),
            )

    def test_assign_grouping_in_falls_together_on_a_member_leg(self):
        root = self._worker("GameRight desk")
        seat = self._worker("seat-a", parent=root)
        repo = self._repo()
        self._assign_entry(root, repo=repo)
        _umbrella, members = self._grouping(repo, 1930, [1931, 1932])
        # One tree for two members: the second member's
        # take stands on the head-unprepared leg, and
        # the first member's claim falls with the
        # caller's rollback — the grouping is never
        # seated in part.
        self._tree(repo, "wt-1")
        self.db.commit()
        grouping = domainassign.staged_grouping(self.db, seat)
        seating = domainassign.assign_grouping_in(self.db, seat, grouping)
        self.db.rollback()
        self.assertEqual(seating.assignments, ())
        self.assertEqual(seating.leg, domainassign.LEG_HEAD_UNPREPARED)
        self.assertEqual(seating.member_issue_id, members[1])
        for member in members:
            self.assertEqual(
                self.db.execute(
                    "SELECT claimed_by FROM issues WHERE id = %s",
                    (member,)
                ).fetchone()[0],
                None,
            )
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM work_records")
            .fetchone()[0],
            0,
        )

    def test_the_queue_takes_stand_as_their_own_acts(self):
        repo = self._repo()
        tree = self._tree(repo)
        taken = domainassign.take_worktree_entry(self.db, repo)
        self.assertEqual(taken["id"], tree)
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM worktree_queue WHERE id = %s", (tree,)
            ).fetchone()[0],
            "taken",
        )
        self.assertIsNone(domainassign.take_worktree_entry(self.db, repo))
        entry = self.db.execute(
            "INSERT INTO resource_queue (queue, kind)"
            " VALUES ('gpu', 'job') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        got = domainassign.take_resource_entry(self.db, "gpu")
        self.assertEqual(got["id"], entry)
        self.assertEqual(
            self.db.execute(
                "SELECT state FROM resource_queue WHERE id = %s", (entry,)
            ).fetchone()[0],
            "started",
        )
        self.assertIsNone(domainassign.take_resource_entry(self.db, "gpu"))


if __name__ == "__main__":
    unittest.main()
