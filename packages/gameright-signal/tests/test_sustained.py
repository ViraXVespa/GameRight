"""The sustained-condition primitive (issue #1045): the
episode arithmetic proven over denominated samples and times —
no standing watch, no wall clock. The two type instances on
the issue's face (a tenancy condition held five minutes; a
clear sustained across two polls ten minutes apart) are the
shape's proof cases; the specimens below judge the primitive
by them and by its own denomination.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.sustained import (  # noqa: E402
    Condition, Sample, observe, parse_conditions,
)

T0 = 2_000_000.0
COND = Condition(name="lane busy only with verification",
                 kind="lane.smoke_only", hold_seconds=300.0)


def run(samples, condition=COND, state=None):
    """Fold samples through observe; return (observations, state)."""
    observations = []
    for sample in samples:
        obs = observe(condition, state, sample)
        observations.append(obs)
        state = obs.state
    return observations, state


def standing(at, evidence=None):
    return Sample(standing=True, at=at, evidence=evidence or {})


def clear(at):
    return Sample(standing=False, at=at)


class EpisodeTests(unittest.TestCase):
    def test_held_past_the_hold_fires_once_then_latches(self):
        observations, _state = run([
            standing(T0), standing(T0 + 299), standing(T0 + 300),
            standing(T0 + 900), standing(T0 + 5000),
        ])
        self.assertEqual([o.action for o in observations],
                         ["holding", "holding", "fired", "latched", "latched"])
        firings = [o.firing for o in observations if o.firing is not None]
        self.assertEqual(len(firings), 1)

    def test_clearing_before_the_hold_never_fires(self):
        observations, state = run([
            standing(T0), standing(T0 + 299), clear(T0 + 300),
            standing(T0 + 301), standing(T0 + 600),
        ])
        # The second run's clock starts at its own first sample:
        # at T0+600 it has stood 299s, not 600.
        self.assertEqual([o.action for o in observations],
                         ["holding", "holding", "silent", "holding", "holding"])
        self.assertEqual(state, {"since": T0 + 301, "fired": False})

    def test_a_second_episode_fires_again(self):
        observations, _state = run([
            standing(T0), standing(T0 + 300), clear(T0 + 400),
            standing(T0 + 500), standing(T0 + 800),
        ])
        self.assertEqual([o.action for o in observations],
                         ["holding", "fired", "silent", "holding", "fired"])

    def test_flapping_never_fires(self):
        samples = []
        for n in range(6):
            samples.append(standing(T0 + n * 200))
            samples.append(clear(T0 + n * 200 + 100))
        observations, _state = run(samples)
        self.assertTrue(all(o.firing is None for o in observations))
        self.assertEqual({o.action for o in observations}, {"holding", "silent"})

    def test_a_zero_hold_fires_on_the_first_standing_sample(self):
        cond = Condition(name="c", kind="a.b", hold_seconds=0.0)
        obs = observe(cond, None, standing(T0))
        self.assertEqual(obs.action, "fired")
        self.assertEqual(obs.firing.since, T0)

    def test_two_polls_ten_minutes_apart(self):
        # The second type instance: a clear sustained across two
        # polls >= 10 minutes apart is one standing run of 600s.
        cond = Condition(name="full clear", kind="dd.full_clear",
                         hold_seconds=600.0)
        observations, _state = run(
            [standing(T0), standing(T0 + 600)], condition=cond)
        self.assertEqual([o.action for o in observations], ["holding", "fired"])


class PayloadTests(unittest.TestCase):
    def test_the_firing_carries_the_deciding_evidence_whole(self):
        first = {"tenant": "smoke", "waiting": 3}
        deciding = {"tenant": "smoke", "waiting": 5}
        observations, _state = run([
            standing(T0, first), standing(T0 + 300, deciding),
        ])
        firing = observations[-1].firing
        self.assertEqual(firing.condition, COND.name)
        self.assertEqual(firing.kind, COND.kind)
        self.assertEqual(firing.since, T0)
        self.assertEqual(firing.fired_at, T0 + 300)
        self.assertEqual(firing.hold_seconds, 300.0)
        self.assertEqual(firing.evidence, deciding)
        self.assertEqual(firing.record_dict()["evidence"], deciding)

    def test_a_lost_latch_record_reopens_episodes(self):
        # Stated in the denomination, not hidden: with no record,
        # a standing condition starts a fresh episode.
        observations, _state = run([standing(T0), standing(T0 + 300)])
        self.assertEqual(observations[-1].action, "fired")
        obs = observe(COND, None, standing(T0 + 400))
        self.assertEqual(obs.action, "holding")
        self.assertEqual(obs.state, {"since": T0 + 400, "fired": False})


class RecordTests(unittest.TestCase):
    def test_parse_conditions_reads_the_record(self):
        conditions = parse_conditions([
            {"name": "a", "kind": "x.y", "hold_seconds": 60},
            {"name": "b", "kind": "x.z", "hold_seconds": 0},
        ])
        self.assertEqual([c.name for c in conditions], ["a", "b"])
        self.assertEqual(conditions[0].hold_seconds, 60.0)
        self.assertEqual(conditions[1].record_dict(),
                         {"name": "b", "kind": "x.z", "hold_seconds": 0.0})

    def test_defects_raise_and_name_themselves(self):
        for record in (
            [],
            [{"kind": "x.y", "hold_seconds": 1}],
            [{"name": "a", "hold_seconds": 1}],
            [{"name": "a", "kind": "nodot", "hold_seconds": 1}],
            [{"name": "a", "kind": "x.y"}],
            [{"name": "a", "kind": "x.y", "hold_seconds": -1}],
            [{"name": "a", "kind": "x.y", "hold_seconds": 1},
             {"name": "a", "kind": "x.z", "hold_seconds": 2}],
        ):
            with self.assertRaises(ValueError, msg=f"record {record!r} must refuse"):
                parse_conditions(record)


if __name__ == "__main__":
    unittest.main()
