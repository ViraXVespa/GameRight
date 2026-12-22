"""Claiming at the trigger (GR #1729): the derivation's
rules, and the journal forms that carry them.

The rule specimens judge `claiming.claim_change` and
`claiming.fold_claims` pure: a worker's start on an
issue takes its claim; a second worker's take does not
displace the live hold; a release by a non-holder
changes nothing; the worker lifecycle's closes release;
history's claim events fold under the same rules, their
holder named by worker field, by refs' author, or by
neither (the label form's unnamed hold). The journal
specimens judge the carried forms: the SQLite append
projects the row in its transaction and notifies its
in-process listeners after the commit; a journal whose
projection was never derived primes it from the whole
log at open — the one derivation; the JSONL form folds
on the ask.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import claiming  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402

T0 = 1_000_000.0


def env(kind, at=T0, worker="", issue=1500, author=None,
        repo="GameRight"):
    refs = {}
    if issue:
        refs["issue_ref"] = f"{repo}#{issue}"
    if author:
        refs["author"] = author
    return make_event(
        kind, occurred_at=at, observed_at=at,
        provenance="reported", source_key=f"t:{kind}:{at}:{worker}",
        ingress="test", repo=repo, worker=worker,
        sub_contact="GameRight", refs=refs,
        summary=f"{kind} specimen",
    ).to_dict()


class ClaimChangeRuleTests(unittest.TestCase):
    def test_a_workers_start_takes_the_claim(self):
        change = claiming.claim_change(
            env("worker.started", worker="seat-a"))
        self.assertIsNotNone(change)
        self.assertEqual(change.action, "taken")
        self.assertEqual(
            (change.repo, change.number, change.worker),
            ("GameRight", 1500, "seat-a"),
        )

    def test_a_start_naming_no_issue_effects_nothing(self):
        self.assertIsNone(claiming.claim_change(
            env("worker.started", worker="seat-a", issue=0)))

    def test_a_start_without_a_worker_effects_nothing(self):
        self.assertIsNone(claiming.claim_change(
            env("worker.started", worker="")))

    def test_an_activity_event_effects_nothing(self):
        self.assertIsNone(claiming.claim_change(
            env("worker.activity", worker="seat-a")))

    def test_historys_forms_name_their_holders(self):
        # The act-appended form names the worker in the
        # worker field; the observed comment form in the
        # refs' author; the label form in neither, and
        # its hold stands unnamed.
        by_worker = claiming.claim_change(
            env("claim.taken", worker="seat-a"))
        self.assertEqual(by_worker.worker, "seat-a")
        by_author = claiming.claim_change(
            env("claim.taken", author="ViraXVespa"))
        self.assertEqual(by_author.worker, "ViraXVespa")
        unnamed = claiming.claim_change(env("claim.taken"))
        self.assertIsNotNone(unnamed)
        self.assertEqual(unnamed.worker, "")

    def test_the_fold_holds_the_first_live_hold(self):
        rows = claiming.fold_claims([
            (1, env("worker.started", worker="seat-a")),
            (2, env("worker.started", at=T0 + 1, worker="seat-b")),
        ])
        self.assertEqual([r["worker"] for r in rows], ["seat-a"])

    def test_a_release_by_a_non_holder_changes_nothing(self):
        rows = claiming.fold_claims([
            (1, env("worker.started", worker="seat-a")),
            (2, env("worker.finished", at=T0 + 1, worker="seat-b")),
        ])
        self.assertEqual([r["worker"] for r in rows], ["seat-a"])

    def test_the_lifecycles_closes_release_the_holder(self):
        for kind in ("worker.finished", "worker.departed",
                     "worker.died", "claim.released"):
            rows = claiming.fold_claims([
                (1, env("worker.started", worker="seat-a")),
                (2, env(kind, at=T0 + 1, worker="seat-a")),
            ])
            self.assertEqual(rows, [], kind)

    def test_a_restart_refreshes_ones_own_hold(self):
        rows = claiming.fold_claims([
            (1, env("worker.started", worker="seat-a")),
            (2, env("worker.started", at=T0 + 50, worker="seat-a")),
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["taken_at"], T0 + 50)
        self.assertEqual(rows[0]["taken_seq"], 2)

    def test_the_notice_payload_round_trips(self):
        change = claiming.claim_change(
            env("worker.started", worker="seat-a"))
        notice = claiming.ClaimNotice.from_payload(
            claiming.notice_payload(
                claiming.ClaimChange(**{**change.as_dict(), "seq": 7})))
        self.assertEqual(
            (notice.repo, notice.number, notice.worker,
             notice.action, notice.seq),
            ("GameRight", 1500, "seat-a", "taken", 7),
        )
        self.assertIsNone(claiming.ClaimNotice.from_payload("junk"))


class SqliteJournalClaimTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = SqliteJournal(self.path)

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def _append(self, kind, at, worker, issue=1500):
        self.journal.append(make_event(
            kind, occurred_at=at, observed_at=at,
            provenance="reported",
            source_key=f"j:{kind}:{at}:{worker}",
            ingress="test", repo="GameRight", worker=worker,
            sub_contact="GameRight",
            refs={"issue_ref": f"GameRight#{issue}"} if issue else {},
            summary=f"{kind} specimen",
        ))

    def test_an_append_projects_the_claim_in_its_transaction(self):
        self._append("worker.started", T0, "seat-a")
        rows = self.journal.standing_claims()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["worker"], "seat-a")
        self.assertEqual(rows[0]["number"], 1500)
        self._append("worker.finished", T0 + 10, "seat-a")
        self.assertEqual(self.journal.standing_claims(), [])

    def test_listeners_hear_the_change_after_the_commit(self):
        heard = []
        self.journal.add_claim_listener(heard.append)
        self._append("worker.started", T0, "seat-a")
        self._append("worker.activity", T0 + 1, "seat-a")
        self._append("worker.finished", T0 + 2, "seat-a")
        # The activity append moved no claim and notified
        # nothing; the take and the release each carried
        # their change, with the seq that effected it.
        self.assertEqual(
            [(c.action, c.worker, c.seq) for c in heard],
            [("taken", "seat-a", 1), ("released", "seat-a", 3)],
        )

    def test_the_prime_rederives_the_claims_from_the_log(self):
        self._append("worker.started", T0, "seat-a")
        self._append("worker.started", T0 + 1, "seat-b", issue=1680)
        self.journal.close()
        # Stand the database as a journal the derivation
        # never ran on: its events stand, its projection
        # and prime record do not.
        db = sqlite3.connect(self.path)
        db.execute("DELETE FROM standing_claims")
        db.execute("DELETE FROM standing_prime")
        db.commit()
        db.close()
        self.journal = SqliteJournal(self.path)
        rows = self.journal.standing_claims()
        self.assertEqual(
            [(r["number"], r["worker"]) for r in rows],
            [(1500, "seat-a"), (1680, "seat-b")],
        )


class JsonlJournalClaimTests(unittest.TestCase):
    def test_the_jsonl_form_folds_on_the_ask(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = JsonlJournal(Path(tmp) / "journal.jsonl")
            for kind, at, worker in (
                ("worker.started", T0, "seat-a"),
                ("worker.started", T0 + 1, "seat-b"),
                ("worker.finished", T0 + 2, "seat-a"),
            ):
                journal.append(make_event(
                    kind, occurred_at=at, observed_at=at,
                    provenance="reported",
                    source_key=f"j:{kind}:{at}",
                    ingress="test", repo="GameRight", worker=worker,
                    sub_contact="GameRight",
                    refs={"issue_ref": "GameRight#1500"},
                    summary=f"{kind} specimen",
                ))
            rows = journal.standing_claims()
            # seat-a's hold fell with its finish; seat-b's
            # take never displaced it while it stood, and
            # does not revive after — the fold is the
            # derivation's rules, computed at read time.
            self.assertEqual(rows, [])
            journal.append(make_event(
                "worker.started", occurred_at=T0 + 3,
                observed_at=T0 + 3, provenance="reported",
                source_key="j:worker.started:late",
                ingress="test", repo="GameRight", worker="seat-b",
                sub_contact="GameRight",
                refs={"issue_ref": "GameRight#1500"},
                summary="worker started specimen",
            ))
            rows = journal.standing_claims()
            self.assertEqual([r["worker"] for r in rows], ["seat-b"])


if __name__ == "__main__":
    unittest.main()
