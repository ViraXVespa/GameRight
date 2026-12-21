"""A flaky delivery read-back retries the read and counts
it (issue #1357). The write is not repeated.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.deliveryread import (  # noqa: E402
    verify_drain, verify_read)

CLIXML = "#< CLIXML\n<Objs Version=\"1.1.0.1\"></Objs>"


def scripted(bodies):
    pending = list(bodies)
    calls = []

    def reader():
        calls.append(1)
        return pending.pop(0)

    return reader, calls


class ReadBack(unittest.TestCase):
    def test_a_clean_read_verifies_on_the_first_pass(self):
        reader, calls = scripted(['{"id": 1, "kind": "board.pr"}'])
        record = verify_read("signal-1", reader)
        self.assertTrue(record.verified)
        self.assertEqual(record.retries, 0)
        self.assertEqual(record.condition, "")
        self.assertEqual(len(calls), 1)

    def test_a_clixml_scratch_read_is_retried_and_counted(self):
        reader, calls = scripted([
            CLIXML, '{"id": 2, "kind": "board.comment"}'])
        record = verify_read("signal-2", reader)
        self.assertTrue(record.verified)
        self.assertEqual(record.retries, 1)
        self.assertEqual(record.condition, "powershell-clixml")
        self.assertEqual(len(calls), 2)

    def test_a_different_signal_each_time_is_that_signals_read(self):
        clean, clean_calls = scripted(['{"id": "a"}'])
        flaky, flaky_calls = scripted([CLIXML, '{"id": "b"}'])
        writes = []
        records = verify_drain([
            ("a", clean),
            ("b", flaky),
        ])
        self.assertEqual(writes, [])
        self.assertEqual(records[0].retries, 0)
        self.assertEqual(records[1].retries, 1)
        self.assertEqual(len(clean_calls), 1)
        self.assertEqual(len(flaky_calls), 2)
        self.assertTrue(all(record.verified for record in records))

    def test_an_exhausted_clixml_read_stays_unverified(self):
        reader, calls = scripted([CLIXML, CLIXML, CLIXML])
        record = verify_read("signal-3", reader, attempts=3)
        self.assertFalse(record.verified)
        self.assertEqual(record.retries, 2)
        self.assertEqual(record.condition, "powershell-clixml")
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
