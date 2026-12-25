"""The orchestrator's wake surface (GR #1855): the
rows are the record, the NOTIFY is the wake.

The specimens: a staged specimen of each class lands
its wake row in the occasioning write's own
transaction, read back whole — a blocker-class card
at its opening and at the labeling that enters it, a
blocked-by entered against standing work, an outside
opening judged from the delivery's facts, a relay
ask, a death, a flag stop, and the refill loop's
unfilled outcome announced in its own transaction —
and a write outside the classes lands none. The
discharge class (GR #1890) stands in the same form:
a staged grouping's discharge at its blocker's close
and at the relation's removal, each landing its row
naming the grouping in the occasioning write's
transaction, and the negative specimen — a discharge
with no staged grouping behind it — landing none. The wake
itself is proved as the chain's form states it: a
listener standing on the wake channel receives the
notice at the occasioning write's commit, its key
naming the row the listener then reads. A row ends
by its disposition: acted, or no-act with its reason
— a no-act without one refused, a second disposition
refused — and the read layer carries the rows as
they stand, open and disposed alike.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"
DESK = "GameRight"
SEAT = "gr-seat-a"


def _issue(number=1855, title="the wake surface", labels=()):
    return {
        "number": number, "title": title, "state": "open",
        "milestone": {"title": "Signaling"},
        "labels": [{"name": name} for name in labels],
        "html_url": f"https://github.com/{REPO}/issues/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:00:00Z",
        "closed_at": None,
    }


def _payload(action, **kw):
    return {"action": action, "repository": {"full_name": REPO}, **kw}


def _pr(number=1859, branch="grok/1845-db-read", author="ViraXVespa",
        head_repo=REPO):
    return {
        "number": number, "title": "an outside surface's PR",
        "state": "open", "merged": False, "merged_at": None,
        "head": {"sha": "abc1234", "ref": branch,
                 "repo": {"full_name": head_repo}},
        "user": {"login": author}, "draft": False,
        "html_url": f"https://github.com/{REPO}/pull/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:05:00Z",
    }


class DomainWakeShapeTests(unittest.TestCase):
    """The surface's stated forms, no server."""

    def test_payload_is_a_key_not_a_record(self):
        self.assertEqual(
            domainwake.wake_payload(7, f"{REPO}#1855"),
            '{"id":7,"key":"ViraXVespa/GameRight#1855",'
            '"table":"wake_entries"}',
        )

    def test_channel_and_classes_are_the_stated_set(self):
        self.assertEqual(domainwake.WAKE_CHANNEL, "gameright_wake")
        self.assertEqual(
            set(domainwake.KINDS),
            {"blocker-card", "outside-pr", "worker-stopped",
             "seat-unrefilled", "grouping-discharged",
             "standing-condition"},
        )


