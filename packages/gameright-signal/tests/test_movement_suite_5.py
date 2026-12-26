from __future__ import annotations
from movementsuitekit import *  # noqa: F401,F403
from gameright.signal.sources import (
    CommentRecord,
    FlagRecord,
    GateRecord,
    IssueRecord,
    JobRecord,
    PRRecord,
    WorkerRecord,
)
from suitekit import OBSERVED_BUDGET, R, R2, REPORTED_BUDGET, T0, World, check_bar
import unittest


class WorkerLabelEmissionTests(unittest.TestCase):
    """The work label rides the worker's started emission (#951):
    the record's own words for its work, carried on the movement
    it already sends — the board states the worker's name
    from it, and the raw session identifier never has to stand
    as one."""

    def test_started_carries_the_label(self):
        from gameright.signal.adapters import RuntimeAdapter

        worker = WorkerRecord(
            worker_id="d54fb4d5-1f7e-4336-878e-8d587485010b",
            sub_contact="GameRight", issue_ref="GameRight#951",
            started_at=T0, last_heartbeat=T0,
            label="Watching the house's workers and relaying what they do",
        )
        event = RuntimeAdapter().report_started(worker, T0)
        assert event.label == "Watching the house's workers and relaying what they do"
        assert event.worker == "d54fb4d5-1f7e-4336-878e-8d587485010b"
