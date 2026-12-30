"""GR #2687: the wake hub's form — a publish wakes every
subscriber with the refresh's generation, wakes
coalesce to the newest, and a subscriber standing after
a movement is handed the standing generation at once.
No database stands in these tests: the hub is the
serve's in-process fan-out, and its whole contract is
what a subscriber's queue receives."""
from __future__ import annotations

import queue
import unittest

from gameright.signal.publish.wake_hub import WakeHub


class WakeHubTests(unittest.TestCase):
    def test_a_publish_wakes_every_subscriber(self):
        hub = WakeHub()
        first = hub.subscribe()
        second = hub.subscribe()
        hub.publish(41)
        self.assertEqual(first.get_nowait(), 41)
        self.assertEqual(second.get_nowait(), 41)
        self.assertEqual(hub.generation, 41)

    def test_wakes_coalesce_to_the_newest(self):
        hub = WakeHub()
        wakes = hub.subscribe()
        hub.publish(41)
        hub.publish(42)
        hub.publish(43)
        self.assertEqual(wakes.get_nowait(), 43)
        with self.assertRaises(queue.Empty):
            wakes.get_nowait()

    def test_a_late_subscriber_is_handed_the_standing_generation(self):
        hub = WakeHub()
        hub.publish(7)
        wakes = hub.subscribe()
        self.assertEqual(wakes.get_nowait(), 7)

    def test_no_generation_stands_before_the_first_publish(self):
        hub = WakeHub()
        wakes = hub.subscribe()
        self.assertIsNone(hub.generation)
        with self.assertRaises(queue.Empty):
            wakes.get_nowait()

    def test_an_unsubscribed_queue_takes_no_further_wake(self):
        hub = WakeHub()
        wakes = hub.subscribe()
        hub.unsubscribe(wakes)
        hub.publish(9)
        self.assertEqual(hub.subscriber_count, 0)
        with self.assertRaises(queue.Empty):
            wakes.get_nowait()


if __name__ == "__main__":
    unittest.main()
