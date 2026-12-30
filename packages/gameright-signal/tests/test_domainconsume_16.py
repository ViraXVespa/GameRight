from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import json
from datetime import datetime, timezone
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainwrite,
)
from domainconsumekit import REPO, _issue, _payload


def _closed_now(number=1768):
    """The kit's closed-issue payload, stamped now:
    the standing view's history tail is a day, and a
    close stamped at the kit's fixed 2026-12-22 falls
    outside it — the close the watch reads must stand
    inside the tail to stand at all."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    issue = _issue(number, state="closed")
    issue["updated_at"] = stamp
    issue["closed_at"] = stamp
    return _payload("closed", issue=issue)


class DomainConsumePostgres_part4:
    """The wiring arming (GR #2045): the act that
    states a condition on its row, the judge both
    sides refuse by, and the consumer's per-row
    refusal of a config standing malformed."""

    _ARMED = {
        "watch": {"panel": "issues", "repo": REPO, "number": 1768,
                  "field": "state", "equals": "closed"},
        "deliver": {"desk": "GameRight", "kind": "wiring.fired",
                    "summary": "GameRight#1768 closed"},
    }

    def _config(self, name):
        row = self._one(
            "SELECT config FROM triggers WHERE name = %s", (name,))
        return row[0] if row else None

    def _fires(self, name):
        return self.db.execute(
            "SELECT f.error FROM trigger_fires f"
            " JOIN triggers t ON t.id = f.trigger_id"
            " WHERE t.name = %s ORDER BY f.id", (name,)).fetchall()

    # -- the arming act --------------------------------

    def test_the_arming_act_states_a_condition_and_it_fires(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        writes = self.writer.trigger_arm("issue-closed", self._ARMED)
        self.assertEqual(writes, ["trigger.armed"])
        standing = self._config("issue-closed")
        self.assertEqual(standing["watch"], self._ARMED["watch"])
        self.assertEqual(standing["deliver"], self._ARMED["deliver"])
        # Unmet, the armed condition records nothing.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        # Met, it fires in the standing form — once.
        self.writer.github_webhook("issues", _closed_now())
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, ["issue-closed"])
        self.assertEqual(len(self._deliveries()), 1)
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        # A restating re-arm writes nothing and keeps
        # the fired standing: no second firing stands.
        writes = self.writer.trigger_arm("issue-closed", self._ARMED)
        self.assertEqual(writes, ["trigger.standing"])
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(len(self._deliveries()), 1)

    def test_a_changed_rearm_states_a_new_condition(self):
        self.writer.trigger_arm("issue-closed", self._ARMED)
        changed = json.loads(json.dumps(self._ARMED))
        changed["watch"]["equals"] = "open"
        writes = self.writer.trigger_arm("issue-closed", changed)
        self.assertEqual(writes, ["trigger.armed"])
        standing = self._config("issue-closed")
        self.assertEqual(standing["watch"]["equals"], "open")
        self.assertNotIn("fired", standing)

    def test_the_arming_act_refuses_a_malformed_config(self):
        cases = [
            ({"watch": {"panel": "mirrors", "repo": REPO, "number": 1,
                        "field": "state", "equals": "closed"},
              "deliver": {"desk": "GameRight"}}, "no standing panel"),
            ({"watch": {"panel": "issues", "repo": REPO, "number": 1,
                        "field": "posture", "equals": "closed"},
              "deliver": {"desk": "GameRight"}}, "does not carry"),
            ({"watch": {"panel": "issues", "repo": REPO,
                        "field": "state", "equals": "closed"},
              "deliver": {"desk": "GameRight"}}, "not a standing"),
            ({"watch": {"panel": "issues", "repo": REPO, "number": 1,
                        "field": "state", "equals": "closed"},
              "deliver": {"desk": " "}}, "empty desk"),
            ({"deliver": {"desk": "GameRight"}}, "no watch"),
        ]
        for config, words in cases:
            with self.assertRaises(ValueError) as raised:
                self.writer.trigger_arm("never-armed", config)
            self.assertIn(words, str(raised.exception))
            # The refusal wrote nothing: no row stands.
            self.assertIsNone(self._config("never-armed"))

    def test_a_refused_rearm_leaves_the_standing_config(self):
        self.writer.trigger_arm("issue-closed", self._ARMED)
        broken = json.loads(json.dumps(self._ARMED))
        broken["watch"]["panel"] = "mirrors"
        with self.assertRaises(ValueError):
            self.writer.trigger_arm("issue-closed", broken)
        self.assertEqual(self._config("issue-closed"), self._ARMED)

    # -- the consumer's refusal -------------------------

    def _hand_row(self, name, config):
        self.db.execute(
            "INSERT INTO triggers (name, config) VALUES (%s, %s)",
            (name, json.dumps(config)))
        self.db.commit()

    def test_a_malformed_standing_config_is_refused_per_row(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._hand_row("broken-panel", {
            "watch": {"panel": "mirrors", "repo": REPO, "number": 1,
                      "field": "state", "equals": "closed"},
            "deliver": {"desk": "GameRight"}})
        self._hand_row("broken-field", {
            "watch": {"panel": "issues", "repo": REPO, "number": 1768,
                      "field": "posture", "equals": "closed"},
            "deliver": {"desk": "GameRight"}})
        self._wiring_trigger()
        self.writer.github_webhook("issues", _closed_now())
        # The pass stands whole: the well-formed
        # condition fires beside the two refusals.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, ["issue-closed"])
        failed = dict(result.failures)
        self.assertIn("no standing panel", failed["broken-panel"])
        self.assertIn("does not carry", failed["broken-field"])
        self.assertEqual(len(self._fires("broken-panel")), 1)
        self.assertEqual(len(self._fires("broken-field")), 1)
        # The refusal stands stamped on each row.
        self.assertIn("refused", self._config("broken-panel"))
        self.assertIn("refused", self._config("broken-field"))
        # A later wake re-records neither refusal.
        result = self._wake_wiring(wiring)
        self.assertEqual(result.failures, [])
        self.assertEqual(len(self._fires("broken-panel")), 1)
        self.assertEqual(len(self._fires("broken-field")), 1)

    def test_an_unarmed_row_stands_silent(self):
        wiring = self._consumer(domainconsume.WiringConsumer)
        self._hand_row("queue-poller", {})
        result = self._wake_wiring(wiring)
        self.assertEqual(result.fired, [])
        self.assertEqual(result.failures, [])
        self.assertEqual(self._fires("queue-poller"), [])
        self.assertEqual(self._config("queue-poller"), {})
