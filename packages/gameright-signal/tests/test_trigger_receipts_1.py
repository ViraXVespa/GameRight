from __future__ import annotations
from triggerreceiptskit import *  # noqa: F401,F403
import unittest
from gameright.signal.publish import ReceiptLatch  # noqa: E402


class ReceiptLatchTests(unittest.TestCase):
    """The latch itself (GR #1514, the refusals' form): a key
    earns one receipt per window; receipts inside the window
    are counted, and the count is what the next earned receipt
    carries."""

    def test_earn_counts_suppressed_inside_the_window(self):
        latch = ReceiptLatch(window=3600.0)
        self.assertEqual(latch.earn("k", 1000.0), 0)
        self.assertIsNone(latch.earn("k", 1010.0))
        self.assertIsNone(latch.earn("k", 1020.0))
        # The next window's earn returns the two suppressed.
        self.assertEqual(latch.earn("k", 1000.0 + 3601.0), 2)
        # And the count resets with the new standing receipt.
        self.assertIsNone(latch.earn("k", 1000.0 + 3602.0))
        self.assertEqual(latch.earn("k", 1000.0 + 7202.0), 1)

    def test_keys_latch_independently(self):
        latch = ReceiptLatch(window=3600.0)
        self.assertEqual(latch.earn("a", 1000.0), 0)
        self.assertEqual(latch.earn("b", 1001.0), 0)
        self.assertIsNone(latch.earn("a", 1002.0))
        self.assertIsNone(latch.earn("b", 1003.0))
