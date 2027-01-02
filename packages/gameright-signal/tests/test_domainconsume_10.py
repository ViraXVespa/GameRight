from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
import os
import unittest
from gameright.signal import domainconsume, domainread, domainschema, domainwake


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class WakeDisposalPostgresTests(unittest.TestCase):
    """GR #2179's specimens: the disposal consumer
    ends a wake no-act where the layer observes its
    ground as passed, and leaves every other row
    exactly as it stands — against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_consume_test10"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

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
        self.db.commit()
        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.WakeDisposalConsumer(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    # -- seeding --

    def _issue(self, number, *, state="open", claimed_by=None,
               blocked_by=None):
        row = self.db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " state, claimed_by, claimed_at, blocked_by)"
            " VALUES (%s, %s, %s, %s, %s,"
            " CASE WHEN %s::bigint IS NULL THEN NULL ELSE now() END,"
            " %s)"
            " RETURNING id",
            (self.repo, number, f"issue {number}", state,
             claimed_by, claimed_by, blocked_by),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _label(self, issue_id, label):
        self.db.execute(
            "INSERT INTO issue_labels (issue_id, label)"
            " VALUES (%s, %s)", (issue_id, label))
        self.db.commit()

    def _pr(self, number, *, state="open"):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state) VALUES (%s, %s, %s, %s) RETURNING id",
            (self.repo, number, f"PR {number}", state),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _worker(self, name, *, standing="open", parent_id=None,
                kind="seat"):
        row = self.db.execute(
            "INSERT INTO workers (name, kind, standing, parent_id)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (name, kind, standing, parent_id),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _wake(self, kind, subject, **kw):
        refs = kw.pop("refs", None)
        wake_id = domainwake.record_wake(
            self.db, kind, subject, refs=refs, **kw)
        # record_wake fires nothing itself: the write
        # side fires the wake channel's notice inside
        # its own transaction, as every standing
        # caller does — the seeding fires it in the
        # same form, so a seeded wake stands as a
        # real wake stands, notice and all.
        self.db.execute(
            "SELECT pg_notify(%s, %s)",
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, subject)))
        self.db.execute(
            "UPDATE wake_entries SET entered_at ="
            " clock_timestamp() - interval '2 hours'"
            " WHERE id = %s", (wake_id,))
        self.db.commit()
        return wake_id

    def _row(self, wake_id):
        return self.db.execute(
            "SELECT disposition, disposition_reason"
            " FROM wake_entries WHERE id = %s",
            (wake_id,)).fetchone()

    def _cycle(self):
        return self.consumer._act([], [])

    # -- blocker-card, label-entry form (the standing
    # population's rows, entered before GR #3187;
    # their currency is still judged on the labels
    # they entered carrying, until GR #3189 retires
    # the form) --

    def test_a_label_entry_on_a_closed_card_disposes(self):
        card = self._issue(101, state="closed")
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues labeled",
                  "entered_by": ["priority:high"]})
        result = self._cycle()
        self.assertEqual(len(result.disposed), 1)
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands closed", reason)

    def test_a_label_entry_still_carried_stands(self):
        card = self._issue(102)
        self._label(card, "priority:high")
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues labeled",
                  "entered_by": ["priority:high"]})
        result = self._cycle()
        self.assertEqual(result.disposed, [])
        self.assertEqual(self._row(wake), (None, ""))

    def test_a_cycle_that_disposes_nothing_leaves_no_transaction(self):
        # The standing holder's specimen (GR #2210, the
        # second diagnosis): a cycle whose every ground
        # still stands disposes nothing — and must
        # leave the acting connection with no
        # transaction open. The form this cures read
        # the whole layer and held the read's
        # transaction, share locks and all, across the
        # consumer's wait for the next wake — the
        # session the schema adoption waited behind
        # past every bound. The cycle here runs the
        # framework's own path (a real notice, gathered
        # and run), not the bare act.
        import psycopg
        from psycopg.pq import TransactionStatus

        card = self._issue(190)
        self._label(card, "priority:high")
        self.consumer.listen()
        self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues labeled",
                  "entered_by": ["priority:high"]})
        gathered = self.consumer.poll(timeout=5.0)
        self.assertTrue(gathered)
        result = self.consumer.run_pending()
        self.assertIsNotNone(result)
        self.assertEqual(result.disposed, [])
        self.assertEqual(result.standing, 1)
        self.assertEqual(
            self.db.info.transaction_status,
            TransactionStatus.IDLE)

    def test_a_label_entry_left_the_class_disposes(self):
        card = self._issue(103)
        self._label(card, "priority:medium")
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues labeled",
                  "entered_by": ["priority:high"]})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("no longer carries", reason)

    def test_a_label_entry_since_claimed_disposes(self):
        holder = self._worker("gr-holder")
        card = self._issue(104, claimed_by=holder)
        self._label(card, "priority:high")
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues opened",
                  "entered_by": ["priority:high"]})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands claimed by gr-holder", reason)

    # -- blocker-card, field-entry form (GR #3187) --

    def _field(self, issue, value, field="Priority"):
        self.db.execute(
            "INSERT INTO issue_field_values"
            " (issue_id, field, value) VALUES (%s, %s, %s)",
            (issue, field, value))
        self.db.commit()

    def test_a_field_entry_still_standing_stands(self):
        card = self._issue(107)
        self._field(card, "high")
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues field_added",
                  "field": "Priority",
                  "entered_by": ["high"]})
        result = self._cycle()
        self.assertEqual(result.disposed, [])
        self.assertEqual(self._row(wake), (None, ""))

    def test_a_field_entry_left_the_class_disposes(self):
        card = self._issue(108)
        self._field(card, "medium")
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues field_added",
                  "field": "Priority",
                  "entered_by": ["high"]})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("no longer stands at high", reason)
        self.assertIn("Priority field", reason)

    def test_a_field_entry_cleared_disposes(self):
        card = self._issue(109)
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card entered",
            issue_id=card,
            refs={"surface": "github issues field_added",
                  "field": "Priority",
                  "entered_by": ["critical"]})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("no longer stands at critical", reason)

    # -- blocker-card, blocked-by form --

    def test_a_blocked_by_whose_blocker_closed_disposes(self):
        blocker = self._issue(105, state="closed")
        card = self._issue(106, blocked_by=blocker)
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card blocked",
            issue_id=card,
            refs={"surface":
                  "github issue_dependencies blocked_by_added",
                  "blocked_by_repo": "ViraXVespa/GameRight",
                  "blocked_by_number": 105})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands closed", reason)

    def test_a_blocked_by_whose_blocker_stands_open_waits(self):
        blocker = self._issue(107)
        card = self._issue(108, blocked_by=blocker)
        wake = self._wake(
            domainwake.KIND_BLOCKER_CARD, "card blocked",
            issue_id=card,
            refs={"surface":
                  "github issue_dependencies blocked_by_added",
                  "blocked_by_repo": "ViraXVespa/GameRight",
                  "blocked_by_number": 107})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))

    # -- outside-pr --

    def test_an_outside_pr_since_merged_disposes(self):
        pr = self._pr(109, state="merged")
        wake = self._wake(
            domainwake.KIND_OUTSIDE_PR, "pr opened",
            pull_request_id=pr, refs={"surface": "github"})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands merged", reason)

    def test_an_outside_pr_still_open_stands(self):
        pr = self._pr(110)
        wake = self._wake(
            domainwake.KIND_OUTSIDE_PR, "pr opened",
            pull_request_id=pr, refs={"surface": "github"})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))

    # -- the cycle's transaction discipline (GR #2240) --

    def test_a_disposing_cycle_commits_as_one_act(self):
        import psycopg
        from psycopg.pq import TransactionStatus

        pr = self._pr(112, state="merged")
        wake = self._wake(
            domainwake.KIND_OUTSIDE_PR, "pr opened",
            pull_request_id=pr, refs={"surface": "github"})
        self._cycle()
        self.assertEqual(
            self.db.info.transaction_status,
            TransactionStatus.IDLE)
        other = psycopg.connect(self.dsn)
        self.addCleanup(other.close)
        row = other.execute(
            "SELECT disposition FROM wake_entries"
            " WHERE id = %s", (wake,)).fetchone()
        self.assertEqual(row[0], "no-act")

    # -- worker-stopped --

    def test_a_flag_stop_since_cleared_disposes(self):
        worker = self._worker("gr-stopped")
        stop = self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act,"
            " tree, stopped_at, cleared_at) VALUES (%s,"
            " 'review-checkpoint', 'the act', 'tree', now(),"
            " now()) RETURNING id", (worker,)).fetchone()[0]
        self.db.commit()
        wake = self._wake(
            domainwake.KIND_WORKER_STOPPED, "worker stopped",
            worker_id=worker,
            refs={"form": "flag-stop", "flag_stop_id": stop})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands cleared", reason)

    def test_a_flag_clearance_disposes_once_its_seat_resumes(self):
        # The managed hold's release (GR #2245): the
        # clearance's wake stands while its seat shows
        # no act since the clearance, and disposes once
        # an observed act stands after it — the hold
        # released on the layer's own record.
        worker = self._worker("gr-held")
        stop = self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act,"
            " tree, stopped_at, cleared_at, clearance) VALUES"
            " (%s, 'approval', 'the act', 'tree',"
            " now() - interval '2 hours',"
            " now() - interval '1 hour', 'author-word')"
            " RETURNING id", (worker,)).fetchone()[0]
        self.db.commit()
        wake = self._wake(
            domainwake.KIND_WORKER_STOPPED, "worker cleared",
            worker_id=worker,
            refs={"form": "flag-clearance",
                  "clearance": "author-word",
                  "flag_stop_id": stop})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key) VALUES"
            " ('gr-held', 'started', '', now(), 'held:resume')")
        self.db.commit()
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands released", reason)

    def test_a_flag_stop_uncleared_with_its_worker_open_stands(self):
        worker = self._worker("gr-stopped")
        stop = self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act,"
            " tree, stopped_at) VALUES (%s,"
            " 'review-checkpoint', 'the act', 'tree', now())"
            " RETURNING id", (worker,)).fetchone()[0]
        self.db.commit()
        wake = self._wake(
            domainwake.KIND_WORKER_STOPPED, "worker stopped",
            worker_id=worker,
            refs={"form": "flag-stop", "flag_stop_id": stop})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))

    def test_a_death_whose_worker_finished_disposes(self):
        worker = self._worker("gr-died", standing="finished")
        wake = self._wake(
            domainwake.KIND_WORKER_STOPPED, "worker died",
            worker_id=worker,
            refs={"form": "launcher", "exit_state": "lost"})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands finished", reason)

    def test_a_relay_entry_since_answered_disposes(self):
        asker = self._worker("gr-asker")
        target = self._worker("gr-target")
        entry = self.db.execute(
            "INSERT INTO relay_entries (from_worker_id,"
            " target_worker_id, message, answer, answered_by,"
            " answered_at) VALUES (%s, %s, 'a question',"
            " 'an answer', %s, now()) RETURNING id",
            (asker, target, target)).fetchone()[0]
        self.db.commit()
        wake = self._wake(
            domainwake.KIND_WORKER_STOPPED, "worker asking",
            worker_id=asker, relay_id=entry,
            refs={"form": "relay", "target": "gr-target"})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands answered", reason)

    # -- seat-unrefilled: retired as a wake class
    # (the routing re-derivation, GR #2165) — its
    # rows leave by the route change, never by this
    # consumer's disposal, however filled the desk
    # stands.

    def test_an_unrefilled_seat_row_is_never_the_consumers(self):
        root = self._worker("GameRight", kind="desk")
        freed = self._worker("gr-freed", standing="finished",
                             parent_id=root)
        wake = self._wake(
            domainwake.KIND_SEAT_UNREFILLED, "seat unfilled",
            worker_id=freed,
            refs={"freed_worker": "gr-freed", "reason": "no-seat"})
        self._worker("gr-next", parent_id=root)
        result = self._cycle()
        self.assertEqual(result.disposed, [])
        self.assertEqual(self._row(wake), (None, ""))

    # -- standing-condition --

    def test_a_condition_instance_no_longer_standing_disposes(self):
        pr = self._pr(111)
        old = self._wake(
            domainwake.KIND_OUTSIDE_PR, "pr opened",
            pull_request_id=pr, refs={"surface": "github"})
        seen = self._wake(
            domainwake.KIND_STANDING_CONDITION, "old wake",
            refs={"condition": "wake-undisposed",
                  "table": "wake_entries", "row_id": old})
        self._cycle()
        # The instance stands (the old wake is undisposed
        # and aged): the condition's wake waits with it.
        self.assertEqual(self._row(seen), (None, ""))
        domainwake.dispose_wake(self.db, old, "acted")
        self._cycle()
        disposition, reason = self._row(seen)
        self.assertEqual(disposition, "no-act")
        self.assertIn("no longer stands", reason)

    def test_a_stale_course_wake_is_never_the_consumers(self):
        pr = self._pr(112)
        wake = self._wake(
            domainwake.KIND_STANDING_CONDITION, "stale pr",
            pull_request_id=pr,
            refs={"condition": "stale-course",
                  "table": "pull_requests", "row_id": pr})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))

    # -- claim-refused: retired as a wake class
    # (the routing re-derivation, GR #2165) — the
    # refusal record stands as a record; its rows
    # leave by the route change, never by disposal.

    def test_a_refusal_row_is_never_the_consumers(self):
        first = self._worker("gr-first")
        second = self._worker("gr-second")
        card = self._issue(113, claimed_by=first)
        wake = self._wake(
            domainwake.KIND_CLAIM_REFUSED, "claim refused",
            issue_id=card,
            refs={"holder": "gr-second",
                  "standing_holder": "gr-first",
                  "judgment": "take-held-by-another"})
        self.db.execute(
            "UPDATE issues SET claimed_by = %s WHERE id = %s",
            (second, card))
        self.db.commit()
        result = self._cycle()
        self.assertEqual(result.disposed, [])
        self.assertEqual(self._row(wake), (None, ""))

    # -- grouping-discharged --

    def test_a_discharge_whose_umbrella_closed_disposes(self):
        umbrella = self._issue(115, state="closed")
        wake = self._wake(
            domainwake.KIND_GROUPING_DISCHARGED, "discharged",
            issue_id=umbrella, refs={"repo": REPO, "number": 115})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("no draw can take it", reason)

    def test_a_discharge_whose_umbrella_stands_open_waits(self):
        umbrella = self._issue(116)
        wake = self._wake(
            domainwake.KIND_GROUPING_DISCHARGED, "discharged",
            issue_id=umbrella, refs={"repo": REPO, "number": 116})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))

    # -- principal-comment --

    def test_a_principal_comment_on_a_closed_card_disposes(self):
        card = self._issue(117, state="closed")
        wake = self._wake(
            domainwake.KIND_PRINCIPAL_COMMENT, "comment landed",
            issue_id=card, refs={"comment_id": 42})
        self._cycle()
        disposition, reason = self._row(wake)
        self.assertEqual(disposition, "no-act")
        self.assertIn("stands closed", reason)

    def test_a_principal_comment_on_an_open_card_stands(self):
        card = self._issue(118)
        wake = self._wake(
            domainwake.KIND_PRINCIPAL_COMMENT, "comment landed",
            issue_id=card, refs={"comment_id": 43})
        self._cycle()
        self.assertEqual(self._row(wake), (None, ""))

    # -- the interleaving --

    def test_a_row_ended_by_a_consuming_act_mid_cycle_stands(self):
        pr = self._pr(119, state="merged")
        wake = self._wake(
            domainwake.KIND_OUTSIDE_PR, "pr opened",
            pull_request_id=pr, refs={"surface": "github"})
        # The interleave stands on the seam the cycle
        # disposes through: since GR #2240 the cycle is
        # one transaction and disposes in-transaction,
        # so the consuming act ends the row inside that
        # transaction, ahead of the consumer's own
        # disposition write judging it.
        real = domainwake.dispose_wake_in

        def interleave(db, wake_id, disposition, *, reason=""):
            if wake_id == wake:
                real(db, wake_id, "acted")
            return real(db, wake_id, disposition, reason=reason)

        domainwake.dispose_wake_in = interleave
        try:
            result = self._cycle()
        finally:
            domainwake.dispose_wake_in = real
        self.assertEqual(result.disposed, [])
        self.assertEqual(result.already_ended, 1)
        disposition, _reason = self._row(wake)
        self.assertEqual(disposition, "acted")


if __name__ == "__main__":
    unittest.main()
