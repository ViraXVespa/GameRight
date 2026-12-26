from __future__ import annotations
from standingkit import *  # noqa: F401,F403
from gameright.signal.journal import SqliteJournal  # noqa: E402
from standingkit import NOW, event


class StandingPrime_part2:
    def test_a_pre_rule_success_row_clears_at_open(self):
        # GR #1728's relic clear: a standing row the old
        # writing projected for a successful firing is
        # derived state under no rule now; the open under
        # the rule clears it, and a failure's row stands.
        journal = SqliteJournal(self.path)
        journal.append(event(
            "x1", "trigger.fired", NOW - 100,
            refs={"trigger": "t-fail", "outcome": "failed"},
            summary="trigger fired"))
        self._raw(
            "INSERT INTO standing_triggers"
            " (tkey, repo, at, outcome, detail) VALUES"
            " ('t-old', '', ?, 'delivered', '')",
            (NOW - 50,))
        journal.close()
        again = SqliteJournal(self.path)
        _head, record = again.standing_record(NOW)
        self.assertEqual(
            [f["key"] for f in record["triggers"]["fired"]],
            ["t-fail"])
        again.close()

    def test_a_trigger_row_stands_on_its_failures_only(self):
        # GR #1728, the receipts rule, at the projection: a
        # successful firing's receipt projects no standing
        # row, and a later success does not move a row a
        # failure stands on — the standing row is the
        # trigger's last tracked (failed) firing.
        journal = SqliteJournal(self.path)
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
