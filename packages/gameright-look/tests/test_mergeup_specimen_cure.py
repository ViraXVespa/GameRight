"""The merge-up road's positive specimen, re-staged on the cured
judge (issue #2208): the combined file.

This file's content is the merge-up's resolution — both halves'
tests standing in one file, content neither parent holds. It
exists to stage the specimen, not to judge a product surface:
the vehicle's branch carried this path with the vehicle's content,
main carried it with the conflictor's, and the merge-up of main
into the vehicle's branch conflicted on the path (add/add). The
head this resolution makes is the head the standing composition
cannot judge whole, on which the merge-up road speaks. The
vehicle never lands; the conflictor's half stands on main only
until the specimen is read, and its removal follows in the same
course, named as the specimen's cleanup.
"""
import unittest

VEHICLE_LINE = "the vehicle's half of the pair"
CONFLICTOR_LINE = "the conflictor's half of the pair"


class MergeUpSpecimenCureVehicleTests(unittest.TestCase):
    def test_the_vehicle_line_stands(self):
        self.assertEqual(VEHICLE_LINE, "the vehicle's half of the pair")


class MergeUpSpecimenCureConflictorTests(unittest.TestCase):
    def test_the_conflictor_line_stands(self):
        self.assertEqual(CONFLICTOR_LINE, "the conflictor's half of the pair")


if __name__ == "__main__":
    unittest.main()
