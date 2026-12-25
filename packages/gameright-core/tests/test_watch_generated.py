from watchkit import *  # noqa: F401,F403
import unittest
from gameright.core import watchserve, watchverdict
from watchkit import PR, REPO, SHA, seeded


class GeneratedStaleTests(unittest.TestCase):
    """The generated-stale condition (issue #1846): a
    settled red whose only failing check is the
    generated-surfaces job, completed by a base fact
    showing the base moved under the head."""

    FACT = {"head_sha": SHA, "base_head": "ccc333", "merge_base": "bbb222"}

    def payload(self, *pairs):
        return {"check_runs": [
            {"name": name, "status": "completed", "conclusion": conclusion,
             "head_sha": SHA}
            for name, conclusion in pairs
        ]}

    def generated_red(self):
        return self.payload(("generated", "failure"), ("ci", "success"))

    def transitions(self, events):
        return [e for e in events if e.get("transition") == "generated-stale"]

    def test_fires_on_a_generated_only_red_with_the_base_moved(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red(), base_fact=self.FACT)
        verdicts = [e for e in events if not e.get("transition")]
        self.assertEqual([e["verdict"] for e in verdicts], ["red"])
        fired = self.transitions(events)
        self.assertEqual(len(fired), 1)
        self.assertEqual(fired[0]["title"], "red, generated stale: main moved")
        self.assertEqual(fired[0]["base_head"], "ccc333")
        self.assertEqual(fired[0]["merge_base"], "bbb222")
        self.assertEqual(fired[0]["head_sha"], SHA)

    def test_no_fact_no_fire(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red())
        self.assertEqual(self.transitions(events), [])

    def test_a_still_base_no_fire(self):
        fact = {"head_sha": SHA, "base_head": "ccc333", "merge_base": "ccc333"}
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red(), base_fact=fact)
        self.assertEqual(self.transitions(events), [])

    def test_another_failing_check_beside_generated_no_fire(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR,
            self.payload(("generated", "failure"), ("tests", "failure")),
            base_fact=self.FACT)
        self.assertEqual(self.transitions(events), [])

    def test_a_green_verdict_no_fire(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR,
            self.payload(("generated", "success"), ("ci", "success")),
            base_fact=self.FACT)
        self.assertEqual(self.transitions(events), [])

    def test_the_fact_arriving_second_completes_the_condition(self):
        state = seeded()
        first = watchverdict.apply_check_runs(state, REPO, PR, self.generated_red())
        self.assertEqual(self.transitions(first), [])
        second = watchverdict.apply_check_runs(
            state, REPO, PR, self.generated_red(), base_fact=self.FACT)
        self.assertEqual(len(self.transitions(second)), 1)
        third = watchverdict.apply_check_runs(
            state, REPO, PR, self.generated_red(), base_fact=self.FACT)
        self.assertEqual(third, [])

    def test_a_reconciled_head_flags_instead_of_firing(self):
        state = seeded()
        watchverdict.note_reconciled(state, REPO, PR, SHA)
        events = watchverdict.apply_check_runs(
            state, REPO, PR, self.generated_red(), base_fact=self.FACT)
        self.assertEqual(self.transitions(events), [])
        flags = [e for e in events if e.get("transition") == "watch-flag"]
        self.assertEqual([f["flag"] for f in flags], ["red-on-reconciled"])

    def test_a_fact_for_another_head_answers_nothing(self):
        fact = {"head_sha": "zzz999", "base_head": "ccc333", "merge_base": "bbb222"}
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red(), base_fact=fact)
        self.assertEqual(self.transitions(events), [])
