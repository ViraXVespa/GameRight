from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainconsumekit import _issue, _payload


class DomainConsumePostgres_part3:
    def test_a_wiring_condition_fires_once_per_standing(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._wiring_trigger()
        # The condition unmet: a wake evaluates it and
        # records nothing.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(
            self._one("SELECT last_success_at FROM triggers"
                      " WHERE name = 'issue-closed'"), (None,))
        # The condition lands: the firing stands as an
        # outbox row and the trigger's success stamp.
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(1768, state="closed")))
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, ["issue-closed"])
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["trigger"], "issue-closed")
        self.assertIsNotNone(
            self._one("SELECT last_success_at FROM triggers"
                      " WHERE name = 'issue-closed'")[0])
        # The same standing under another wake fires
        # nothing again.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(len(self._deliveries()), 1)

    def test_a_failed_firing_stands_as_a_row(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._wiring_trigger(desk="")
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(1768, state="closed")))
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(len(result.failures), 1)
        self.assertEqual(result.failures[0][0], "issue-closed")
        row = self._one("SELECT error FROM trigger_fires")
        self.assertIn("empty desk", row[0])
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(
            self._one("SELECT last_success_at FROM triggers"
                      " WHERE name = 'issue-closed'"), (None,))
