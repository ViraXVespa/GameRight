import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from vault import InvalidAmount, UnknownAccount, Vault


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.vault = Vault()
        self.vault.open("ada")
        self.vault.open("grace")

    def test_post_and_balance(self):
        self.vault.post("ada", 500)
        self.assertEqual(self.vault.balance("ada"), 500)

    def test_unknown_account_refused(self):
        with self.assertRaises(UnknownAccount):
            self.vault.post("nobody", 100)

    def test_zero_amount_refused(self):
        with self.assertRaises(InvalidAmount):
            self.vault.post("ada", 0)

    def test_a_valid_batch_posts_every_entry(self):
        self.vault.post_batch([("ada", 100), ("grace", 250)])
        self.assertEqual(self.vault.balance("ada"), 100)
        self.assertEqual(self.vault.balance("grace"), 250)

    def test_a_batch_with_a_bad_entry_posts_nothing(self):
        self.vault.post("ada", 40)
        with self.assertRaises(UnknownAccount):
            self.vault.post_batch([("ada", 100), ("nobody", 50), ("grace", 25)])
        self.assertEqual(self.vault.balance("ada"), 40)
        self.assertEqual(self.vault.balance("grace"), 0)


if __name__ == "__main__":
    unittest.main()
