from __future__ import annotations
from domainwakekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainwakekit import DESK, REPO, SEAT, _field, _issue, _payload, _pr


class DomainWakePostgres_part2:
    def test_a_seats_opening_lands_no_row(self):
        self.writer.github_webhook(
            "pull_request", _payload(
                "opened",
                pull_request=_pr(branch="seat/1855-wake-surface")))
        self.assertEqual(self._wakes(), [])

    def test_a_relay_ask_lands_its_row(self):
        desk, seat = self._seed_desk_and_seat()
        relay = domainrelay.RelayWriter(self.db)
        entry = relay.ask(SEAT, DESK, "the door names no job I hold")
        rows = self._wakes("worker-stopped")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][4], seat)
        self.assertEqual(rows[0][5], entry.id)
        self.assertEqual(rows[0][6]["form"], "relay")
        # A re-attach writes no second row, as it
        # writes no second entry.
        relay.ask(SEAT, DESK, "the door names no job I hold")
        self.assertEqual(len(self._wakes("worker-stopped")), 1)

    def test_a_death_lands_its_row(self):
        self.writer.worker_exit(
            SEAT, died=True, exit_state="exit code 3", at=3000.0)
        rows = self._wakes("worker-stopped")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], f"{SEAT} stands died (exit code 3)")
        self.assertEqual(rows[0][6]["form"], "launcher")

    def test_a_flag_stop_lands_its_row(self):
        from gameright.signal.envelope import make_event

        event = make_event(
            "worker.flag_stopped", worker=SEAT,
            sub_contact=DESK, occurred_at=1500.0, observed_at=1500.0,
            provenance="observed",
            source_key="test:worker.flag_stopped:1500.0",
            source_record={}, ingress="surfacemonitor",
            refs={"issue_ref": "", "parent": "",
                  "species": "approval", "act_blocked": "the push",
                  "tree": "seat/tree"})
        self.writer.worker_event(event)
        rows = self._wakes("worker-stopped")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][6]["species"], "approval")
        self.assertEqual(rows[0][6]["form"], "flag-stop")

    def test_an_unfilled_outcome_lands_no_wake_row(self):
        desk, seat = self._seed_desk_and_seat()
        repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id").fetchone()[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap)"
            " VALUES (%s, 'GameRight', %s, 'signal.system', 2)",
            (desk, repo))
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 1855, 'the wake surface') RETURNING id",
            (repo,)).fetchone()[0]
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', '')",
            (seat, issue))
        self.db.commit()
        consumer = domainconsume.RefillConsumer(
            self._connect(), self._connect())
        consumer.listen()
        self.writer.worker_event({
            "type": "worker.finished", "worker": SEAT,
            "occurred_at": 5000.0, "sub_contact": DESK, "door": "",
            "refs": {"proof_ref": "the landing"}})
        result = None
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                result = consumer.run_pending()
                break
        self.assertIsNotNone(result)
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "no-seat")
        # The unrefilled class stands retired
        # (GR #2184): the outcome's record is the
        # loop's own deliveries row, and no wake row
        # stands on the outcome.
        self.assertEqual(self._wakes("seat-unrefilled"), [])
        self.assertEqual(self._wakes(), [])
        deliveries = self.db.execute(
            "SELECT kind FROM deliveries WHERE kind = 'seat.unfilled'"
        ).fetchall()
        self.assertEqual(len(deliveries), 1)

    def test_the_notice_fires_at_the_writes_commit(self):
        listener = domainwake.WakeListener(self._connect())
        listener.listen()
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("task:signal",))))
        self.assertEqual(listener.poll(timeout=0.3), [])
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(1856)))
        self.writer.github_webhook(
            "issues", _field("field_added", number=1856,
                             value="high"))
        arrived = listener.poll(timeout=5.0)
        self.assertEqual(len(arrived), 1)
        row = arrived[0]
        self.assertEqual(row["kind"], "blocker-card")
        self.assertEqual(
            row["subject"], f"{REPO}#1856 entered carrying priority:high")
        self.assertIsNone(row["disposition"])
        self.assertTrue(row["entered_at"] is not None)

    def test_disposition_ends_the_row(self):
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.writer.github_webhook(
            "issues", _field("field_added", value="high"))
        wake_id = self.db.execute(
            "SELECT id FROM wake_entries").fetchone()[0]
        row = domainwake.dispose_wake(self.db, wake_id, "acted")
        self.assertEqual(row["disposition"], "acted")
        self.assertIsNotNone(row["disposed_at"])
        with self.assertRaises(domainwake.WakeRefusal):
            domainwake.dispose_wake(self.db, wake_id, "acted")

    def test_no_act_names_its_reason_or_is_refused(self):
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.writer.github_webhook(
            "issues", _field("field_added", value="high"))
        wake_id = self.db.execute(
            "SELECT id FROM wake_entries").fetchone()[0]
        with self.assertRaises(domainwake.WakeRefusal):
            domainwake.dispose_wake(self.db, wake_id, "no-act")
        row = domainwake.dispose_wake(
            self.db, wake_id, "no-act",
            reason="the card stands in Grouping A's own slice")
        self.assertEqual(row["disposition"], "no-act")
        self.assertEqual(
            row["disposition_reason"],
            "the card stands in Grouping A's own slice")

    def test_the_panel_carries_the_rows_at_the_asking(self):
        # Step 6e (GR #2993): the panel IS its
        # standing view (standing_wake_entries), read
        # live at the asking — no refresher stands
        # between the write and the read, and the
        # composed document the second leg read is
        # retired; the panel is the wake set's
        # standing read.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.writer.github_webhook(
            "issues", _field("field_added", value="high"))
        wake_id = self.db.execute(
            "SELECT id FROM wake_entries").fetchone()[0]
        domainwake.dispose_wake(
            self.db, wake_id, "no-act", reason="a specimen")
        panel = domainread.read_panel(self.db, "wake_entries")
        self.assertEqual(len(panel), 1)
        self.assertEqual(panel[0]["kind"], "blocker-card")
        self.assertEqual(panel[0]["issue_ref"], f"{REPO}#1855")
        self.assertEqual(panel[0]["disposition"], "no-act")
        self.assertFalse(panel[0]["open"])
        self.assertEqual(panel[0]["id"], wake_id)
