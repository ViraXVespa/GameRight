"""The queue runner's standing line (GR #1933): the
standing (serve) form of `signal queue run` speaks its
first line through the contract's Reporter, which
carries ``line`` and ``extend`` — a handler calling a
form the Reporter does not carry crashes on the path
that reaches it. This specimen stands the runner up
with a queue whose first admission interrupts it, and
proves the standing line lands in the report and the
command answers its stood-down PASS, with no
AttributeError on the path.
"""
from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.contract.reporter import Reporter  # noqa: E402
from gameright.signal.commands import queue as queue_commands  # noqa: E402


class _Entry:
    name = "gpu"


class _InterruptingQueue:
    """A queue whose first admission stands the runner
    down, as a hand interrupt does."""

    entry = _Entry()

    def admit(self):
        raise KeyboardInterrupt


class QueueRunStandingTests(unittest.TestCase):
    def test_the_standing_line_lands_and_the_runner_stands_down(self):
        out = Reporter(io.StringIO())
        ctx = SimpleNamespace(
            args=SimpleNamespace(serve=True, interval=0.01),
            out=out,
        )
        with mock.patch.object(
            queue_commands, "_queue", return_value=_InterruptingQueue()
        ):
            status, _fields = queue_commands.queue_run_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(
            out.buffered[0],
            "runner standing on gpu (interval 0.01s)",
        )
        self.assertIn("runner stood down", out.buffered)


if __name__ == "__main__":
    unittest.main()
