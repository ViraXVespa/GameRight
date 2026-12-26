import unittest

from tidepool.pool import PoolRegistry


class TestPoolRegistry(unittest.TestCase):
    def test_register_and_read_back(self):
        reg = PoolRegistry()
        reg.register("north-cove", "54.1,-5.5")
        self.assertEqual(reg.location("north-cove"), "54.1,-5.5")
        self.assertEqual(reg.names(), ["north-cove"])

    def test_duplicate_name_refused(self):
        reg = PoolRegistry()
        reg.register("north-cove", "54.1,-5.5")
        with self.assertRaises(ValueError):
            reg.register("north-cove", "54.2,-5.6")


if __name__ == "__main__":
    unittest.main()
