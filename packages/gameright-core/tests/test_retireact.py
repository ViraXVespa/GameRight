"""The retirement actuator's core (issue #1048):
verdicts carried whole into ``retireact.act`` — a
conjunction-passing directory trashed recoverably and
restored whole from its record; each failing disposition
class, fed one at a time, holding its directory standing
with its reason; a verdict whose fields lie about its
evidence held by the act's own re-render; an expired
record's restore refused plainly with the entry still
standing (expiry deletes nothing). Scratch trees only —
no test touches a live workspace or the network.
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import retireact, retirestore, retireverify
from gameright.core.retireverify import Evidence

T0 = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)


def safe_evidence(path: Path) -> Evidence:
    return Evidence(
        path=str(path), name=path.name, kind="git", branch="done",
        head="a" * 40, main_ref="origin/main", head_in_main=True,
        commits_not_in_main=0, unpushed=0, open_prs=[],
        process_pids=[])


class CoreFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = retirestore.TrashStore(self.root / "store")
        self.candidate = self.root / "specimen"
        self.candidate.mkdir()
        (self.candidate / "f.txt").write_text("one\n")

    def tearDown(self):
        self.tmp.cleanup()

    def audit(self) -> list[dict]:
        path = self.store.root / retirestore.AUDIT_NAME
        if not path.is_file():
            return []
        return [json.loads(ln) for ln in
                path.read_text(encoding="utf-8").splitlines()]

    def entries(self) -> list[str]:
        if not self.store.root.is_dir():
            return []
        return sorted(p.name for p in self.store.root.iterdir()
                      if p.is_dir())


class ActTests(CoreFixture):
    def test_safe_verdict_trashes_recoverably(self):
        verdict = retireact.verdict_for(
            safe_evidence(self.candidate))
        outcome = retireact.act(verdict, self.store, now=T0)
        self.assertEqual(outcome.action, "trashed")
        self.assertFalse(self.candidate.exists())
        record = self.store.read_record(outcome.trash_id)
        self.assertEqual(record.original_path, str(self.candidate))
        self.assertEqual(record.status, "active")
        payload = Path(record.trashed_path) / record.name / "f.txt"
        self.assertEqual(payload.read_text(encoding="utf-8"),
                         "one\n")
        (line,) = self.audit()
        self.assertEqual(line["action"], "trashed")
        self.assertEqual(line["trash_id"], outcome.trash_id)
        self.assertEqual(line["evidence"]["head"], "a" * 40)

    def test_restore_returns_the_directory_whole(self):
        outcome = retireact.act(
            retireact.verdict_for(safe_evidence(self.candidate)),
            self.store, now=T0)
        self.store.restore(outcome.trash_id, now=T0)
        self.assertEqual(
            (self.candidate / "f.txt").read_text(encoding="utf-8"),
            "one\n")
        record = self.store.read_record(outcome.trash_id)
        self.assertEqual(record.status, "restored")
        self.assertEqual([ln["action"] for ln in self.audit()],
                         ["trashed", "restored"])

    def test_restore_recreates_a_missing_parent(self):
        nested = self.root / "a" / "b" / "specimen"
        nested.mkdir(parents=True)
        (nested / "f.txt").write_text("deep\n")
        outcome = retireact.act(
            retireact.verdict_for(safe_evidence(nested)),
            self.store, now=T0)
        (self.root / "a" / "b").rmdir()
        self.store.restore(outcome.trash_id, now=T0)
        self.assertEqual(
            (nested / "f.txt").read_text(encoding="utf-8"),
            "deep\n")

    def test_unmerged_verdict_holds_with_its_reason(self):
        ev = safe_evidence(self.candidate)
        ev.modified = 1
        outcome = retireact.act(retireact.verdict_for(ev),
                                self.store, now=T0)
        self.assertEqual(outcome.action, "held")
        self.assertIn("dirty tree", outcome.reason)
        self.assertTrue((self.candidate / "f.txt").exists())
        self.assertEqual(self.entries(), [])
        (line,) = self.audit()
        self.assertEqual(line["action"], "held")
        self.assertIsNone(line["trash_id"])

    def test_disqualified_verdict_holds_with_its_reason(self):
        ev = safe_evidence(self.candidate)
        ev.process_pids = [4321]
        outcome = retireact.act(retireact.verdict_for(ev),
                                self.store, now=T0)
        self.assertEqual(outcome.action, "held")
        self.assertIn("4321", outcome.reason)
        self.assertTrue(self.candidate.exists())
        self.assertEqual(self.entries(), [])

    def test_a_verdict_whose_fields_lie_is_held(self):
        ev = safe_evidence(self.candidate)
        ev.modified = 2
        lying = retireact.Verdict(evidence=ev,
                                  cls=retireverify.SAFE,
                                  reason="clean, honest")
        outcome = retireact.act(lying, self.store, now=T0)
        self.assertEqual(outcome.action, "held")
        self.assertIn("dirty tree", outcome.reason)
        self.assertTrue(self.candidate.exists())
        self.assertEqual(self.entries(), [])

    def test_a_failed_trash_act_holds_not_forces(self):
        verdict = retireact.verdict_for(
            safe_evidence(self.candidate))
        with mock.patch("gameright.core.retirestore.os.rename",
                        side_effect=OSError("cross-device")):
            outcome = retireact.act(verdict, self.store, now=T0)
        self.assertEqual(outcome.action, "held")
        self.assertIn("trash act failed", outcome.reason)
        self.assertTrue((self.candidate / "f.txt").exists())
        self.assertEqual(self.entries(), [])


class RestoreRefusalTests(CoreFixture):
    def trash(self, **kw) -> str:
        outcome = retireact.act(
            retireact.verdict_for(safe_evidence(self.candidate)),
            self.store, now=T0, **kw)
        self.assertEqual(outcome.action, "trashed")
        return outcome.trash_id

    def test_expired_record_refuses_and_stands(self):
        trash_id = self.trash()
        with self.assertRaises(retirestore.Refusal) as caught:
            self.store.restore(trash_id,
                               now=T0 + timedelta(days=31))
        self.assertEqual(caught.exception.error, "expired")
        record = self.store.read_record(trash_id)
        self.assertEqual(record.status, "active")
        payload = Path(record.trashed_path) / record.name
        self.assertTrue(payload.is_dir())
        self.assertEqual(self.audit()[-1]["action"],
                         "restore-refused")

    def test_unknown_id_refuses(self):
        with self.assertRaises(retirestore.Refusal) as caught:
            self.store.restore("20261217-000000-" + "0" * 32,
                               now=T0)
        self.assertEqual(caught.exception.error, "unknown-id")
        self.assertEqual(self.audit()[-1]["action"],
                         "restore-refused")

    def test_occupied_path_refuses(self):
        trash_id = self.trash()
        self.candidate.mkdir()
        (self.candidate / "other.txt").write_text("new\n")
        with self.assertRaises(retirestore.Refusal) as caught:
            self.store.restore(trash_id, now=T0)
        self.assertEqual(caught.exception.error, "occupied")
        self.assertEqual(
            (self.candidate / "other.txt").read_text(
                encoding="utf-8"), "new\n")
        record = self.store.read_record(trash_id)
        self.assertTrue(
            (Path(record.trashed_path) / record.name).is_dir())

    def test_spent_record_refuses(self):
        trash_id = self.trash()
        self.store.restore(trash_id, now=T0)
        with self.assertRaises(retirestore.Refusal) as caught:
            self.store.restore(trash_id, now=T0)
        self.assertEqual(caught.exception.error, "not-active")


if __name__ == "__main__":
    unittest.main()
