"""The merge-up road's positive specimen, re-staged on the cured
judge (issue #2208): the vehicle half of an add/add pair.

This file exists to stage the specimen, not to judge a product
surface. It rides a draft-held vehicle's branch while main carries
the same path with different content, so the merge-up of main into
the vehicle's branch conflicts on this path and its resolution
carries content neither parent holds — the head the standing
composition cannot judge whole, on which the merge-up road speaks.
The vehicle never lands; the conflictor's half stands on main only
until the specimen is read, and its removal follows in the same
course, named as the specimen's cleanup.
"""
import unittest

SPECIMEN_LINE = "the vehicle's half of the pair"


class MergeUpSpecimenCureVehicleTests(unittest.TestCase):
    def test_the_vehicle_line_stands(self):
        self.assertEqual(SPECIMEN_LINE, "the vehicle's half of the pair")


if __name__ == "__main__":
    unittest.main()
