from __future__ import annotations
from stateroutekit import *  # noqa: F401,F403
import time
import urllib.request
from stateroutekit import NOW, event


class StateRoute_part2:
    def test_the_point_read_folds_at_the_moment(self):
        _, before = self.get(f"/state?at={NOW - 200}")
        _, after = self.get(f"/state?at={NOW}")
        self.assertEqual(before["workers"], 0)
        self.assertEqual(after["workers"], 1)

    def test_the_first_answer_is_a_fraction_of_the_feed(self):
        # A bulk journal in the live window's shape: two
        # thousand movements over a handful of standing
        # subjects. The feed's whole-window answer carries
        # every event; the state answer carries the fold.
        base = time.time() - 3000
        for i in range(2000):
            self.journal.append(event(
                f"bulk-{i}", "worker.activity", base + i,
                worker="w1", sub_contact="GameRight desk",
                summary=f"step {i}"))
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/feed", timeout=60) as r:
            feed_bytes = len(r.read())
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/state", timeout=60) as r:
            state_bytes = len(r.read())
        self.assertLess(state_bytes, feed_bytes // 4,
                        f"state {state_bytes} vs feed {feed_bytes}")
