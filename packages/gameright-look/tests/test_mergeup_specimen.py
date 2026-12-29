"""The merge-up road's positive specimen (issue #2208): the
resolution of the add/add pair.

The vehicle's branch added this path with the vehicle's content;
main landed the same path with the conflictor's content; the
merge-up of main into the vehicle's branch conflicted on the
path, and this resolution combines both halves' tests — content
neither parent holds, the head the standing composition cannot
judge whole, on which the merge-up road speaks. The vehicle
never lands: it is closed unmerged after the specimen read.
"""
import unittest

VEHICLE_LINE = "the vehicle's half of the pair"
CONFLICTOR_LINE = "the conflictor's half of the pair"


class MergeUpSpecimenVehicleTests(unittest.TestCase):
    def test_the_vehicle_line_stands(self):
        self.assertEqual(VEHICLE_LINE, "the vehicle's half of the pair")


class MergeUpSpecimenConflictorTests(unittest.TestCase):
    def test_the_conflictor_line_stands(self):
        self.assertEqual(CONFLICTOR_LINE, "the conflictor's half of the pair")


if __name__ == "__main__":
    unittest.main()
