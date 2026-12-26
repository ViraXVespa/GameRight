from __future__ import annotations
from feedroutekit import *  # noqa: F401,F403
import tempfile
import time
import unittest
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.publish import PAGE_ORIGIN, ViewerWindow, make_handler  # noqa: E402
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
            journal = SqliteJournal(Path(tmp) / "journal.db")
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

    def test_read_window_on_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = JsonlJournal(Path(tmp) / "journal.jsonl")
            now = time.time()
            journal.append(event("j:old", now - 30 * HOUR))
            journal.append(event("j:new", now - HOUR))
            read = journal.read_window(now - 24 * HOUR, page=1)
            self.assertEqual([ev.source_key for _, ev in read.events], ["j:new"])


class ConcurrentWriterChainTests(unittest.TestCase):
    """GR #983: two instances on one journal file, appends
    interleaved — every append lands and the chain verifies."""

    def test_two_sqlite_instances_interleaved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.db"
            first = SqliteJournal(path)
            second = SqliteJournal(path)
            now = time.time()
            results = []
            for i in range(20):
                results.append(first.append(event(f"a:{i}", now + i)))
                results.append(second.append(event(f"b:{i}", now + 100 + i)))
            self.assertTrue(all(r.inserted for r in results))
            checker = SqliteJournal(path)
            self.assertEqual(checker.count(), 40)
            verdict = checker.verify()
            self.assertTrue(verdict.ok, verdict.detail)
            first.close()
            second.close()
            checker.close()

    def test_two_jsonl_instances_interleaved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.jsonl"
            first = JsonlJournal(path)
            second = JsonlJournal(path)
            now = time.time()
            for i in range(10):
                first.append(event(f"a:{i}", now + i))
                second.append(event(f"b:{i}", now + 100 + i))
            checker = JsonlJournal(path)
            self.assertEqual(checker.count(), 20)
            verdict = checker.verify()
            self.assertTrue(verdict.ok, verdict.detail)


if __name__ == "__main__":
    unittest.main()
