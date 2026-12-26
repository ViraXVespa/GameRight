from __future__ import annotations
from feedroutekit import *  # noqa: F401,F403
import tempfile
import time
import unittest
from pathlib import Path
from fakejournalkit import FakeJournal  # noqa: E402
from gameright.signal.publish import PAGE_ORIGIN, ViewerWindow  # noqa: E402
from feedroutekit import HOUR, event


class ViewerWindowTests(unittest.TestCase):
    """The window's behavior, stated on #951: a poller
    inside the window counts, outside it lapses, one identity
    polling repeatedly counts one, and a fresh read renews the
    identity's standing."""

    def test_window_counts_lapses_and_renews(self):
        window = ViewerWindow(window=60.0)
        self.assertEqual(window.note("a", 1000.0), 1)
        self.assertEqual(window.note("a", 1030.0), 1)  # same identity, still one
        self.assertEqual(window.note("b", 1040.0), 2)
        self.assertEqual(window.count(1090.0), 1)  # a lapsed (last read 1030), b stands
        self.assertEqual(window.note("a", 1095.0), 2)  # a polls again: counted again
        self.assertEqual(window.count(1200.0), 0)  # both lapsed


class TailWindowTests(unittest.TestCase):
    def test_read_window_returns_exactly_the_window_through_widening_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = FakeJournal()
            now = time.time()
            for i in range(200):
                journal.append(event(f"old:{i}", now - 48 * HOUR))
            for i in range(100):
                journal.append(event(f"new:{i}", now - HOUR))
            read = journal.read_window(now - 24 * HOUR, page=32)
            keys = [ev.source_key for _, ev in read.events]
            self.assertEqual(len(keys), 100)
            self.assertTrue(all(k.startswith("new:") for k in keys))
            journal.close()


if __name__ == "__main__":
    unittest.main()
