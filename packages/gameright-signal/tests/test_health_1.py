from __future__ import annotations
from healthkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import (  # noqa: E402
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    SqliteJournal,
    _chain,
)
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from healthkit import bulk_fill, event


class FrontierTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_advance_is_bounded_and_health_converges(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        for i in range(10):
            journal.append(event(f"a:{i}", 1000.0 + i))
        # Health reports the census and the frontier as it
        # stands. It does not walk the chain (GR #1658).
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, 10)
        self.assertEqual(health.chain_verified_through, 0)
        moved = journal.advance_verification(4)
        self.assertEqual(moved, 4)
        self.assertEqual(journal.health().chain_verified_through, 4)
        self.assertEqual(journal.advance_verification(100), 6)
        health = journal.health()
        self.assertEqual(health.chain_verified_through, 10)
        self.assertGreater(health.chain_verified_at, 0)
        journal.close()

    def test_health_advance_never_exceeds_its_budget(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        total = HEALTH_ADVANCE_BUDGET + 500
        bulk_fill(journal, total)
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, total)
        # The answer itself verifies nothing.
        self.assertEqual(health.chain_verified_through, 0)
        moved = journal.advance_verification(HEALTH_ADVANCE_BUDGET)
        self.assertLessEqual(moved, HEALTH_ADVANCE_BUDGET)
        self.assertEqual(
            journal.health().chain_verified_through, HEALTH_ADVANCE_BUDGET)
        journal.advance_verification(total)
        health = journal.health()
        self.assertEqual(health.chain_verified_through, total)
        journal.close()

    def test_tamper_ahead_of_the_frontier_latches_by_seq(self):
        path = self.tmp_path / "j.db"
        journal = SqliteJournal(path)
        for i in range(6):
            journal.append(event(f"t:{i}", 1000.0 + i))
        row = journal._db.execute(
            "SELECT envelope FROM events WHERE seq = 3").fetchone()
        envelope = json.loads(row[0])
        envelope["summary"] = "tampered"
        journal._db.execute(
            "UPDATE events SET envelope = ? WHERE seq = 3",
            (json.dumps(envelope, sort_keys=True),))
        journal._db.commit()
        journal.close()
        fresh = SqliteJournal(path)
        # Health has not walked, so it has not reached the
        # tamper. The audit and the frontier do.
        health = fresh.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.chain_verified_through, 0)
        self.assertEqual(health.events, 6)
        verdict = fresh.verify()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.first_bad_seq, 3)
        fresh.advance_verification(10)
        health = fresh.health()
        self.assertFalse(health.chain_ok)
        self.assertEqual(health.chain_first_bad_seq, 3)
        self.assertEqual(health.chain_verified_through, 2)
        self.assertFalse(fresh.health().chain_ok)
        fresh.close()

    def test_tamper_behind_the_frontier_is_the_audits_catch(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        for i in range(6):
            journal.append(event(f"t:{i}", 1000.0 + i))
        self.assertEqual(journal.advance_verification(100), 6)
        self.assertEqual(journal.health().chain_verified_through, 6)
        self.assertTrue(journal.health().chain_ok)  # frontier at head
        row = journal._db.execute(
            "SELECT envelope FROM events WHERE seq = 2").fetchone()
        envelope = json.loads(row[0])
        envelope["summary"] = "tampered"
        journal._db.execute(
            "UPDATE events SET envelope = ? WHERE seq = 2",
            (json.dumps(envelope, sort_keys=True),))
        journal._db.commit()
        # Health stands on the ground its fields state — the
        # frontier already passed seq 2 — and the audit, one
        # explicit call away, catches the edit whole.
        self.assertTrue(journal.health().chain_ok)
        verdict = journal.verify()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.first_bad_seq, 2)
        journal.close()

    def test_jsonl_health_and_latch(self):
        path = self.tmp_path / "j.jsonl"
        journal = JsonlJournal(path)
        for i in range(5):
            journal.append(event(f"j:{i}", 1000.0 + i))
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, 5)
        self.assertEqual(health.chain_verified_through, 5)
        journal.close()
        lines = path.read_text(encoding="utf-8").splitlines()
        row = json.loads(lines[1])
        row["event"]["summary"] = "tampered"
        lines[1] = json.dumps(row, sort_keys=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        fresh = JsonlJournal(path)
        health = fresh.health()
        self.assertFalse(health.chain_ok)
        self.assertEqual(health.chain_first_bad_seq, 2)
        fresh.close()

