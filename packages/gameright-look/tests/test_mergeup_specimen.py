"""The merge-up road's positive specimen (issue #2208): the
vehicle half of an add/add pair.

This file exists to stage the specimen, not to judge a product
surface. The vehicle's branch adds it with this content; a
conflictor change lands the same path on main with different
content; the merge-up of main into the vehicle's branch then
conflicts on this path, and its resolution carries content
neither parent holds — the head the standing composition cannot
judge whole, on which the merge-up road speaks. The resolution
combines both halves' tests. The vehicle never lands: it is
closed unmerged after the specimen read, and the conflictor
half's standing on main is removed in the same course.
"""
import unittest

SPECIMEN_LINE = "the vehicle's half of the pair"


class MergeUpSpecimenVehicleTests(unittest.TestCase):
    def test_the_vehicle_line_stands(self):
        self.assertEqual(SPECIMEN_LINE, "the vehicle's half of the pair")


if __name__ == "__main__":
    unittest.main()
