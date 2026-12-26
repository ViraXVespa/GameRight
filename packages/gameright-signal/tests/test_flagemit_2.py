from __future__ import annotations
from flagemitkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.boardstate import BoardIssue, reconcile_board  # noqa: E402
from gameright.signal.flagemit import (  # noqa: E402
    KIND, emit_flags, flag_key, parse_board_desks,
)
from gameright.signal.journal import open_journal  # noqa: E402
from flagemitkit import DAY, DESKS, NOW, R, bare_family, family_plan, plan_for, unnamed


class JournalReadBack(unittest.TestCase):
    def test_a_firing_reads_back_from_the_journal_itself(self):
        plan = plan_for(unnamed(42))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["issue"], 42)
        self.assertEqual(carried[0].refs["flag"], "blocked-unnamed")
        self.assertEqual(flag_key(plan.flags[0]), f"{R}#42:blocked-unnamed")

    def test_a_grouping_firing_reads_back_from_the_journal_itself(self):
        plan = family_plan(bare_family(42))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["issue"], 42)
        self.assertEqual(carried[0].refs["flag"], "grouping-no-milestone")
        self.assertEqual(carried[0].source_hash, emission.events[0].source_hash)
        self.assertEqual(flag_key(plan.flags[0]), f"{R}#42:grouping-no-milestone")


if __name__ == "__main__":
    unittest.main()


class FilingEmission(unittest.TestCase):
    """The filing kind (issue #1413) fires through the same
    emission form: a headless filing's flag is a
    triage.flagged episode like any other, and it reads back
    from the journal itself."""

    def headless(self, number: int) -> BoardIssue:
        return BoardIssue(
            repo=R, number=number, title=f"Specimen {number}",
            labels=("priority:low",), body="## The ask\n\nNo head stands.",
            created_at=NOW - 10 * DAY, blocked_by=(),
        )

    def test_a_headless_filing_fires_the_filing_kind(self):
        plan = plan_for(self.headless(43))
        self.assertEqual([f.form for f in plan.flags],
                         ["filing-no-acceptance"])
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.refs["flag"], "filing-no-acceptance")
        self.assertEqual(emission.fired, [f"{R}#43:filing-no-acceptance"])
        self.assertEqual(flag_key(plan.flags[0]),
                         f"{R}#43:filing-no-acceptance")

    def test_a_filing_firing_reads_back_from_the_journal_itself(self):
        plan = plan_for(self.headless(43))
        emission, _state = emit_flags(plan, {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0].refs["issue"], 43)
        self.assertEqual(carried[0].refs["flag"], "filing-no-acceptance")

    def test_the_head_standing_closes_the_episode(self):
        plan = plan_for(self.headless(43))
        _first, state = emit_flags(plan, {}, NOW, DESKS)
        cured_issue = self.headless(43)
        cured_issue.body += ("\n\n## Acceptance\n\n"
                             "The stated act stands read back.")
        cleared_run, state = emit_flags(
            plan_for(cured_issue), state, NOW + 1800.0, DESKS)
        self.assertEqual(cleared_run.cleared,
                         [f"{R}#43:filing-no-acceptance"])
        self.assertEqual(state, {})
