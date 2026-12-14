import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ledger import Account, InvalidAmount


class LedgerTests(unittest.TestCase):
    def test_post_and_balance(self):
        account = Account("ada")
        account.post(700)
        account.post(-200)
        self.assertEqual(account.balance(), 500)

    def test_zero_amount_refused(self):
        with self.assertRaises(InvalidAmount):
            Account("ada").post(0)


if __name__ == "__main__":
    unittest.main()
