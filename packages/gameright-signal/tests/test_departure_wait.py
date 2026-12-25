"""The departure watch (GR #1609): poll a pidfd, never waitid.

``os.waitid`` with ``P_PIDFD`` waits only for the caller's own
child. A client this process did not spawn is the poll. These
tests stand in for the descriptor so the poll is what runs on
any host; a fake descriptor is never closed for real.
"""

from __future__ import annotations

import errno
import os
import select
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import departure  # noqa: E402


class _LinuxWait:
    def __init__(self, open_fn, poll_fn):
        self._open_fn = open_fn
        self._poll_fn = poll_fn

    def __enter__(self):
        self._old_open = getattr(os, "pidfd_open", None)
        self._old_poll = getattr(select, "poll", None)
        self._old_close = os.close
        os.pidfd_open = self._open_fn
        select.poll = self._poll_fn
        os.close = lambda fd: None
        return self

    def __exit__(self, *exc):
        if self._old_open is None:
            del os.pidfd_open
        else:
            os.pidfd_open = self._old_open
        if self._old_poll is None:
            del select.poll
        else:
            select.poll = self._old_poll
        os.close = self._old_close
        return False


class LinuxWaitTests(unittest.TestCase):
    def test_polls_the_pidfd(self):
        seen = {}

        def pidfd_open(pid, flags=0):
            seen["pid"] = pid
            return 42

        class Poller:
            def register(self, fd, mask):
                seen["fd"] = fd
                seen["mask"] = mask

            def poll(self, timeout=None):
                seen["timeout"] = timeout
                return [(42, departure._POLLIN)]

        original = departure.process_wait._linux_start
        departure.process_wait._linux_start = lambda pid: None
        try:
            with _LinuxWait(pidfd_open, lambda: Poller()):
                outcome, ident = departure._wait_linux(1234)
        finally:
            departure.process_wait._linux_start = original
        self.assertEqual(outcome, "exited")
        self.assertEqual(ident, "1234")
        self.assertEqual(seen["pid"], 1234)
        self.assertEqual(seen["fd"], 42)
        self.assertEqual(seen["mask"], departure._POLLIN)
        self.assertIsNone(seen["timeout"])

    def test_gone_and_recycled_pid_do_not_poll(self):
        def boom(pid, flags=0):
            raise OSError(errno.ESRCH, "gone")

        def refuse():
            raise AssertionError("polled")

        with _LinuxWait(boom, refuse):
            outcome, ident = departure._wait_linux(9)
        self.assertEqual((outcome, ident), ("gone", "9:gone"))

        starts = iter(("100", "200"))
        original = departure.process_wait._linux_start
        departure.process_wait._linux_start = lambda pid: next(starts)
        polled = {"n": 0}

        class Poller:
            def register(self, fd, mask):
                polled["n"] += 1

            def poll(self, timeout=None):
                polled["n"] += 1
                return []

        try:
            with _LinuxWait(lambda pid, flags=0: 7, lambda: Poller()):
                outcome, ident = departure._wait_linux(5)
        finally:
            departure.process_wait._linux_start = original
        self.assertEqual(outcome, "gone")
        self.assertEqual(ident, "5:gone")
        self.assertEqual(polled["n"], 0)
