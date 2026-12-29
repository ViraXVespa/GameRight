from __future__ import annotations
from flagemitkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.boardstate import BoardIssue, reconcile_board  # noqa: E402
from gameright.signal.flagemit import (  # noqa: E402
    KIND, emit_flags, flag_key, parse_board_desks,
)
from flagemitkit import DAY, DESKS, NOW, R, bare_family, family_plan, plan_for, unnamed


class FilingEmission(unittest.TestCase):
    """The filing kind (issue #1413) fires through the same
    emission form: a headless filing's flag is a
    triage.flagged episode like any other. (Its journal
    read-back specimen retired with the journal store,
    GR #2699.)"""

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
