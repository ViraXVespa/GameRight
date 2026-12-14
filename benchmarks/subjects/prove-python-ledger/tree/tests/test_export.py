import unittest

from tidepool.export import to_csv, to_json


class TestExport(unittest.TestCase):
    def test_csv_carries_the_header(self):
        text = to_csv([("north-cove", "anemone", 4)])
        lines = text.strip().splitlines()
        self.assertEqual(lines[0], "pool,species,count")
        self.assertEqual(lines[1], "north-cove,anemone,4")

    def test_json_rows(self):
        text = to_json([("north-cove", "anemone", 4)])
        self.assertIn('"pool": "north-cove"', text)
        self.assertIn('"count": 4', text)


if __name__ == "__main__":
    unittest.main()
