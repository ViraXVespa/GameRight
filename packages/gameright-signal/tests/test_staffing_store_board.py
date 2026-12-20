"""The staffing evaluation over the typed store (GR #1565):
the Author's standard (1) as a proof — the evaluation
requires exactly zero GitHub API calls, because every board
fact it reads already flowed through the chain and stands
tabled in the store.

The specimens: the same board state, tabled at the boundary
from the fixture board's records, evaluates to the same
buildable heads as the live fixture read; the command's
journal form reports zero GitHub calls and records its
evaluation in the store; an unseeded store refuses in plain
words rather than reading an empty board as no work; and a
firing's signals stand as delivery rows beside the journal
event.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.commands import staffing_cmd  # noqa: E402
from gameright.signal.convert import table_boundary  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.sources import FixtureGitHub, IssueRecord  # noqa: E402
from gameright.signal.staffing import evaluate, parse_pools  # noqa: E402
from gameright.signal.typedstore import StoreBoard, TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
DESK = "GameRight desk"
T0 = 1_000_000.0
POOLS = parse_pools([
    {"name": "GameRight pool", "desk": DESK, "repos": [R], "order": 5},
])


def started(worker: str, at: float):
    return make_event(
        "worker.started", occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{worker}:{at}", ingress="test", sub_contact=DESK,
        worker=worker, summary=f"{worker} started",
    )


def fixture_board() -> FixtureGitHub:
    gh = FixtureGitHub(now=T0)
    for n in (101, 102, 103):
        gh.add_issue(IssueRecord(repo=R, number=n, title=f"buildable {n}",
                                 state="open"))
    # A waiting head and a closed head stand on the board
    # too — neither is buildable, in either reading.
    gh.add_issue(IssueRecord(repo=R, number=104, title="waiting", state="open",
                             labels=("blocked",)))
    gh.add_issue(IssueRecord(repo=R, number=105, title="done", state="closed"))
    return gh


class StoreBoardParityTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = TypedStore(Path(self._tmpdir.name) / "journal.db")
        gh = fixture_board()
        table_boundary(
            self.store, repo=R,
            issue_records=[r.record_dict() for r in gh.issues(R)])

    def tearDown(self):
        self.store.close()
        self._tmpdir.cleanup()

    def test_the_store_board_names_the_same_heads_as_the_live_board(self):
        events = [started("w1", T0), started("w2", T0)]
        live_report, _ = evaluate(POOLS, events, fixture_board(), {}, T0)
        store_report, _ = evaluate(POOLS, events, StoreBoard(self.store), {}, T0)
        self.assertEqual(store_report.readings[0].head_refs,
                         live_report.readings[0].head_refs)
        self.assertEqual(store_report.readings[0].head_refs,
                         [f"{R}#101", f"{R}#102", f"{R}#103"])
        self.assertEqual(store_report.readings[0].open_count, 2)
        self.assertTrue(store_report.readings[0].condition)


class StaffingCommandStoreFormTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp = Path(self._tmpdir.name)
        self.journal_path = tmp / "journal.db"
        journal = SqliteJournal(self.journal_path)
        journal.append(started("w1", T0))
        journal.append(started("w2", T0))
        journal.close()
        self.pools_path = tmp / "pools.json"
        self.pools_path.write_text(json.dumps([
            {"name": "GameRight pool", "desk": DESK, "repos": [R], "order": 5},
        ]), encoding="utf-8")
        self.state_path = tmp / "staffing-state.json"

    def tearDown(self):
        self._tmpdir.cleanup()

    def _ctx(self, **overrides):
        args = types.SimpleNamespace(
            deployment=None, journal=str(self.journal_path),
            pools=str(self.pools_path), state=str(self.state_path),
            inbox=None, board=None)
        for key, value in overrides.items():
            setattr(args, key, value)
        return types.SimpleNamespace(args=args, out=[])

    def _seed_board(self):
        store = TypedStore(self.journal_path)
        gh = fixture_board()
        table_boundary(
            store, repo=R,
            issue_records=[r.record_dict() for r in gh.issues(R)])
        return store

    def test_journal_form_reports_zero_calls_and_records_its_evaluation(self):
        store = self._seed_board()
        ctx = self._ctx()
        status, fields = staffing_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["board"], "journal")
        self.assertEqual(fields["github_calls"], 0)
        self.assertTrue(any("zero GitHub calls" in line for line in ctx.out))
        last = store.last_evaluation("staffing")
        self.assertIsNotNone(last)
        self.assertEqual(last["outcome"], "ok")
        store.close()

    def test_an_unseeded_store_refuses_and_the_refusal_stands_recorded(self):
        store = TypedStore(self.journal_path)
        ctx = self._ctx()
        status, fields = staffing_cmd(ctx)
        self.assertEqual(status, "FAIL")
        self.assertTrue(any("unseeded" in line for line in ctx.out))
        last = store.last_evaluation("staffing")
        self.assertIsNotNone(last)
        self.assertEqual(last["outcome"], "failed")
        store.close()

    def test_a_firing_writes_delivery_rows_beside_the_journal_event(self):
        store = self._seed_board()
        # The episode has stood past the hold: the state file
        # carries its start, so this evaluation fires.
        self.state_path.write_text(json.dumps({
            "GameRight pool": {"since": time.time() - 10_000.0, "fired": False},
        }), encoding="utf-8")
        ctx = self._ctx()
        status, fields = staffing_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["fired"], 1)
        self.assertGreaterEqual(fields["deliveries"], 1)
        rows = store.undelivered(DESK)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "staffing.understaffed")
        self.assertIn("#101", rows[0]["summary"] + json.dumps(rows[0]["refs"]))
        store.close()


if __name__ == "__main__":
    unittest.main()
