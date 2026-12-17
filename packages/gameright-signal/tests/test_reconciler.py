"""The reconciler (§3.11): journal-vs-source replay, proof-less
closures, stale faces, and aggregate claims verified against the
board before they are carried."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.reconciler import Reconciler  # noqa: E402
from gameright.signal.sources import FixtureGitHub, IssueRecord, PRRecord  # noqa: E402
import unittest
import tempfile

R = "ViraXVespa/GameRight"

def gh() -> FixtureGitHub:
    board = FixtureGitHub(now=1000.0)
    board.add_issue(IssueRecord(repo=R, number=1, title="closed bare", state="closed"))
    board.add_issue(IssueRecord(repo=R, number=2, title="the blocker", state="closed",
                                body="## Proof packet\n- **PR:** #9\n- **CI:** success\n"
                                     "- **Verification:** run locally\n"
                                     "## Successor declaration\n- **Successor:** none (terminal)"))
    board.add_issue(IssueRecord(repo=R, number=3, title="stale face", state="open",
                                labels=("blocked",), body="blocked by #2"))
    board.add_pr(PRRecord(repo=R, number=9, title="unmerged", state="open"))
    return board


class ReconcilerTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_reconcile_flags_proofless_and_stale(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        report = Reconciler(journal, gh(), [R]).reconcile(now=2000.0)
        assert report.proofless_closures == [(R, 1)]  # #2 carries its proof: not flagged
        assert report.stale_faces == [(R, 3, "blocked by #2, which is closed")]
        journal.close()

    def test_reconcile_corrects_a_contradicted_journal(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        journal.append(make_event(
            "pr.merged", occurred_at=1500.0, observed_at=1500.0, provenance="observed",
            source_key="github:test:pr:9:merged", source_record={"number": 9},
            ingress="github-poll", repo=R, refs={"pr": 9}, summary="PR #9 merged"))
        report = Reconciler(journal, gh(), [R]).reconcile(now=2000.0)
        assert len(report.divergences) == 1 and len(report.correction_events) == 1
        types = [ev.type for _seq, ev in journal.read().events]
        assert types == ["pr.merged", "journal.correction"]  # appended, never edited
        assert journal.verify().ok
        journal.close()

    def test_completion_and_count_claims_are_board_states(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        reconciler = Reconciler(journal, gh(), [R])
        verdict = reconciler.verify_completion_claim(R)
        assert not verdict.carried and verdict.board_numbers["board_open"] == 1
        assert reconciler.verify_open_count_claim(R, claimed_open=1).carried
        assert not reconciler.verify_open_count_claim(R, claimed_open=0).carried
        journal.close()
