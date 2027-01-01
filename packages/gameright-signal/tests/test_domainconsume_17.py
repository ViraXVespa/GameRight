from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import json
from gameright.signal import domainconsume  # noqa: E402
from domainconsumekit import REPO


def _fact(state, conclusion=None, started=None, updated=None,
          suite=101):
    fact = {"state": state, "conclusion": conclusion,
            "head_sha": "abc123", "suite": suite}
    if started is not None:
        fact["started_at"] = started
    if updated is not None:
        fact["updated_at"] = updated
    return fact


class DomainConsumePostgres_part5:
    """The settling watch (GR #3021): a wiring
    condition in the registration's re-pointed form —
    the pull-requests panel, the field
    ``verdict_settled``, the boolean standing — stands
    silent while the verdict stands unsettled, fires
    its ``pr.settled`` delivery at the settling (red
    first, in this specimen), and fires again when a
    cure's new standing settles green, the row's new
    version standing as its own firing. The arming
    command's scalar read stands beside it: the
    standing an ``--equals`` names, read as data."""

    _NAME = "pr-settling-gr-seat-gameright-3021"

    def _settling_config(self):
        return {
            "watch": {"panel": "pull_requests", "repo": REPO,
                      "number": 3021, "field": "verdict_settled",
                      "equals": True},
            "deliver": {"desk": "GameRight", "kind": "pr.settled",
                        "summary": "gr-seat — "
                                   "ViraXVespa/GameRight#3021 "
                                   "has settled"},
        }

    def _pr(self, checks, number=3021):
        pr = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, head, checks) VALUES (%s, %s,"
            " 'The settling watch', 'abc123', %s) RETURNING id",
            (self.repo, number, json.dumps(checks))).fetchone()[0]
        self.db.commit()
        return pr

    def _checks(self, pr, checks):
        self.db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb"
            " WHERE id = %s",
            (json.dumps(checks), pr))
        self.db.commit()

    def test_the_settling_fires_red_then_green(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        pr = self._pr({
            "tests": {"101": _fact(
                "in_progress", None,
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:00:00Z")}})
        writes = self.writer.trigger_arm(self._NAME, self._settling_config())
        self.assertEqual(writes, ["trigger.armed"])
        # Unsettled, the armed condition records nothing.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(self._deliveries(), [])
        # The red settling fires the delivery, once.
        self._checks(pr, {
            "tests": {"101": _fact(
                "completed", "failure",
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:03:00Z")}})
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [self._NAME])
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, refs = rows[0]
        self.assertEqual((desk, kind), ("GameRight", "pr.settled"))
        self.assertIn("has settled", summary)
        self.assertEqual(refs["trigger"], self._NAME)
        # The same standing fires no second time.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(len(self._deliveries()), 1)
        # A cure's new standing settles green, and the
        # row's new version fires in its own right.
        self._checks(pr, {
            "tests": {"101": _fact(
                "completed", "success",
                started="2026-12-22T10:05:00Z",
                updated="2026-12-22T10:07:00Z")}})
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [self._NAME])
        self.assertEqual(len(self._deliveries()), 2)

    def test_a_green_settling_fires_once(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._pr({
            "prove": {"101": _fact(
                "completed", "success",
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:01:00Z")}}, number=3022)
        config = self._settling_config()
        config["watch"]["number"] = 3022
        name = "pr-settling-gr-seat-gameright-3022"
        self.writer.trigger_arm(name, config)
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [name])
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], "pr.settled")
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])

    def test_the_arming_command_reads_a_scalar_standing(self):
        from gameright.signal.commands.wiring import (
            _stated_standing)
        self.assertIs(_stated_standing("true"), True)
        self.assertIs(_stated_standing("false"), False)
        self.assertEqual(_stated_standing("5"), 5)
        self.assertIsNone(_stated_standing("null"))
        # Text standings stand as themselves, untouched.
        self.assertEqual(_stated_standing("closed"), "closed")
        self.assertEqual(_stated_standing("merged"), "merged")
        self.assertIs(_stated_standing(True), True)
        self.assertIsNone(_stated_standing(None))