class DomainWakePostgresTests(unittest.TestCase):
    """The wake surface over a real Postgres server, in
    the domain tests' standing form: the class stands
    only where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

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

        cls._scratch = f"gr_wake_test_{uuid.uuid4().hex[:12]}"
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
        self.writer = domainwrite.DomainWriter(self.db)
        self._extra = []
        self.addCleanup(self._close_extra)

    def _close_extra(self):
        for conn in self._extra:
            conn.close()
        self.db.close()

    def _connect(self):
        import psycopg

        conn = psycopg.connect(self.dsn)
        self._extra.append(conn)
        return conn

    # -- standing reads --

    def _wakes(self, kind=None):
        if kind is None:
            return self.db.execute(
                "SELECT kind, subject, issue_id, pull_request_id,"
                " worker_id, relay_id, refs, disposition"
                " FROM wake_entries ORDER BY id").fetchall()
        return self.db.execute(
            "SELECT kind, subject, issue_id, pull_request_id,"
            " worker_id, relay_id, refs, disposition"
            " FROM wake_entries WHERE kind = %s ORDER BY id",
            (kind,)).fetchall()

    def _count(self, table):
        return self.db.execute(
            f"SELECT count(*) FROM {table}").fetchone()[0]

    def _seed_desk_and_seat(self):
        desk = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES (%s, 'desk')"
            " RETURNING id", (DESK,)).fetchone()[0]
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (SEAT, desk)).fetchone()[0]
        self.db.commit()
        return desk, seat

    # -- class 1: a blocker-class card entered --

    def test_blocker_card_at_its_opening(self):
        writes = self.writer.github_webhook(
            "issues", _payload(
                "opened",
                issue=_issue(labels=("priority:high", "task:signal"))))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        kind, subject, issue_id, pr_id, worker_id, relay_id, refs, disp = rows[0]
        self.assertEqual(subject,
                         f"{REPO}#1855 entered carrying priority:high")
        self.assertIsNotNone(issue_id)
        self.assertIsNone(pr_id)
        self.assertIsNone(worker_id)
        self.assertIsNone(disp)
        self.assertEqual(refs["entered_by"], ["priority:high"])
        self.assertEqual(refs["title"], "the wake surface")

    def test_blocker_card_at_the_labeling_that_enters_it(self):
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.assertEqual(self._wakes(), [])
        writes = self.writer.github_webhook(
            "issues", _payload(
                "labeled",
                label={"name": "priority:critical"},
                issue=_issue(labels=("priority:critical",))))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][7], None)
        self.assertIn("priority:critical", rows[0][1])
        # A later delivery on the standing card — an
        # edit, a comment — enters nothing twice.
        self.writer.github_webhook(
            "issues", _payload(
                "edited",
                issue=_issue(labels=("priority:critical",))))
        self.writer.github_webhook(
            "issue_comment", _payload(
                "created", issue=_issue(labels=("priority:critical",)),
                comment={"id": 1, "body": "a note",
                         "user": {"login": "someone"},
                         "created_at": "2026-12-22T09:00:00Z"}))
        self.assertEqual(len(self._wakes()), 1)

    def test_a_card_outside_the_class_lands_no_row(self):
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("task:signal",))))
        self.assertEqual(self._wakes(), [])

    def test_blocked_by_entered_lands_its_row(self):
        writes = self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(1855),
                blocking_issue=_issue(1700),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0][1],
            f"{REPO}#1855 stands blocked by {REPO}#1700 — entered")
        self.assertEqual(rows[0][6]["blocked_by_number"], 1700)

    # -- class 2: a pull request opened outside the house --

    def test_outside_opening_lands_its_row(self):
        writes = self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=_pr()))
        self.assertIn("wake.outside-pr", writes)
        rows = self._wakes("outside-pr")
        self.assertEqual(len(rows), 1)
        self.assertIsNotNone(rows[0][3])
        self.assertEqual(rows[0][6]["branch"], "grok/1845-db-read")
        self.assertEqual(rows[0][6]["author"], "ViraXVespa")

    def test_a_seats_opening_lands_no_row(self):
        self.writer.github_webhook(
            "pull_request", _payload(
                "opened",
                pull_request=_pr(branch="seat/1855-wake-surface")))
        self.assertEqual(self._wakes(), [])

    # -- class 3: a worker standing stopped --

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

    # -- class 4: a finish whose seat stands unrefilled --

    def test_an_unfilled_outcome_lands_its_row(self):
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
        rows = self._wakes("seat-unrefilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][4], seat)
        self.assertEqual(rows[0][6]["reason"], "no-seat")
        self.assertIn("stands unfilled", rows[0][1])

    # -- the wake itself: the NOTIFY at commit --

    def test_the_notice_fires_at_the_writes_commit(self):
        listener = domainwake.WakeListener(self._connect())
        listener.listen()
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("task:signal",))))
        self.assertEqual(listener.poll(timeout=0.3), [])
        self.writer.github_webhook(
            "issues", _payload(
                "opened",
                issue=_issue(1856, labels=("priority:high",))))
        arrived = listener.poll(timeout=5.0)
        self.assertEqual(len(arrived), 1)
        row = arrived[0]
        self.assertEqual(row["kind"], "blocker-card")
        self.assertEqual(
            row["subject"], f"{REPO}#1856 entered carrying priority:high")
        self.assertIsNone(row["disposition"])
        self.assertTrue(row["entered_at"] is not None)

    # -- the disposition: the row's close --

    def test_disposition_ends_the_row(self):
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("priority:high",))))
        wake_id = self.db.execute(
            "SELECT id FROM wake_entries").fetchone()[0]
        row = domainwake.dispose_wake(self.db, wake_id, "acted")
        self.assertEqual(row["disposition"], "acted")
        self.assertIsNotNone(row["disposed_at"])
        with self.assertRaises(domainwake.WakeRefusal):
            domainwake.dispose_wake(self.db, wake_id, "acted")

    def test_no_act_names_its_reason_or_is_refused(self):
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("priority:high",))))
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

    # -- the read layer carries the rows --

    def test_the_panel_and_the_document_carry_the_rows(self):
        refresh_db = self._connect()
        refresher = domainread.PresentationRefresher(refresh_db)
        refresher.listen()
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("priority:high",))))
        wake_id = self.db.execute(
            "SELECT id FROM wake_entries").fetchone()[0]
        domainwake.dispose_wake(
            self.db, wake_id, "no-act", reason="a specimen")
        refresher.poll(timeout=2.0)
        self.assertIsNotNone(refresher.refresh_pending())
        panel = domainread.read_panel(self.db, "wake_entries")
        self.assertEqual(len(panel), 1)
        self.assertEqual(panel[0]["kind"], "blocker-card")
        self.assertEqual(panel[0]["issue_ref"], f"{REPO}#1855")
        self.assertEqual(panel[0]["disposition"], "no-act")
        self.assertFalse(panel[0]["open"])
        state = domainread.read_state(self.db)
        member = state["state"]["wake_entries"]
        self.assertEqual(len(member), 1)
        self.assertEqual(member[0]["id"], wake_id)

    # -- class 5: a staged grouping's discharge (GR #1890) --

    def _stage_grouping(self, umbrella=1900, member=1901,
                        blocker=1700):
        """A staged grouping on the board's own events:
        an umbrella, its member under it by parentage,
        and the member standing blocked by the blocker
        card."""
        for number in (umbrella, member, blocker):
            self.writer.github_webhook(
                "issues", _payload("opened", issue=_issue(number)))
        self.writer.github_webhook(
            "sub_issues", _payload(
                "parent_issue_added",
                sub_issue=_issue(member), parent_issue=_issue(umbrella),
                sub_issue_id=111, parent_issue_id=333,
                parent_issue_repo={"full_name": REPO}))
        self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(member),
                blocking_issue=_issue(blocker),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))

    def _issue_id(self, number):
        return self.db.execute(
            "SELECT id FROM issues WHERE number = %s",
            (number,)).fetchone()[0]

    def _blocked_by(self, number):
        return self.db.execute(
            "SELECT blocked_by FROM issues WHERE number = %s",
            (number,)).fetchone()[0]

    def test_discharge_lands_on_the_blockers_close(self):
        self._stage_grouping()
        self.assertIsNotNone(self._blocked_by(1901))
        closed = dict(_issue(1700), state="closed",
                      closed_at="2026-12-22T09:00:00Z")
        writes = self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.assertIn("wake.grouping-discharged", writes)
        rows = self._wakes("grouping-discharged")
        self.assertEqual(len(rows), 1)
        kind, subject, issue_id, pr_id, worker_id, relay_id, refs, disp = (
            rows[0])
        # The row names the grouping: its subject is the
        # umbrella, its text the discharged relation.
        self.assertEqual(issue_id, self._issue_id(1900))
        self.assertIsNone(pr_id)
        self.assertIsNone(worker_id)
        self.assertIsNone(disp)
        self.assertIn(f"{REPO}#1900", subject)
        self.assertIn(f"{REPO}#1901", subject)
        self.assertIn(f"{REPO}#1700", subject)
        self.assertEqual(refs["discharged_by"], "blocker-closed")
        self.assertEqual(refs["blocker_issue_id"], self._issue_id(1700))
        self.assertEqual(refs["member_refs"], [f"{REPO}#1901"])
        # The discharge is real in the record: the
        # satisfied relation no longer stands.
        self.assertIsNone(self._blocked_by(1901))
        # The close carried again — a redelivery, an
        # edit on the closed card — discharges nothing
        # twice: the row already stands closed, so no
        # transition stands to occasion a second wake.
        self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.writer.github_webhook(
            "issues", _payload("edited", issue=closed))
        self.assertEqual(len(self._wakes("grouping-discharged")), 1)

    def test_discharge_lands_on_the_relations_removal(self):
        self._stage_grouping()
        writes = self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_removed",
                blocked_issue=_issue(1901),
                blocking_issue=_issue(1700),
                blocking_issue_repo={"full_name": REPO}))
        self.assertIn("wake.grouping-discharged", writes)
        rows = self._wakes("grouping-discharged")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][6]["discharged_by"],
                         "relation-removed")
        self.assertEqual(rows[0][2], self._issue_id(1900))
        self.assertIsNone(self._blocked_by(1901))

    def test_a_discharge_with_no_grouping_lands_no_wake(self):
        # The negative specimen: a loose card blocked
        # by the closing card — no staged grouping
        # behind the discharge, no wake, and the
        # relation stands as it stood (the discharge
        # class is the grouping's).
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1901)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1700)))
        self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(1901),
                blocking_issue=_issue(1700),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))
        closed = dict(_issue(1700), state="closed",
                      closed_at="2026-12-22T09:00:00Z")
        writes = self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.assertNotIn("wake.grouping-discharged", writes)
        self.assertEqual(self._wakes("grouping-discharged"), [])
        self.assertIsNotNone(self._blocked_by(1901))


if __name__ == "__main__":
    unittest.main()
