from __future__ import annotations
from standingkit import *  # noqa: F401,F403
from fakejournalkit import FakeJournal  # noqa: E402
from standingkit import NOW, event


class StandingPrime_part2:
    def test_a_trigger_row_stands_on_its_failures_only(self):
        # GR #1728, the receipts rule, at the projection: a
        # successful firing's receipt projects no standing
        # row, and a later success does not move a row a
        # failure stands on — the standing row is the
        # trigger's last tracked (failed) firing.
        journal = FakeJournal(self.path)
        journal.append(event(
            "r1", "trigger.fired", NOW - 300,
            refs={"trigger": "t-quiet", "outcome": "quiet"},
            summary="trigger fired"))
        journal.append(event(
            "r2", "trigger.fired", NOW - 200,
            refs={"trigger": "t-fail", "outcome": "failed",
                  "detail": "the firing errored"},
            summary="trigger fired"))
        journal.append(event(
            "r3", "trigger.fired", NOW - 100,
            refs={"trigger": "t-fail", "outcome": "delivered"},
            summary="trigger fired"))
        _head, record = journal.standing_record(NOW)
        fired = record["triggers"]["fired"]
        self.assertEqual([f["key"] for f in fired], ["t-fail"])
        self.assertEqual(fired[0]["outcome"], "failed")
        self.assertEqual(fired[0]["at"], NOW - 200)
        journal.close()
